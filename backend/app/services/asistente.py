import hashlib
import json
import time
import uuid
from typing import Any, AsyncIterator, Optional

import httpx

from app.config import settings
from app.services import asistente_alcance as alcance
from app.services import asistente_cola as cola
from app.services import asistente_guardia as guardia
from app.services.asistente_mcp import _llamar_tool, _tools_ollama
from app.services import asistente_registro as registro
from app.services import asistente_salud as salud
from app.services.asistente_parseo import _claves_de, _fuente_de, _mapa_de, _respuesta_temas, capas_de, hay_capas
from app.services.asistente_recorte import MAX_RESULTADO, recortar_resultado
from app.utils.logger import Logger

MAX_PASOS = 6
MAX_BUSQUEDA_FILTRO = 120
MAX_CANDIDATAS = 5
TIMEOUT_OLLAMA_S = 120.0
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
    'Eres el asistente de MapaLab del IIEG Jalisco. Responde en español.\n'
    '- Solo atiendes temas de MapaLab: capas, temas, municipios de Jalisco, cifras y mapas. No escribes código.\n'
    '- Usa las tools; no inventes datos, ids ni enlaces.\n'
    '- Si piden ver, mostrar, ubicar o dónde hay algo: buscar_capas y después crear_mapa. Crea el mapa, no lo ofrezcas. '
    'El visor agrega el conteo solo.\n'
    '- En un seguimiento («¿y en <municipio>?») llama de nuevo crear_mapa con las capas del contexto.\n'
    '- No preguntes. Sin municipio: todo Jalisco. Sin año: el más reciente. Varias capas: la primera de buscar_capas. '
    'Di en una frase lo que supusiste y nombra las otras capas.\n'
    '- Pregunta solo si buscar_capas no encontró nada.\n'
    '- Para saber qué capas o temas hay usa temas; no hace falta mapa.\n'
    '- Máximo tres frases o una lista. Sin títulos, saludos ni cierres. No escribas la url: el visor abre el mapa solo.\n'
    '- Solo si preguntan cuántos: cifras, y la respuesta en una tabla | Capa | Municipio | Año | Conteo |.\n'
    'Ejemplo: «Mapa de <capa> en <municipio>, <año>. Supuse <supuesto>. También hay <otra capa>.»'
)

ETIQUETAS = {
    'temas': 'Revisando los temas',
    'buscar_capas': 'Buscando capas',
    'municipio': 'Ubicando el municipio',
    'cifras': 'Contando',
    'crear_mapa': 'Armando el mapa',
    'comparar': 'Armando el comparador',
}

HEADER_CONSULTA = 'X-Id-Consulta'
HEADER_ORIGEN = 'X-Origen-Mapa'
TOOLS_CON_CONTEXTO = ('crear_mapa', 'comparar', 'cifras')
STATS_OLLAMA = ('prompt_eval_count', 'prompt_eval_duration', 'eval_count', 'eval_duration', 'load_duration', 'total_duration', 'done_reason')


def huella_instrucciones() -> str:
    return hashlib.sha256(INSTRUCCIONES.encode()).hexdigest()[:12]


def disponible() -> bool:
    return bool(settings.ASISTENTE_OLLAMA_URL and settings.ASISTENTE_MODELO and settings.ASISTENTE_MCP_URL)


def _evento(tipo: str, **datos: Any) -> str:
    return json.dumps({'tipo': tipo, **datos}, ensure_ascii=False) + '\n'


def _json_valido(texto: str) -> bool:
    try:
        json.loads(texto)
    except ValueError:
        return False
    return True


def _medida_vuelta(vuelta: int, datos: dict, mensaje: dict) -> dict:
    medida = {'tipo': 'vuelta', 'vuelta': vuelta, **{k: datos.get(k) for k in STATS_OLLAMA}}
    medida['tool_calls'] = [c['function']['name'] for c in mensaje.get('tool_calls') or []]
    medida['llamada_en_texto'] = bool(guardia.LLAMADA_EN_TEXTO.search(mensaje.get('content') or ''))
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


