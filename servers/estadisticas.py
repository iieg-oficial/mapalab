from __future__ import annotations

import re
import threading
import time
from typing import Any, Callable, Optional
from urllib.parse import quote, urlencode
from xml.sax.saxutils import escape

import httpx

from app.config import settings
from app.utils.logger import Logger

from servers.blindaje import Techo, por_proceso
from servers.layers import resolver_consulta
from servers.municipios import municipio_por_valor

TIPOS_NUMERICOS = frozenset({'number', 'decimal', 'double', 'float', 'int', 'integer', 'long', 'short'})
TIPOS_TEXTO = frozenset({'string'})
GEOMETRIAS = ('geometry', 'point', 'linestring', 'polygon', 'curve', 'surface')
_COORDENADA_CRUDA_RE = re.compile(r'[xy]_\d{4,5}')
TTL_CACHE_S = 600.0
TTL_CAMPOS_S = 600.0
MAX_CACHE = 500
_TIMEOUT = 60.0

techo_wps = Techo(por_minuto=por_proceso(20), por_dia=por_proceso(500))

_cache: dict[tuple, tuple[float, dict]] = {}
_candado_cache = threading.Lock()
_campos_cache: dict[str, tuple[float, dict[str, str]]] = {}
_candado_campos = threading.Lock()


def _pedir(metodo: str, url: str, **kwargs: Any) -> httpx.Response:
    try:
        with httpx.Client(timeout=_TIMEOUT, verify=settings.GEOSERVER_VERIFY_SSL) as cliente:
            respuesta = cliente.request(metodo, url, **kwargs)
        respuesta.raise_for_status()
        return respuesta
    except httpx.HTTPStatusError as exc:
        Logger.warning(f"mcp.geoserver_status status={exc.response.status_code}")
        raise ValueError(f"GeoServer no pudo responder la consulta (HTTP {exc.response.status_code}). Revisa los filtros o intenta más tarde.")
    except httpx.HTTPError as exc:
        Logger.warning(f"mcp.geoserver_unreachable {type(exc).__name__}")
        raise ValueError('No se pudo conectar a GeoServer. Intenta más tarde.')


def tipo_local(propiedad: dict) -> str:
    tipo = propiedad.get('localType') or (propiedad.get('type') or '').split(':')[-1]
    return str(tipo).lower()


def campos_de_capa(base: str, gs_workspace: str, gs_layer: str) -> dict[str, str]:
    params = {
        'service': 'WFS', 'version': '2.0.0', 'request': 'DescribeFeatureType',
        'typeNames': gs_layer, 'outputFormat': 'application/json',
    }
    datos = _pedir('GET', f"{base}/{gs_workspace}/ows?{urlencode(params)}").json()
    propiedades = (datos.get('featureTypes') or [{}])[0].get('properties') or []
    return {p['name']: tipo_local(p) for p in propiedades if p.get('name')}


def campos_cacheados(base: str, gs_workspace: str, gs_layer: str, leer: Optional[Callable] = None) -> dict[str, str]:
    ahora = time.monotonic()
    with _candado_campos:
        guardado = _campos_cache.get(gs_layer)
        if guardado and ahora - guardado[0] < TTL_CAMPOS_S:
            return guardado[1]
    campos = (leer or campos_de_capa)(base, gs_workspace, gs_layer)
    with _candado_campos:
        _campos_cache[gs_layer] = (ahora, campos)
    return campos


def es_geometria(tipo: str) -> bool:
    return any(g in tipo for g in GEOMETRIAS)


def es_coordenada_cruda(campo: str) -> bool:
    return bool(_COORDENADA_CRUDA_RE.fullmatch(campo or ''))


def validar_campo(nombre: Optional[str], campos: dict[str, str], tipos: frozenset, rol: str) -> Optional[str]:
    if not nombre:
        return None
    if campos.get(nombre) not in tipos or es_coordenada_cruda(nombre):
        disponibles = sorted(c for c, t in campos.items() if t in tipos and not es_coordenada_cruda(c))
        raise ValueError(f"'{nombre}' no sirve como {rol}. Campos posibles: {', '.join(disponibles) or 'ninguno'}.")
    return nombre


def leer_numero_coincidencias(xml: str) -> Optional[int]:
    encontrado = re.search(r'numberMatched="(\d+)"', xml or '')
    return int(encontrado.group(1)) if encontrado else None


def contar(base: str, gs_workspace: str, gs_layer: str, cql: Optional[str]) -> Optional[int]:
    params = {'service': 'WFS', 'version': '2.0.0', 'request': 'GetFeature', 'typeNames': gs_layer, 'resultType': 'hits'}
    if cql:
        params['CQL_FILTER'] = cql
    return leer_numero_coincidencias(_pedir('GET', f"{base}/{gs_workspace}/ows?{urlencode(params)}").text)


def _literal(clave: str, valor: str) -> str:
    return (
        f'<wps:Input><ows:Identifier>{escape(clave)}</ows:Identifier>'
        f'<wps:Data><wps:LiteralData>{escape(valor)}</wps:LiteralData></wps:Data></wps:Input>'
    )


