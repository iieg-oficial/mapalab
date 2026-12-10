import json
import re
from typing import Optional

_SHARE_ID = re.compile(r'[?&]s=([A-Za-z0-9_-]+)')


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


def capas_de(texto: str) -> list[dict]:
    try:
        datos = json.loads(texto)
    except ValueError:
        return []
    if isinstance(datos, dict):
        datos = datos.get('resultados')
    if not isinstance(datos, list):
        return []
    return [{'id': c['id'], 'nombre': c.get('nombre') or c.get('label') or c['id']} for c in datos if isinstance(c, dict) and c.get('id')]


def hay_capas(texto: str) -> bool:
    return bool(capas_de(texto))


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
