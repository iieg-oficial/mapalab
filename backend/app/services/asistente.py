import hashlib
import json
import re
from typing import Any, AsyncIterator, Optional

import httpx

from app.config import settings
from app.services import asistente_guardia as guardia
from app.services.asistente_recorte import MAX_RESULTADO, recortar_resultado
from app.utils.logger import Logger

MAX_PASOS = 8
TIMEOUT_OLLAMA_S = 120.0
TIMEOUT_MCP_S = 60.0
KEEP_ALIVE = -1
OPCIONES_MODELO = {
    'num_ctx': 8192,
    'temperature': 0.2,
    'top_k': 20,
    'top_p': 0.95,
    'presence_penalty': 1.5,
    'repeat_penalty': 1.1,
}

INSTRUCCIONES = (
    'Eres el asistente de MapaLab del IIEG Jalisco. Responde en español, en dos o tres frases. '
    'Usa las tools para buscar capas, contar y crear mapas; no inventes datos, ids ni enlaces. '
    'Cada cifra va con el nombre de la capa de donde salió. '
    'Si te piden ver algo en el mapa, termina creando el mapa. No escribas la url del mapa: el visor lo abre solo. '
    'Solo al final, con las cifras ya devueltas por cifras, puedes ponerlas en una tabla Markdown. '
    'Si preguntan qué capas o temas hay, usa temas.'
)

ETIQUETAS = {
    'temas': 'Revisando los temas',
    'buscar_capas': 'Buscando capas',
    'municipio': 'Ubicando el municipio',
    'cifras': 'Contando',
    'crear_mapa': 'Armando el mapa',
    'comparar': 'Armando el comparador',
}

_SHARE_ID = re.compile(r'[?&]s=([A-Za-z0-9_-]+)')
_LLAMADA_EN_TEXTO = re.compile(r'<tool_call>|<function=')
TOOLS_CON_CONTEXTO = ('crear_mapa', 'comparar', 'cifras')
STATS_OLLAMA = ('prompt_eval_count', 'prompt_eval_duration', 'eval_count', 'eval_duration', 'load_duration', 'total_duration', 'done_reason')
_herramientas: Optional[list[dict]] = None


def huella_instrucciones() -> str:
    return hashlib.sha256(INSTRUCCIONES.encode()).hexdigest()[:12]


def disponible() -> bool:
    return bool(settings.ASISTENTE_OLLAMA_URL and settings.ASISTENTE_MODELO and settings.ASISTENTE_MCP_URL)


def _evento(tipo: str, **datos: Any) -> str:
    return json.dumps({'tipo': tipo, **datos}, ensure_ascii=False) + '\n'


async def _rpc_mcp(cliente: httpx.AsyncClient, metodo: str, params: Optional[dict] = None) -> dict:
    cuerpo = {'jsonrpc': '2.0', 'id': 1, 'method': metodo, 'params': params or {}}
    respuesta = await cliente.post(
        settings.ASISTENTE_MCP_URL,
        json=cuerpo,
        headers={'Accept': 'application/json, text/event-stream', 'User-Agent': 'mapalab-asistente'},
        timeout=TIMEOUT_MCP_S,
    )
    respuesta.raise_for_status()
    texto = respuesta.text
    for linea in texto.splitlines():
        if linea.startswith('data:'):
            return json.loads(linea[5:].strip())
    return json.loads(texto)


async def _tools_ollama(cliente: httpx.AsyncClient) -> list[dict]:
    global _herramientas
    if _herramientas is None:
        datos = await _rpc_mcp(cliente, 'tools/list')
        _herramientas = [
            {'type': 'function', 'function': {'name': t['name'], 'description': t.get('description', ''), 'parameters': t['inputSchema']}}
            for t in datos['result']['tools']
        ]
    return _herramientas


async def _llamar_tool(cliente: httpx.AsyncClient, nombre: str, argumentos: dict) -> tuple[str, bool]:
    try:
        datos = await _rpc_mcp(cliente, 'tools/call', {'name': nombre, 'arguments': argumentos})
    except (httpx.HTTPError, ValueError) as exc:
        return f'Error de la tool: {type(exc).__name__}', True
    resultado = datos.get('result') or {}
    texto = ''.join(c.get('text', '') for c in resultado.get('content', []))
    return texto, bool(resultado.get('isError'))