def construir_agregado(gs_layer: str, campo: str, cql: Optional[str], agrupar: Optional[str]) -> str:
    href = f"http://geoserver/wfs?service=WFS&version=1.0.0&request=GetFeature&typeName={quote(gs_layer, safe=':')}"
    if cql:
        href += f"&CQL_FILTER={quote(cql, safe='')}"
    href_xml = escape(href, {'"': '&quot;'})
    funciones = ['Count'] if agrupar and agrupar == campo else ['Count', 'Sum', 'Average']
    entradas = ''.join(_literal('function', f) for f in funciones)
    if agrupar:
        entradas += _literal('groupByAttributes', agrupar)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<wps:Execute version="1.0.0" service="WPS" xmlns:wps="http://www.opengis.net/wps/1.0.0" '
        'xmlns:ows="http://www.opengis.net/ows/1.1" xmlns:xlink="http://www.w3.org/1999/xlink">'
        '<ows:Identifier>gs:Aggregate</ows:Identifier><wps:DataInputs>'
        '<wps:Input><ows:Identifier>features</ows:Identifier>'
        f'<wps:Reference mimeType="text/xml; subtype=wfs-collection/1.0" xlink:href="{href_xml}" method="GET"/></wps:Input>'
        f'{_literal("aggregationAttribute", campo)}{entradas}{_literal("singlePass", "true")}'
        '</wps:DataInputs><wps:ResponseForm><wps:RawDataOutput mimeType="application/json">'
        '<ows:Identifier>result</ows:Identifier></wps:RawDataOutput></wps:ResponseForm></wps:Execute>'
    )


def _numero(valor: Any, entero: bool = False) -> Optional[float]:
    if not isinstance(valor, (int, float)) or isinstance(valor, bool):
        return None
    return int(valor) if entero else round(float(valor), 4)


def leer_agregado(datos: dict, agrupado: bool, top: int) -> dict:
    funciones = [f.lower() for f in datos.get('AggregationFunctions') or []]
    filas = datos.get('AggregationResults') or []
    nombres = {'count': 'conteo', 'sum': 'suma', 'average': 'promedio'}
    desplazamiento = 1 if agrupado else 0

    def fila_a_dict(fila: list) -> dict:
        salida = {}
        for indice, funcion in enumerate(funciones):
            valor = fila[indice + desplazamiento] if len(fila) > indice + desplazamiento else None
            salida[nombres.get(funcion, funcion)] = _numero(valor, entero=funcion == 'count')
        return salida

    if not agrupado:
        return fila_a_dict(filas[0]) if filas else {}

    clases = [{'clase': str(fila[0]), **fila_a_dict(fila)} for fila in filas if fila and fila[0] is not None]
    nulas = [fila_a_dict(fila) for fila in filas if fila and fila[0] is None]
    clases.sort(key=lambda c: c.get('conteo') or 0, reverse=True)
    resto = clases[top:]
    resultado = {
        'clases': clases[:top],
        'otras': {'clases': len(resto), 'conteo': sum(c.get('conteo') or 0 for c in resto)} if resto else None,
    }
    if nulas:
        resultado['sin_valor'] = {'conteo': sum(n.get('conteo') or 0 for n in nulas)}
    return resultado


def con_municipios(resultado: dict) -> None:
    for clase in resultado.get('clases') or []:
        municipio = municipio_por_valor(clase['clase'])
        if municipio:
            clase.update({'clave': municipio['clave'], 'nombre': municipio['nombre']})


def _desde_cache(clave: tuple) -> Optional[dict]:
    with _candado_cache:
        guardado = _cache.get(clave)
        if guardado and time.monotonic() - guardado[0] < TTL_CACHE_S:
            return dict(guardado[1])
    return None


def _a_cache(clave: tuple, valor: dict) -> None:
    with _candado_cache:
        if len(_cache) >= MAX_CACHE:
            _cache.pop(next(iter(_cache)))
        _cache[clave] = (time.monotonic(), valor)


def layer_stats(
    layer: str,
    field: Optional[str] = None,
    group_by: Optional[str] = None,
    municipio: Optional[str | int] = None,
    year: Optional[str] = None,
    month: Optional[int] = None,
    top: int = 10,
    municipios: Optional[list[str | int]] = None,
) -> dict:
    node, gs_workspace, gs_layer, partes = resolver_consulta(layer, municipio=municipio, year=year, month=month, municipios=municipios)
    cql = ' AND '.join(partes) if partes else None
    filtros = {k: v for k, v in (('municipio', municipio), ('municipios', municipios), ('year', year), ('month', month)) if v}
    cabecera: dict[str, Any] = {'layer': {'id': node.get('id') or layer, 'label': node.get('label')}, 'filtros': filtros}
    if node.get('id') and node['id'] != layer:
        cabecera['resuelto_de'] = layer
    clave = (gs_layer, field, group_by, cql, top)
    guardado = _desde_cache(clave)
    if guardado is not None:
        return {**guardado, **cabecera}

    base = settings.GEOSERVER_URL.rstrip('/')
    resultado: dict[str, Any] = {}

    if field or group_by:
        campos = campos_cacheados(base, gs_workspace, gs_layer, campos_de_capa)
        campo = validar_campo(field, campos, TIPOS_NUMERICOS, 'campo numérico (field)')
        por_municipio = bool(group_by) and group_by == (node.get('searchMeta') or {}).get('municipioField')
        agrupar = validar_campo(group_by, campos, TIPOS_TEXTO | TIPOS_NUMERICOS if por_municipio else TIPOS_TEXTO, 'campo de clase (group_by)')
        if not techo_wps.consumir():
            raise ValueError('Se alcanzó el límite de cálculos por ahora. Intenta en unos minutos o pide solo el conteo.')
        cuerpo = construir_agregado(gs_layer, campo or agrupar, cql, agrupar)
        datos = _pedir('POST', f"{base}/ows", content=cuerpo.encode('utf-8'), headers={'Content-Type': 'text/xml'}).json()
        if campo:
            resultado['campo'] = campo
        if agrupar:
            resultado['agrupado_por'] = agrupar
        resultado.update(leer_agregado(datos, agrupado=bool(agrupar), top=top))
        if por_municipio:
            con_municipios(resultado)

    if 'conteo' not in resultado:
        resultado['conteo'] = contar(base, gs_workspace, gs_layer, cql)

    _a_cache(clave, resultado)
    return {**resultado, **cabecera}
