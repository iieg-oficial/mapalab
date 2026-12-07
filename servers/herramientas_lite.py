from __future__ import annotations

from typing import Optional

from fastmcp import FastMCP
from pydantic import Field

from servers.estadisticas import layer_stats as _layer_stats
from servers.herramientas_lectura import buscar_capas_en_arbol
from servers.municipios import resolve_municipios
from servers.resolve import MAX_REFERENCIA
from servers.servidor import ESCRITURA, LECTURA, TIMEOUT_TOOL_S, como_error_de_tool
from servers.shares import create_map as _create_map, create_swipe as _create_swipe

MAX_CAPAS = 8
MAX_CLASES = 5

mcp_lite = FastMCP(
    name='mapalab-lite',
    instructions='Usa el id que da buscar_capas; no inventes ids. Para contar usa cifras.',
    mask_error_details=True,
)


def _solo(datos: dict, *llaves: str) -> dict:
    return {k: datos[k] for k in llaves if datos.get(k) is not None}


@mcp_lite.tool(annotations=LECTURA, timeout=TIMEOUT_TOOL_S)
def buscar_capas(
    texto: str = Field(min_length=1, max_length=MAX_REFERENCIA, description='Tema o palabras. Ej: escuelas'),
) -> list[dict]:
    """Busca capas del mapa por tema. Úsala primero: da el id que piden las demás."""
    with como_error_de_tool():
        capas = buscar_capas_en_arbol(texto.strip())
    return [{'id': c['id'], 'nombre': c['label']} for c in capas[:MAX_CAPAS]]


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
    return {'capa': capa_resuelta.get('label') or capa, 'id': capa_resuelta.get('id') or capa, 'filtros': datos.get('filtros') or {}, **_solo(datos, 'conteo', 'agrupado_por', 'clases', 'otras')}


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