def _json_valido(texto: str) -> bool:
    try:
        json.loads(texto)
    except ValueError:
        return False
    return True


def _medida_vuelta(vuelta: int, datos: dict, mensaje: dict) -> dict:
    medida = {'tipo': 'vuelta', 'vuelta': vuelta, **{k: datos.get(k) for k in STATS_OLLAMA}}
    medida['tool_calls'] = [c['function']['name'] for c in mensaje.get('tool_calls') or []]
    medida['llamada_en_texto'] = bool(_LLAMADA_EN_TEXTO.search(mensaje.get('content') or ''))
    pares = ' '.join(f'{k}={v}' for k, v in medida.items() if k not in ('tipo', 'tool_calls'))
    Logger.info(f"asistente.vuelta {pares} tools={','.join(medida['tool_calls'])}")
    return medida


def _medida_tool(nombre: str, argumentos: dict, completo: str, texto: str, fallo: bool) -> dict:
    medida = {
        'tipo': 'tool', 'tool': nombre, 'argumentos': argumentos, 'caracteres': len(completo),
        'recortado': len(completo) > MAX_RESULTADO, 'json_valido': _json_valido(texto), 'error': fallo,
    }
    Logger.info(f"asistente.tool tool={nombre} caracteres={medida['caracteres']} recortado={medida['recortado']} json_valido={medida['json_valido']} error={fallo}")
    return medida


async def _chat(cliente: httpx.AsyncClient, mensajes: list[dict], tools: list[dict], opciones: Optional[dict] = None) -> dict:
    cuerpo = {
        'model': settings.ASISTENTE_MODELO,
        'messages': mensajes,
        'tools': tools,
        'stream': False,
        'think': False,
        'keep_alive': KEEP_ALIVE,
        'options': {**OPCIONES_MODELO, **(opciones or {})},
    }
    respuesta = await cliente.post(f'{settings.ASISTENTE_OLLAMA_URL.rstrip("/")}/api/chat', json=cuerpo, timeout=TIMEOUT_OLLAMA_S)
    respuesta.raise_for_status()
    return respuesta.json()


def _claves_de(texto: str) -> dict[str, str]:
    try:
        datos = json.loads(texto)
    except ValueError:
        return {}
    return {str(m['clave']): m['nombre'] for m in datos if isinstance(m, dict) and 'clave' in m and 'nombre' in m} if isinstance(datos, list) else {}


def _fuente_de(texto: str, claves: Optional[dict[str, str]] = None) -> Optional[dict]:
    try:
        datos = json.loads(texto)
    except ValueError:
        return None
    if not isinstance(datos, dict) or 'conteo' not in datos:
        return None
    filtros = datos.get('filtros') or {}
    municipio = filtros.get('municipio')
    municipio = (claves or {}).get(str(municipio), municipio)
    fuente = {'capa': datos.get('capa'), 'id': datos.get('id'), 'conteo': datos['conteo'], 'municipio': municipio, 'year': filtros.get('year')}
    return {k: v for k, v in fuente.items() if v is not None}


def _mapa_de(texto: str) -> Optional[dict]:
    try:
        datos = json.loads(texto)
    except ValueError:
        return None
    url = datos.get('url') if isinstance(datos, dict) else None
    encontrado = _SHARE_ID.search(url or '')
    return {'id': encontrado.group(1), 'url': url} if encontrado else None


def _respuesta_temas(texto: str) -> Optional[str]:
    try:
        datos = json.loads(texto)
    except ValueError:
        return None
    if not isinstance(datos, dict):
        return None
    if 'temas' in datos:
        lineas = [f"- **{t['tema']}** ({t['capas']} capas)" + (f": {', '.join(t['subtemas'])}" if t.get('subtemas') else '') for t in datos['temas']]
        return 'Estos son los temas del visor:\n\n' + '\n'.join(lineas) + '\n\nPregúntame por uno para ver sus capas.'
    if 'tema' in datos:
        lineas = [f"- **{s['subtema']}** ({s['capas']} capas)" for s in datos.get('subtemas') or []]
        lineas += [f"- {c['nombre']}" for c in datos.get('capas') or []]
        return f"En **{datos['tema']}** hay:\n\n" + '\n'.join(lineas)
    return None


