from __future__ import annotations

import threading
import time
from typing import Any, Optional

from app.consts.databases import DatabaseType
from app.databases.factory import DatabaseFactory
from app.repositories.municipios_repository import MunicipiosRepository

from servers.resolve import MAX_CANDIDATOS, normalizar

TTL_MUNICIPIOS_S = 600.0
MAX_MUNICIPIOS = 125
MAX_BBOX = 25

_municipios_cache: dict[str, tuple[float, list[dict]]] = {}
_candado_municipios = threading.Lock()


def _todos_los_municipios() -> list[dict]:
    ahora = time.monotonic()
    with _candado_municipios:
        guardado = _municipios_cache.get('iieg')
        if guardado and ahora - guardado[0] < TTL_MUNICIPIOS_S:
            return guardado[1]
    conn = DatabaseFactory.get_connection(DatabaseType.MAPALAB)
    with conn.get_session() as session:
        items = MunicipiosRepository.list_all(session)
    with _candado_municipios:
        _municipios_cache['iieg'] = (ahora, items)
    return items


def list_municipios() -> dict:
    items = _todos_los_municipios()
    return {'items': items, 'count': len(items)}


def resolve_municipios(query: str, limit: int = 10) -> list[dict]:
    buscado = normalizar(query)
    if not buscado:
        return []
    matches = [
        it for it in _todos_los_municipios()
        if buscado in normalizar(it.get('nombre') or '') or buscado in (it.get('clave') or '')
    ]
    return matches[: max(1, min(limit, 200))]


def _clave_completa(buscado: str) -> str:
    if buscado.isdigit() and len(buscado) <= 3:
        return f"14{buscado.zfill(3)}"
    return buscado


def resolver_municipio(texto: str | int) -> dict:
    buscado = normalizar(str(texto))
    clave = _clave_completa(buscado)
    items = _todos_los_municipios()
    exactos = [it for it in items if normalizar(it.get('nombre') or '') == buscado or it.get('clave') == clave]
    if exactos:
        return exactos[0]
    parciales = [it for it in items if buscado and buscado in normalizar(it.get('nombre') or '')]
    if len(parciales) == 1:
        return parciales[0]
    if not parciales:
        raise ValueError(f"No se encontró el municipio '{str(texto)[:80]}'. Usa el tool municipios para buscar.")
    nombres = ', '.join(f"{it['nombre']} ({it['clave']})" for it in parciales[:MAX_CANDIDATOS])
    raise ValueError(f"'{texto}' coincide con varios municipios: {nombres}. Usa el nombre completo o la clave.")


def resolver_municipios(municipio: Optional[str | int] = None, municipios: Optional[list[str | int]] = None) -> list[dict]:
    if municipio not in (None, '') and municipios:
        raise ValueError("Pasa 'municipio' (uno) O 'municipios' (grupo), no ambos.")
    textos = [municipio] if municipio not in (None, '') else list(municipios or [])
    if len(textos) > MAX_MUNICIPIOS:
        raise ValueError(f"'municipios' admite hasta {MAX_MUNICIPIOS}.")
    items = [resolver_municipio(texto) for texto in textos if str(texto).strip()]
    return list({item['clave']: item for item in items}.values())


def municipio_por_valor(valor: Any) -> Optional[dict]:
    texto = str(valor).strip()
    clave = _clave_completa(texto)
    buscado = normalizar(texto)
    return next((it for it in _todos_los_municipios() if it.get('clave') == clave or normalizar(it.get('nombre') or '') == buscado), None)


def bbox_de_municipios(claves: list[str], srid: int = 4326) -> Optional[list[float]]:
    conn = DatabaseFactory.get_connection(DatabaseType.MAPALAB)
    with conn.get_session() as session:
        return MunicipiosRepository.get_union_bbox(session=session, claves=claves, source='iieg', target_srid=srid)


def con_bbox(items: list[dict]) -> list[dict]:
    if len(items) > MAX_BBOX:
        raise ValueError(f"'bbox' solo se calcula con hasta {MAX_BBOX} municipios. Afina 'query' o 'limit'.")
    return [{**it, 'bbox': bbox_de_municipios([it['clave']])} for it in items]


def _resolve_municipio_selection(municipio: Optional[str]) -> Optional[dict]:
    if not municipio:
        return None
    return {'source': 'iieg', 'selected': [resolver_municipio(municipio)['clave']]}
