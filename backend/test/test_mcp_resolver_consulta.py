import pytest

import servers.layers as layers
import servers.municipios as municipios

NODO = {'id': 'bachillerato', 'wmsConfig': {
    'workspace': 'educacion', 'geoserverWorkspace': 'educacion', 'geoserverLayer': 'centros_educativos',
    'cqlFilter': "nivel_educativo ILIKE 'Bachillerato'",
}}


@pytest.fixture
def arbol(monkeypatch):
    nodo = {'id': NODO['id'], 'wmsConfig': dict(NODO['wmsConfig'])}
    monkeypatch.setattr(layers, 'get_cached_state', lambda: {'tree': [nodo], 'workspaces': []})
    monkeypatch.setattr(layers, 'resolver_capa', lambda ref: {'id': nodo['id'], 'node': nodo})
    monkeypatch.setattr(layers, 'filtro_de_fecha', lambda node, year, month=None: f"(fecha >= '{year}-01-01')" if year else None)
    return nodo


def test_aplica_el_filtro_base_de_la_capa(arbol):
    _, workspace, capa, partes = layers.resolver_consulta('bachillerato', year='2024')
    assert (workspace, capa) == ('educacion', 'educacion:centros_educativos')
    assert partes[0] == "(nivel_educativo ILIKE 'Bachillerato')"
    assert len(partes) == 2


def test_prefiere_el_nombre_wfs_de_la_capa(arbol):
    arbol['wmsConfig']['wfsLayerName'] = 'educacion:centros_wfs'
    assert layers.resolver_consulta('bachillerato')[2] == 'educacion:centros_wfs'


def test_rechaza_capas_sin_wfs(arbol):
    arbol['wmsConfig']['wfsAvailable'] = False
    with pytest.raises(ValueError, match='no publica'):
        layers.resolver_consulta('bachillerato')


def test_rechaza_nombres_de_capa_que_no_son_de_geoserver(arbol):
    arbol['wmsConfig']['wfsLayerName'] = 'x" onload="y'
    with pytest.raises(ValueError, match='WFS'):
        layers.resolver_consulta('bachillerato')


def test_rechaza_municipio_en_capa_sin_municipio(arbol, monkeypatch):
    monkeypatch.setattr(municipios, 'resolver_municipio', lambda texto: {'clave': '14039', 'nombre': 'Guadalajara'})
    with pytest.raises(ValueError, match='no soporta filtro por municipio'):
        layers.resolver_consulta('bachillerato', municipio='Guadalajara')


def test_filtra_por_municipio_con_el_campo_de_la_capa(arbol, monkeypatch):
    arbol['searchMeta'] = {'hasMunicipio': True, 'municipioField': 'clave_municipio'}
    monkeypatch.setattr(municipios, 'resolver_municipio', lambda texto: {'clave': '14039', 'nombre': 'Guadalajara'})
    assert layers.resolver_consulta('bachillerato', municipio='gdl')[3][-1] == "clave_municipio = '14039'"


def test_rechaza_rasteres_aunque_digan_tener_wfs(arbol):
    arbol['geometryType'] = 'raster'
    with pytest.raises(ValueError, match='es ráster'):
        layers.resolver_consulta('bachillerato')
    assert layers._capabilities_from_node(arbol)['consultableWfs'] is False


def test_filtra_por_un_grupo_de_municipios(arbol, monkeypatch):
    arbol['searchMeta'] = {'hasMunicipio': True, 'municipioField': 'clave_municipio'}
    claves = {'gdl': '14039', 'zap': '14120'}
    monkeypatch.setattr(municipios, 'resolver_municipio', lambda texto: {'clave': claves[texto], 'nombre': texto})
    partes = layers.resolver_consulta('bachillerato', municipios=['gdl', 'zap'])[3]
    assert partes[-1] == "clave_municipio IN ('14039','14120')"


def test_municipio_y_municipios_no_van_juntos(arbol):
    with pytest.raises(ValueError, match='no ambos'):
        layers.resolver_consulta('bachillerato', municipio='gdl', municipios=['zap'])


@pytest.fixture
def sin_campo(arbol, monkeypatch):
    arbol['searchMeta'] = {'hasMunicipio': True}
    arbol['wmsConfig']['geoserverWorkspace'] = 'educacion'
    monkeypatch.setattr(municipios, 'resolver_municipio', lambda texto: {'clave': '14039', 'nombre': 'Guadalajara'})
    cajas = []
    monkeypatch.setattr(layers, 'bbox_de_municipios', lambda claves, srid=4326: cajas.append((claves, srid)) or [2300000.4, 1000.2, 2310000.1, 1010.8])
    return cajas


def test_sin_campo_de_municipio_cae_a_bbox_con_la_geometria_real(sin_campo, monkeypatch):
    import servers.estadisticas as est
    est._campos_cache.clear()
    monkeypatch.setattr(est, 'campos_de_capa', lambda *a: {'the_geom': 'point', 'nombre': 'string'})
    filtro = layers.resolver_consulta('bachillerato', municipio='gdl')[3][-1]
    assert filtro == "BBOX(the_geom, 2300000, 1000, 2310001, 1011, 'EPSG:6368')"
    assert sin_campo == [(['14039'], 6368)]


def test_bbox_usa_geom_si_geoserver_no_responde(sin_campo, monkeypatch):
    import servers.estadisticas as est
    est._campos_cache.clear()

    def falla(*a):
        raise ValueError('sin geoserver')

    monkeypatch.setattr(est, 'campos_de_capa', falla)
    assert layers.resolver_consulta('bachillerato', municipio='gdl')[3][-1].startswith('BBOX(geom, ')


def test_sin_campo_y_sin_bbox_no_soporta_municipio(sin_campo, monkeypatch):
    monkeypatch.setattr(layers, 'bbox_de_municipios', lambda claves, srid=4326: None)
    with pytest.raises(ValueError, match='no soporta filtro por municipio'):
        layers.resolver_consulta('bachillerato', municipio='gdl')


def test_capabilities_expone_el_tipo_del_campo_de_municipio(arbol):
    arbol['searchMeta'] = {'hasMunicipio': True, 'municipioField': 'municipio', 'municipioFieldType': 'nombre'}
    assert layers._capabilities_from_node(arbol)['municipioFieldType'] == 'nombre'
