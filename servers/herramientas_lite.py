from __future__ import annotations

from collections import Counter
from typing import Optional

from fastmcp import FastMCP
from pydantic import Field

from app.services.layer_tree_service import get_cached_state
from servers.busqueda import indice_de_capas
from servers.estadisticas import layer_stats as _layer_stats
from servers.herramientas_lectura import buscar_capas_en_arbol
from servers.municipios import resolve_municipios
from servers.resolve import MAX_REFERENCIA, es_capa, normalizar
from servers.servidor import ESCRITURA, LECTURA, TIMEOUT_TOOL_S, como_error_de_tool
from servers.shares import create_map as _create_map, create_swipe as _create_swipe

MAX_CAPAS = 8
MAX_CLASES = 5
MAX_SUBTEMAS = 8
MAX_CAPAS_TEMA = 12

mcp_lite = FastMCP(
    name='mapalab-lite',
    instructions='Usa el id que da buscar_capas; no inventes ids. Para contar usa cifras.',
    mask_error_details=True,
)


def _solo(datos: dict, *llaves: str) -> dict:
    return {k: datos[k] for k in llaves if datos.get(k) is not None}


def nombres_claros(arbol: list[dict]) -> dict[str, str]:
    indice = indice_de_capas(arbol)
    repetidos = Counter((e['node'].get('label') or '').strip() for e in indice.values())
    claros: dict[str, str] = {}
    for capa_id, entrada in indice.items():
        etiqueta = (entrada['node'].get('label') or '').strip()
        padre = entrada['path'][-2].strip() if len(entrada['path']) > 1 else ''
        if repetidos[etiqueta] > 1 and padre:
            claros[capa_id] = f'{etiqueta} ({padre})'
    return claros


def _contar_capas(nodo: dict) -> int:
    return int(es_capa(nodo)) + sum(_contar_capas(h) for h in nodo.get('children') or [])


def _buscar_tema(nodos: list[dict], buscado: str) -> Optional[dict]:
    for nodo in nodos:
        if es_capa(nodo):
            continue
        if buscado in {normalizar(nodo.get('label') or ''), normalizar(nodo.get('id') or '')}:
            return nodo
        hallado = _buscar_tema(nodo.get('children') or [], buscado)
        if hallado:
            return hallado
    return None


def temas_del_arbol(arbol: list[dict], tema: str = '') -> dict:
    if not tema:
        grupos = [g for g in arbol if not es_capa(g)]
        return {'temas': [
            {'tema': g.get('label', '').strip(), 'capas': _contar_capas(g), 'subtemas': [h.get('label', '').strip() for h in g.get('children') or [] if not es_capa(h)][:MAX_SUBTEMAS]}
            for g in grupos if _contar_capas(g)
        ]}
    nodo = _buscar_tema(arbol, normalizar(tema))
    if nodo is None:
        raise ValueError(f"No hay un tema '{tema[:80]}'. Llama temas sin argumento para ver los temas.")
    hijos = nodo.get('children') or []
    return {
        'tema': nodo.get('label', '').strip(),
        'subtemas': [{'subtema': h.get('label', '').strip(), 'capas': _contar_capas(h)} for h in hijos if not es_capa(h) and _contar_capas(h)][:MAX_SUBTEMAS],
        'capas': [{'id': h['id'], 'nombre': h.get('label')} for h in hijos if es_capa(h)][:MAX_CAPAS_TEMA],
    }


@mcp_lite.tool(annotations=LECTURA, timeout=TIMEOUT_TOOL_S)
def temas(
    tema: Optional[str] = Field(default=None, max_length=80, description='Tema o subtema a abrir. Vacío para ver todos'),
) -> dict:
    """Temas del visor con cuántas capas tiene cada uno. Úsala si preguntan qué capas o temas hay."""
    with como_error_de_tool():
        return temas_del_arbol(get_cached_state()['tree'], (tema or '').strip())


@mcp_lite.tool(annotations=LECTURA, timeout=TIMEOUT_TOOL_S)
def buscar_capas(
    texto: str = Field(min_length=1, max_length=MAX_REFERENCIA, description='Tema o palabras. Ej: escuelas'),
) -> list[dict]:
    """Busca capas del mapa por tema. Úsala primero: da el id que piden las demás."""
    with como_error_de_tool():
        capas = buscar_capas_en_arbol(texto.strip())
        claros = nombres_claros(get_cached_state()['tree'])
    return [{'id': c['id'], 'nombre': claros.get(c['id'], c['label'])} for c in capas[:MAX_CAPAS]]


@mcp_lite.tool(annotations=LECTURA, timeout=TIMEOUT_TOOL_S)
def municipio(
    nombre: str = Field(min_length=1, max_length=80, description='Nombre del municipio de Jalisco'),
) -> list[dict]:
    """Clave INEGI de un municipio de Jalisco."""
    with como_error_de_tool():
        encontrados = resolve_municipios(query=nombre.strip(), limit=3)
    return [{'clave': m['clave'], 'nombre': m['nombre']} for m in encontrados]


@mcp_lite.tool(annotations=LECTURA, timeout=TIMEOUT_TOOL_S)
def cifras(
    capa: str = Field(max_length=MAX_REFERENCIA, description='Id de buscar_capas'),
    municipio: Optional[str] = Field(default=None, max_length=80, description='Municipio para acotar'),
    year: Optional[str] = Field(default=None, max_length=4, description='Año, ej. 2024'),
    agrupar: Optional[str] = Field(default=None, max_length=64, description='Campo para repartir por clase'),
) -> dict:
    """Cuenta los elementos de una capa; con agrupar, el reparto por clase. Di de qué capa sale la cifra."""
    with como_error_de_tool():
        datos = _layer_stats(layer=capa, field=None, group_by=agrupar, municipio=municipio, municipios=None, year=year, month=None, top=MAX_CLASES)
    capa_resuelta = datos.get('layer') or {}
    capa_id = capa_resuelta.get('id') or capa
    nombre = nombres_claros(get_cached_state()['tree']).get(capa_id) or capa_resuelta.get('label') or capa
    return {'capa': nombre, 'id': capa_id, 'filtros': datos.get('filtros') or {}, **_solo(datos, 'conteo', 'agrupado_por', 'clases', 'otras')}


@mcp_lite.tool(annotations=ESCRITURA, timeout=TIMEOUT_TOOL_S)
def crear_mapa(
    capas: list[str] = Field(min_length=1, max_length=MAX_CAPAS, description='Ids de buscar_capas'),
    municipio: Optional[str] = Field(default=None, max_length=80, description='Municipio para filtrar'),
    year: Optional[str] = Field(default=None, max_length=4, description='Año, ej. 2024'),
) -> dict:
    """Crea un mapa con esas capas y devuelve su url."""
    with como_error_de_tool():
        datos = _create_map(layers=capas, municipio=municipio, year=year)
    return _solo(datos, 'url', 'avisos')


@mcp_lite.tool(annotations=ESCRITURA, timeout=TIMEOUT_TOOL_S)
def comparar(
    capa: str = Field(max_length=MAX_REFERENCIA, description='Id de buscar_capas'),
    year_a: str = Field(max_length=4, description='Primer año'),
    year_b: str = Field(max_length=4, description='Segundo año'),
    municipio: Optional[str] = Field(default=None, max_length=80, description='Municipio para filtrar'),
) -> dict:
    """Compara una capa en dos años, lado a lado, y devuelve su url."""
    with como_error_de_tool():
        datos = _create_swipe(layer=capa, year_a=year_a, year_b=year_b, municipio=municipio)
    return _solo(datos, 'url', 'avisos')