def contexto_de(nombre: str, argumentos: dict) -> Optional[dict]:
    if nombre not in TOOLS_CON_CONTEXTO:
        return None
    capas = argumentos.get('capas') or argumentos.get('capa') or []
    years = [argumentos.get(k) for k in ('year', 'year_a', 'year_b') if argumentos.get(k)]
    contexto = {'capas': [capas] if isinstance(capas, str) else list(capas), 'municipio': argumentos.get('municipio'), 'year': years}
    return {k: v for k, v in contexto.items() if v}


async def _candidatas(cliente: httpx.AsyncClient, texto: str) -> list[dict]:
    completo, fallo = await _llamar_tool(cliente, 'buscar_capas', {'texto': texto[:MAX_BUSQUEDA_FILTRO]})
    return [] if fallo else capas_de(completo)[:MAX_CANDIDATAS]


def usa_candidata(texto: str, candidatas: list[dict]) -> bool:
    limpio = alcance.normalizar(texto)
    return any(c['id'] in limpio or alcance.normalizar(c['nombre']) in limpio for c in candidatas)


def bloque_previo(candidatas: list[dict]) -> Optional[str]:
    if not candidatas:
        return None
    lineas = ['Ya busqué capas para esta pregunta. Usa estos ids sin llamar buscar_capas, salvo que ninguno sirva:', *(f"- {c['id']}: {c['nombre']}" for c in candidatas)]
    return '\n'.join(lineas)


async def _contar_mapa(cliente: httpx.AsyncClient, argumentos: dict, resultado: str, claves: dict, contadas: set, medidas: list[dict]) -> AsyncIterator[str]:
    capa = next(iter(argumentos.get('capas') or []), None)
    if not capa or capa in contadas:
        return
    contadas.add(capa)
    try:
        year = json.loads(resultado).get('year')
    except (ValueError, AttributeError):
        year = None
    pedido = {k: v for k, v in {'capa': capa, 'municipio': argumentos.get('municipio'), 'year': year or argumentos.get('year')}.items() if v}
    yield _evento('paso', tool='cifras', etiqueta=ETIQUETAS['cifras'], estado='inicio')
    completo, fallo = await _llamar_tool(cliente, 'cifras', pedido)
    medidas.append({**_medida_tool('cifras', pedido, completo, completo, fallo), 'automatica': True})
    yield _evento('paso', tool='cifras', etiqueta=ETIQUETAS['cifras'], estado='error' if fallo else 'fin')
    fuente = None if fallo else _fuente_de(recortar_resultado(completo), claves)
    if fuente:
        yield _evento('fuente', **fuente)


async def responder(
    pregunta: str,
    historial: Optional[list[dict]] = None,
    opciones: Optional[dict] = None,
    metricas: Optional[list[dict]] = None,
    ip_hash: Optional[str] = None,
    origen: str = 'asistente',
) -> AsyncIterator[str]:
    id_consulta = uuid.uuid4().hex[:16]
    estado: dict[str, Any] = {'resultado': 'ok', 'modelo': {'nombre': settings.ASISTENTE_MODELO}}
    medidas = metricas if metricas is not None else []
    inicio = time.monotonic()
    yield _evento('consulta', id=id_consulta)
    turno = cola.Turno()
    try:
        try:
            async for posicion in turno.esperar():
                yield _evento('cola', posicion=posicion)
        except cola.Ocupado:
            estado['resultado'] = 'ocupado'
            yield _evento('error', mensaje=cola.OCUPADO)
        else:
            medidas.append({'tipo': 'cola', 'espera_ms': int((time.monotonic() - inicio) * 1000)})
            async for linea in _responder(pregunta, historial, opciones, medidas, {HEADER_CONSULTA: id_consulta, HEADER_ORIGEN: origen}, estado):
                yield linea
    finally:
        turno.soltar()
    latencia_ms = int((time.monotonic() - inicio) * 1000)
    salud.record(estado['resultado'], latencia_ms)
    registro.registrar(registro.consulta_de(
        id_consulta, pregunta, historial or [], medidas, estado['resultado'], latencia_ms, ip_hash, estado['modelo'], huella_instrucciones(),
    ))