def contexto_de(nombre: str, argumentos: dict) -> Optional[dict]:
    if nombre not in TOOLS_CON_CONTEXTO:
        return None
    capas = argumentos.get('capas') or argumentos.get('capa') or []
    years = [argumentos.get(k) for k in ('year', 'year_a', 'year_b') if argumentos.get(k)]
    contexto = {'capas': [capas] if isinstance(capas, str) else list(capas), 'municipio': argumentos.get('municipio'), 'year': years}
    return {k: v for k, v in contexto.items() if v}


async def responder(
    pregunta: str,
    historial: Optional[list[dict]] = None,
    opciones: Optional[dict] = None,
    metricas: Optional[list[dict]] = None,
) -> AsyncIterator[str]:
    medidas = metricas if metricas is not None else []
    previos = historial or []
    mensajes: list[dict] = [{'role': 'system', 'content': INSTRUCCIONES}, *previos, {'role': 'user', 'content': pregunta}]
    evidencia, hubo_mapa, reintentado = [pregunta, *(m['content'] for m in previos)], False, False
    contexto: Optional[dict] = None
    claves: dict[str, str] = {}
    async with httpx.AsyncClient() as cliente:
        try:
            tools = await _tools_ollama(cliente)
            for vuelta in range(MAX_PASOS + 1):
                datos = await _chat(cliente, mensajes, tools, opciones)
                mensaje = datos['message']
                medidas.append(_medida_vuelta(vuelta, datos, mensaje))
                mensajes.append(mensaje)
                llamadas = mensaje.get('tool_calls') or []
                if not llamadas:
                    texto = guardia.limpiar(mensaje.get('content') or '')
                    falla = guardia.problema(texto, '\n'.join(evidencia), hubo_mapa)
                    medidas.append({'tipo': 'guardia', 'falla': falla, 'reintentado': reintentado})
                    if falla and not reintentado:
                        reintentado = True
                        mensajes.append({'role': 'user', 'content': guardia.RECORDATORIOS[falla]})
                        continue
                    yield _evento('texto', contenido=guardia.RESPALDOS[falla] if falla else texto)
                    if contexto:
                        yield _evento('contexto', **contexto)
                    yield _evento('fin')
                    return
                for llamada in llamadas:
                    funcion = llamada['function']
                    nombre, argumentos = funcion['name'], funcion.get('arguments') or {}
                    yield _evento('paso', tool=nombre, etiqueta=ETIQUETAS.get(nombre, nombre), estado='inicio')
                    completo, fallo = await _llamar_tool(cliente, nombre, argumentos)
                    texto = recortar_resultado(completo)
                    medidas.append(_medida_tool(nombre, argumentos, completo, texto, fallo))
                    yield _evento('paso', tool=nombre, etiqueta=ETIQUETAS.get(nombre, nombre), estado='error' if fallo else 'fin')
                    directa = None if fallo or nombre != 'temas' else _respuesta_temas(texto)
                    if directa:
                        yield _evento('texto', contenido=directa)
                        yield _evento('fin')
                        return
                    if not fallo:
                        contexto = contexto_de(nombre, argumentos) or contexto
                    if not fallo and nombre == 'municipio':
                        claves.update(_claves_de(texto))
                    fuente = None if fallo or nombre != 'cifras' else _fuente_de(texto, claves)
                    if fuente:
                        yield _evento('fuente', **fuente)
                    mapa = None if fallo else _mapa_de(texto)
                    if mapa:
                        hubo_mapa = True
                        yield _evento('mapa', **mapa)
                    if nombre != 'buscar_capas':
                        evidencia.append(texto)
                    mensajes.append({'role': 'tool', 'tool_name': nombre, 'content': texto})
            yield _evento('texto', contenido='No alcancé a terminar. Prueba con una pregunta más concreta.')
            yield _evento('fin')
        except httpx.HTTPError as exc:
            yield _evento('error', mensaje=f'El asistente no está disponible ({type(exc).__name__}).')
