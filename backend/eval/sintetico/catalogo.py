import json
from typing import Optional

import httpx

from app.consts.databases import DatabaseType
from app.databases.factory import DatabaseFactory
from app.repositories.municipios_repository import MunicipiosRepository
from app.services.asistente_mcp import _llamar_tool

MUNICIPIO_PRUEBA = 'Guadalajara'


async def _abrir(cliente: httpx.AsyncClient, tema: Optional[str]) -> dict:
    texto, fallo = await _llamar_tool(cliente, 'temas', {'tema': tema} if tema else {})
    return {} if fallo else json.loads(texto)


async def capas(cliente: httpx.AsyncClient) -> list[dict]:
    raiz = (await _abrir(cliente, None)).get('temas') or []
    pendientes = [(t['tema'], s) for t in raiz for s in t.get('subtemas') or []]
    vistos, salida = set(), {}
    while pendientes:
        tema, nombre = pendientes.pop(0)
        if nombre in vistos:
            continue
        vistos.add(nombre)
        datos = await _abrir(cliente, nombre)
        pendientes += [(tema, s['subtema']) for s in datos.get('subtemas') or []]
        for capa in datos.get('capas') or []:
            salida.setdefault(capa['id'], {'id': capa['id'], 'nombre': capa['nombre'], 'tema': tema})
    return list(salida.values())


async def con_cifras(cliente: httpx.AsyncClient, lista: list[dict]) -> list[dict]:
    for capa in lista:
        texto, fallo = await _llamar_tool(cliente, 'cifras', {'capa': capa['id']})
        datos = {} if fallo else json.loads(texto)
        capa['contable'] = 'conteo' in datos
        capa['year'] = (datos.get('filtros') or {}).get('year')
        _, sin_municipio = await _llamar_tool(cliente, 'cifras', {'capa': capa['id'], 'municipio': MUNICIPIO_PRUEBA})
        capa['municipal'] = not sin_municipio
    return lista


def temas_raiz(arbol: dict) -> list[str]:
    return [t['tema'] for t in arbol.get('temas') or []]


async def temas(cliente: httpx.AsyncClient) -> list[str]:
    return temas_raiz(await _abrir(cliente, None))


def municipios() -> list[str]:
    with DatabaseFactory.get_connection(DatabaseType.MAPALAB).get_session() as session:
        return sorted({m['nombre'] for m in MunicipiosRepository.list_all(session) if m.get('nombre')})
