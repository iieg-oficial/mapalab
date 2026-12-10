from __future__ import annotations

from collections import Counter
from datetime import date
from typing import Optional

from fastmcp import FastMCP
from pydantic import Field

from app.services.layer_tree_service import get_cached_state
from servers.busqueda import hojas_visibles, indice_de_capas, indice_de_nodos
from servers.estadisticas import layer_stats as _layer_stats
from servers.herramientas_lectura import buscar_capas_en_arbol
from servers.municipios import resolve_municipios
from servers.resolve import MAX_REFERENCIA, es_capa, normalizar, periodicidad_detallada, resolver_capa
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


def _arbol() -> list[dict]:
    return get_cached_state()['tree']


def capa_visible(ref: str) -> str:
    capa_id = resolver_capa(ref)['id']
    if capa_id not in indice_de_capas(_arbol()):
        raise ValueError(f"La capa '{ref[:MAX_REFERENCIA]}' no está disponible en el visor.")
    return capa_id


def expandir_capas(refs: list[str], arbol: Optional[list[dict]] = None) -> tuple[list[str], list[str]]:
    grupos = {k: v for k, v in indice_de_nodos(arbol if arbol is not None else _arbol(), incluir_grupos=True).items() if v['tipo'] == 'grupo'}
    capas: list[str] = []
    for ref in refs:
        capas += grupos[ref]['hojas'] if ref in grupos else [capa_visible(ref)]
    capas = list(dict.fromkeys(capas))
    if len(capas) <= MAX_CAPAS:
        return capas, []
    return capas[:MAX_CAPAS], [f'El grupo tiene {len(capas)} capas; el mapa muestra las primeras {MAX_CAPAS}.']


def años_de(capa: str) -> list[int]:
    try:
        años = sorted(periodicidad_detallada(resolver_capa(capa)['node']))
    except (ValueError, KeyError, LookupError):
        return []
    pasados = [a for a in años if a <= date.today().year]
    return pasados or años


def año_comun(capas: list[str]) -> Optional[str]:
    temporales = [set(años) for años in map(años_de, capas) if años]
    comunes = set.intersection(*temporales) if temporales else set()
    return str(max(comunes)) if comunes else None


def años_a_comparar(capa: str, year_a: Optional[str], year_b: Optional[str]) -> tuple[Optional[str], Optional[str]]:
    if year_a and year_b:
        return year_a, year_b
    años = [str(a) for a in años_de(capa)]
    if len(años) < 2:
        return year_a, year_b
    dado = year_a or year_b
    if not dado:
        return años[-2], años[-1]
    otro = años[-1] if dado != años[-1] else años[-2]
    return (dado, otro) if year_a else (otro, dado)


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
    return len(hojas_visibles(nodo))


def _buscar_tema(nodos: list[dict], buscado: str) -> Optional[dict]:
    for nodo in nodos:
        if es_capa(nodo) or nodo.get('hiddenInMenu'):
            continue
        if buscado in {normalizar(nodo.get('label') or ''), normalizar(nodo.get('id') or '')}:
            return nodo
        hallado = _buscar_tema(nodo.get('children') or [], buscado)
        if hallado:
            return hallado
    return None


def temas_del_arbol(arbol: list[dict], tema: str = '') -> dict:
    if not tema:
        grupos = [g for g in arbol if not es_capa(g) and not g.get('hiddenInMenu')]
        return {'temas': [
            {'tema': g.get('label', '').strip(), 'capas': _contar_capas(g), 'subtemas': [h.get('label', '').strip() for h in g.get('children') or [] if not es_capa(h) and _contar_capas(h)][:MAX_SUBTEMAS]}
            for g in grupos if _contar_capas(g)
        ]}
    nodo = _buscar_tema(arbol, normalizar(tema))
    if nodo is None:
        raise ValueError(f"No hay un tema '{tema[:80]}'. Llama temas sin argumento para ver los temas.")
    hijos = nodo.get('children') or []
    return {
        'tema': nodo.get('label', '').strip(),
        'subtemas': [{'subtema': h.get('label', '').strip(), 'capas': _contar_capas(h)} for h in hijos if not es_capa(h) and _contar_capas(h)][:MAX_SUBTEMAS],
        'capas': [{'id': h['id'], 'nombre': h.get('label')} for h in hijos if es_capa(h) and not h.get('hiddenInMenu')][:MAX_CAPAS_TEMA],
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
        claros = nombres_claros(_arbol())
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
    year: Optional[str] = Field(default=None, max_length=4, description='Año. Vacío: el más reciente'),
    agrupar: Optional[str] = Field(default=None, max_length=64, description='Campo para repartir por clase'),
) -> dict:
    """Cuenta los elementos de una capa; con agrupar, el reparto por clase. Regresa el año usado."""
    with como_error_de_tool():
        capa = capa_visible(capa)
        year = year or año_comun([capa])
        datos = _layer_stats(layer=capa, field=None, group_by=agrupar, municipio=municipio, municipios=None, year=year, month=None, top=MAX_CLASES)
    capa_resuelta = datos.get('layer') or {}
    capa_id = capa_resuelta.get('id') or capa
    nombre = nombres_claros(get_cached_state()['tree']).get(capa_id) or capa_resuelta.get('label') or capa
    return {'capa': nombre, 'id': capa_id, 'filtros': datos.get('filtros') or {}, **_solo(datos, 'conteo', 'agrupado_por', 'clases', 'otras')}


@mcp_lite.tool(annotations=ESCRITURA, timeout=TIMEOUT_TOOL_S)
def crear_mapa(
    capas: list[str] = Field(min_length=1, max_length=MAX_CAPAS, description='Ids de buscar_capas'),
    municipio: Optional[str] = Field(default=None, max_length=80, description='Municipio para filtrar'),
    year: Optional[str] = Field(default=None, max_length=4, description='Año. Vacío: el más reciente'),
) -> dict:
    """Crea el mapa con esas capas; el visor lo abre solo. Regresa el año usado."""
    with como_error_de_tool():
        capas, avisos = expandir_capas(capas)
        year = year or año_comun(capas)
        datos = _create_map(layers=capas, municipio=municipio, year=year)
    resultado = _solo(datos, 'url', 'avisos')
    if avisos:
        resultado['avisos'] = [*(resultado.get('avisos') or []), *avisos]
    return {**resultado, **({'year': year} if year else {})}


@mcp_lite.tool(annotations=ESCRITURA, timeout=TIMEOUT_TOOL_S)
def comparar(
    capa: str = Field(max_length=MAX_REFERENCIA, description='Id de buscar_capas'),
    year_a: Optional[str] = Field(default=None, max_length=4, description='Primer año. Vacío: el penúltimo'),
    year_b: Optional[str] = Field(default=None, max_length=4, description='Segundo año. Vacío: el más reciente'),
    municipio: Optional[str] = Field(default=None, max_length=80, description='Municipio para filtrar'),
) -> dict:
    """Compara una capa en dos años, lado a lado; el visor lo abre solo. Regresa los años usados."""
    with como_error_de_tool():
        capa = capa_visible(capa)
        year_a, year_b = años_a_comparar(capa, year_a, year_b)
        datos = _create_swipe(layer=capa, year_a=year_a, year_b=year_b, municipio=municipio)
    return {**_solo(datos, 'url', 'avisos'), 'years': [year_a, year_b]}
