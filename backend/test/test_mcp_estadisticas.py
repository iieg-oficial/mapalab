from types import SimpleNamespace

import pytest

import servers.estadisticas as est
from servers.blindaje import Techo

CAMPOS = {'featureTypes': [{'properties': [
    {'name': 'geom', 'type': 'gml:MultiPolygon', 'localType': 'MultiPolygon'},
    {'name': 'cultivo', 'type': 'xsd:string', 'localType': 'string'},
    {'name': 'superficie', 'type': 'xsd:number', 'localType': 'number'},
]}]}


@pytest.fixture
def geoserver(monkeypatch):
    llamadas = []
    respuestas = {}

    def pedir(metodo, url, **kwargs):
        llamadas.append((metodo, url, kwargs.get('content')))
        if 'DescribeFeatureType' in url:
            return SimpleNamespace(json=lambda: CAMPOS)
        if 'resultType=hits' in url:
            return SimpleNamespace(text='<wfs:FeatureCollection numberMatched="208" numberReturned="0"/>')
        return SimpleNamespace(json=lambda: respuestas['wps'])

    est._cache.clear()
    est._campos_cache.clear()
    monkeypatch.setattr(est, '_pedir', pedir)
    monkeypatch.setattr(est, 'techo_wps', Techo(por_minuto=5, por_dia=50))
    monkeypatch.setattr(est, 'resolver_consulta', lambda layer, **kw: (
        {'id': layer, 'label': 'Cultivos'}, 'agro', 'agro:cultivos',
        ["municipio = '120'"] if kw.get('municipio') else [],
    ))
    return SimpleNamespace(llamadas=llamadas, respuestas=respuestas)


def test_el_conteo_simple_no_gasta_wps(geoserver):
    resultado = est.layer_stats('cultivos', municipio='Zapopan')
    assert resultado['conteo'] == 208
    assert resultado['filtros'] == {'municipio': 'Zapopan'}
    assert all(metodo == 'GET' for metodo, _, _ in geoserver.llamadas)
    assert 'CQL_FILTER=municipio' in geoserver.llamadas[0][1]


def test_suma_y_promedio_de_un_campo_numerico(geoserver):
    geoserver.respuestas['wps'] = {'AggregationFunctions': ['Average', 'Count', 'Sum'], 'AggregationResults': [[301.82, 4200, 1267644.97]]}
    resultado = est.layer_stats('cultivos', field='superficie')
    assert resultado['conteo'] == 4200 and resultado['suma'] == 1267644.97 and resultado['promedio'] == 301.82
    xml = geoserver.llamadas[-1][2].decode('utf-8')
    assert '<wps:LiteralData>superficie</wps:LiteralData>' in xml and 'Sum' in xml


def test_reparto_por_clase_ordena_y_junta_el_resto(geoserver):
    geoserver.respuestas['wps'] = {'AggregationFunctions': ['Count'], 'AggregationResults': [['Mango', 3], ['Maíz grano', 142], ['Agave', 40], [None, 9]]}
    resultado = est.layer_stats('cultivos', group_by='cultivo', top=2)
    assert resultado['clases'] == [{'clase': 'Maíz grano', 'conteo': 142.0}, {'clase': 'Agave', 'conteo': 40.0}]
    assert resultado['otras'] == {'clases': 1, 'conteo': 3.0}
    assert resultado['conteo'] == 208
    assert 'groupByAttributes' in geoserver.llamadas[1][2].decode('utf-8')


@pytest.mark.parametrize('argumentos,esperado', [
    ({'field': 'cultivo'}, 'superficie'),
    ({'group_by': 'superficie'}, 'cultivo'),
    ({'field': 'no_existe'}, 'superficie'),
])
def test_rechaza_campos_que_no_sirven_y_dice_cuales_si(geoserver, argumentos, esperado):
    with pytest.raises(ValueError, match=esperado):
        est.layer_stats('cultivos', **argumentos)


def test_la_cache_evita_repetir_la_consulta(geoserver):
    est.layer_stats('cultivos')
    est.layer_stats('cultivos')
    assert len(geoserver.llamadas) == 1


def test_el_techo_de_wps_corta_con_un_mensaje_claro(geoserver, monkeypatch):
    monkeypatch.setattr(est, 'techo_wps', Techo(por_minuto=0, por_dia=0))
    with pytest.raises(ValueError, match='solo el conteo'):
        est.layer_stats('cultivos', field='superficie')


def test_el_xml_del_wps_va_escapado():
    cuerpo = est.construir_agregado('agro:cultivos', 'superficie', "nombre = 'a&b'", 'cultivo<x>')
    assert 'cultivo&lt;x&gt;' in cuerpo and '&amp;CQL_FILTER=' in cuerpo and '<x>' not in cuerpo


def test_las_clases_nulas_se_reportan_y_el_conteo_es_entero():
    datos = {'AggregationFunctions': ['Count'], 'AggregationResults': [['maiz', 10.0], [None, 3.0]]}
    resultado = est.leer_agregado(datos, agrupado=True, top=5)
    assert resultado['clases'] == [{'clase': 'maiz', 'conteo': 10}]
    assert resultado['sin_valor'] == {'conteo': 3}


def test_la_cache_no_devuelve_los_filtros_de_otro(geoserver):
    est.layer_stats('cultivos', municipio='Zapopan')
    assert est.layer_stats('cultivos', municipio='14120')['filtros'] == {'municipio': '14120'}


def test_group_by_municipio_trae_clave_y_nombre(geoserver, monkeypatch):
    nodo = {'id': 'cultivos', 'label': 'Cultivos', 'searchMeta': {'hasMunicipio': True, 'municipioField': 'cultivo'}}
    monkeypatch.setattr(est, 'resolver_consulta', lambda layer, **kw: (nodo, 'agro', 'agro:cultivos', []))
    monkeypatch.setattr(est, 'municipio_por_valor', lambda v: {'clave': '14120', 'nombre': 'Zapopan'} if v == '14120' else None)
    geoserver.respuestas['wps'] = {'AggregationFunctions': ['Count'], 'AggregationResults': [['14120', 5], ['otro', 2]]}
    clases = est.layer_stats('cultivos', group_by='cultivo')['clases']
    assert clases[0] == {'clase': '14120', 'conteo': 5.0, 'clave': '14120', 'nombre': 'Zapopan'}
    assert 'nombre' not in clases[1]


def test_municipios_llega_a_la_consulta_y_a_los_filtros(geoserver, monkeypatch):
    recibido = {}

    def consulta(layer, **kw):
        recibido.update(kw)
        return {'id': layer, 'label': 'Cultivos'}, 'agro', 'agro:cultivos', []

    monkeypatch.setattr(est, 'resolver_consulta', consulta)
    resultado = est.layer_stats('cultivos', municipios=['Zapopan', 'Tonalá'])
    assert recibido['municipios'] == ['Zapopan', 'Tonalá']
    assert resultado['filtros'] == {'municipios': ['Zapopan', 'Tonalá']}
