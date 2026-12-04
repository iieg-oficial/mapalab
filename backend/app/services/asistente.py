import json
import re
from typing import Any, AsyncIterator, Optional

import httpx

from app.config import settings

MAX_PASOS = 5
TIMEOUT_OLLAMA_S = 120.0
TIMEOUT_MCP_S = 60.0
MAX_RESULTADO = 3000

INSTRUCCIONES = (
    'Eres el asistente de MapaLab del IIEG Jalisco. Responde en español, en dos o tres frases. '
    'Usa las tools para buscar capas, contar y crear mapas; no inventes datos, ids ni enlaces. '
    'Si te piden ver algo en el mapa, termina creando el mapa. No escribas la url del mapa: el visor lo abre solo.'
)

ETIQUETAS = {
    'buscar_capas': 'Buscando capas',
    'municipio': 'Ubicando el municipio',
    'cifras': 'Contando',
    'crear_mapa': 'Armando el mapa',
    'comparar': 'Armando el comparador',
}

_SHARE_ID = re.compile(r'[?&]s=([A-Za-z0-9_-]+)')
_URL = re.compile(r'\s*(?:aqu[ií]\s*:?\s*)?https?://\S+', re.IGNORECASE)
_herramientas: Optional[list[dict]] = None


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
    return texto[:MAX_RESULTADO], bool(resultado.get('isError'))


async def _chat(cliente: httpx.AsyncClient, mensajes: list[dict], tools: list[dict]) -> dict:
    cuerpo = {
        'model': settings.ASISTENTE_MODELO,
        'messages': mensajes,
        'tools': tools,
        'stream': False,
        'think': False,
        'keep_alive': '30m',
        'options': {'num_ctx': 8192, 'temperature': 0.2},
    }
    respuesta = await cliente.post(f'{settings.ASISTENTE_OLLAMA_URL.rstrip("/")}/api/chat', json=cuerpo, timeout=TIMEOUT_OLLAMA_S)
    respuesta.raise_for_status()
    return respuesta.json()['message']


def _mapa_de(texto: str) -> Optional[dict]:
    try:
        datos = json.loads(texto)
    except ValueError:
        return None
    url = datos.get('url') if isinstance(datos, dict) else None
    encontrado = _SHARE_ID.search(url or '')
    return {'id': encontrado.group(1), 'url': url} if encontrado else None


async def responder(pregunta: str) -> AsyncIterator[str]:
    mensajes: list[dict] = [{'role': 'user', 'content': f'{INSTRUCCIONES}\n\n{pregunta}'}]
    async with httpx.AsyncClient() as cliente:
        try:
            tools = await _tools_ollama(cliente)
            for _ in range(MAX_PASOS):
                mensaje = await _chat(cliente, mensajes, tools)
                mensajes.append(mensaje)
                llamadas = mensaje.get('tool_calls') or []
                if not llamadas:
                    yield _evento('texto', contenido=_URL.sub('', mensaje.get('content') or '').strip())
                    yield _evento('fin')
                    return
                for llamada in llamadas:
                    funcion = llamada['function']
                    nombre, argumentos = funcion['name'], funcion.get('arguments') or {}
                    yield _evento('paso', tool=nombre, etiqueta=ETIQUETAS.get(nombre, nombre), estado='inicio')
                    texto, fallo = await _llamar_tool(cliente, nombre, argumentos)
                    yield _evento('paso', tool=nombre, etiqueta=ETIQUETAS.get(nombre, nombre), estado='error' if fallo else 'fin')
                    mapa = None if fallo else _mapa_de(texto)
                    if mapa:
                        yield _evento('mapa', **mapa)
                    mensajes.append({'role': 'tool', 'tool_name': nombre, 'content': texto})
            yield _evento('texto', contenido='No alcancé a terminar. Prueba con una pregunta más concreta.')
            yield _evento('fin')
        except httpx.HTTPError as exc:
            yield _evento('error', mensaje=f'El asistente no está disponible ({type(exc).__name__}).')
