import json
from typing import Optional

import httpx

from app.config import settings

TIMEOUT_MCP_S = 60.0
_herramientas: Optional[list[dict]] = None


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