async def _responder(
    pregunta: str,
    historial: Optional[list[dict]],
    opciones: Optional[dict],
    medidas: list[dict],
    cabeceras: dict[str, str],
    estado: dict,
) -> AsyncIterator[str]:
    previos = historial or []
    mensajes: list[dict] = [{'role': 'system', 'content': INSTRUCCIONES}, *previos, {'role': 'user', 'content': pregunta}]
    evidencia, hubo_mapa, reintentado = [pregunta, *(m['content'] for m in previos)], False, False
    contexto: Optional[dict] = None
    claves: dict[str, str] = {}
    hubo_capas, hubo_tools, contadas = False, False, set()
    async with httpx.AsyncClient(headers=cabeceras) as cliente:
        try:
            busqueda: dict[str, list[dict]] = {}

            async def buscar_una_vez(texto: str) -> bool:
                if 'capas' not in busqueda:
                    busqueda['capas'] = await _candidatas(cliente, texto)
                return bool(busqueda['capas'])

            motivo = await alcance.motivo(pregunta, previos, buscar_una_vez)
            medidas.append({'tipo': 'filtro', 'motivo': motivo})
            if motivo is None:
                yield _evento('texto', contenido=alcance.FUERA)
                yield _evento('fin')
                return
            await buscar_una_vez(pregunta)
            candidatas = busqueda['capas']
            bloque = bloque_previo(candidatas)
            medidas.append({'tipo': 'previa', 'candidatas': [c['id'] for c in candidatas]})
            if bloque:
                mensajes.insert(1, {'role': 'system', 'content': bloque})
                evidencia.append(bloque)
                hubo_capas = True
            tools = await _tools_ollama(cliente)
            if registro.activo():
                estado['modelo'] = await registro.modelo_info(cliente)
            desde = 1
            for vuelta in range(MAX_PASOS + 1):
                datos = await _chat(cliente, mensajes, tools, opciones)
                mensaje = datos['message']
                medidas.append(_medida_vuelta(vuelta, datos, mensaje))
                medidas.append({'tipo': 'traza', 'vuelta': vuelta, 'entrada': mensajes[desde:], 'respuesta': mensaje})
                mensajes.append(mensaje)
                desde = len(mensajes)
                llamadas = mensaje.get('tool_calls') or []
                if not llamadas:
                    texto = guardia.limpiar(mensaje.get('content') or '')
                    sin_base = not hubo_tools and not previos and not usa_candidata(texto, candidatas) and motivo != 'ayuda'
                    falla = guardia.problema(texto, '\n'.join(evidencia), hubo_mapa, hubo_capas and not guardia.es_listado(pregunta), sin_base)
                    medidas.append({'tipo': 'guardia', 'falla': falla, 'reintentado': reintentado})
                    if falla in guardia.RECORDATORIOS and not reintentado:
                        reintentado = True
                        mensajes.append({'role': 'user', 'content': guardia.RECORDATORIOS[falla]})
                        continue
                    respaldo = guardia.RESPALDOS.get(falla) if falla else None
                    if respaldo:
                        estado['resultado'] = 'respaldo'
                    yield _evento('texto', contenido=respaldo or texto)
                    if contexto:
                        yield _evento('contexto', **contexto)
                    yield _evento('fin')
                    return
                hubo_tools = True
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
                    hubo_capas = hubo_capas or (not fallo and nombre == 'buscar_capas' and hay_capas(texto))
                    fuente = None if fallo or nombre != 'cifras' else _fuente_de(texto, claves)
                    if fuente:
                        contadas.add(argumentos.get('capa'))
                        yield _evento('fuente', **fuente)
                    mapa = None if fallo else _mapa_de(texto)
                    if mapa:
                        hubo_mapa = True
                        yield _evento('mapa', **mapa)
                    if mapa and nombre == 'crear_mapa':
                        async for linea in _contar_mapa(cliente, argumentos, texto, claves, contadas, medidas):
                            yield linea
                    if nombre != 'buscar_capas':
                        evidencia.append(texto)
                    mensajes.append({'role': 'tool', 'tool_name': nombre, 'content': texto})
            estado['resultado'] = 'respaldo'
            yield _evento('texto', contenido='No alcancé a terminar. Prueba con una pregunta más concreta.')
            yield _evento('fin')
        except httpx.HTTPError as exc:
            estado['resultado'] = 'error'
            yield _evento('error', mensaje=f'El asistente no está disponible ({type(exc).__name__}).')
