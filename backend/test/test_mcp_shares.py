from types import SimpleNamespace

import pytest

import servers.compartidos as compartidos
import servers.municipios as municipios
import servers.shares as shares
from servers.blindaje import Techo

CATALOGO = {'homicidio_doloso', 'poblacion'}


@pytest.fixture(autouse=True)
def catalogo(monkeypatch):
    monkeypatch.setattr(shares, '_resolve_layer_fuzzy', lambda ref: {'id': ref} if ref in CATALOGO else None)
    monkeypatch.setattr(shares, 'techo_compartidos', Techo(por_minuto=100, por_dia=1000))


@pytest.fixture
def capturado(monkeypatch):
    llamadas = {}

    def falso(**kwargs):
        llamadas.update(kwargs)
        return {'id': 'x', 'kind': 'single', 'url': 'u', 'embed_html': 'e'}

    monkeypatch.setattr(shares, 'create_single_share', falso)
    monkeypatch.setattr(shares, 'create_swipe_share', falso)
    return llamadas


def test_create_map_descarta_filtros_y_resuelve_capas(capturado):
    shares.create_map(layers=[{'slug': 'homicidio_doloso', 'filters': {'cql': 'INCLUDE'}}])
    assert capturado['layers'] == [{'slug': 'homicidio_doloso'}]


def test_create_map_rechaza_capas_que_no_existen(capturado):
    with pytest.raises(ValueError, match='No existe la capa'):
        shares.create_map(layers=['tabla_secreta'])


def test_create_map_rechaza_selected_ajeno(capturado):
    with pytest.raises(ValueError, match='selected'):
        shares.create_map(layers=['poblacion'], selected='homicidio_doloso')


def test_create_map_rechaza_vista_fuera_de_jalisco(capturado):
    with pytest.raises(ValueError, match='view'):
        shares.create_map(layers=['poblacion'], view={'zoom': 8, 'lat': 40, 'lon': -3})


def test_create_swipe_acota_etiquetas_y_resuelve_paneles(capturado):
    shares.create_swipe(pane_a_layers=['poblacion'], pane_b_layers=['homicidio_doloso'], label_a='  Población  ')
    assert capturado['label_a'] == 'Población'
    assert capturado['pane_b_layers'] == [{'slug': 'homicidio_doloso'}]
    with pytest.raises(ValueError, match='label_b'):
        shares.create_swipe(pane_a_layers=['poblacion'], pane_b_layers=['poblacion'], label_b='x' * 61)


def test_el_techo_se_cobra_antes_de_resolver_capas(capturado, monkeypatch):
    monkeypatch.setattr(shares, 'techo_compartidos', Techo(por_minuto=1, por_dia=10))
    shares.create_map(layers=['poblacion'])
    with pytest.raises(ValueError, match='límite'):
        shares.create_map(layers=['tabla_secreta'] * 60)


def test_persistir_no_da_embed_fuera_de_beta(mock_mapalab_db, monkeypatch):
    monkeypatch.setattr(compartidos.ShareRepository, 'upsert', lambda **kwargs: SimpleNamespace(id=kwargs['share_id'], kind=kwargs['kind']))
    envelope = {'version': 2, 'kind': 'single', 'payload': {'layers': [{'slug': 'poblacion'}]}}
    monkeypatch.setattr(compartidos, 'ES_BETA', False)
    assert 'embed_html' not in compartidos._persist_share(envelope)
    monkeypatch.setattr(compartidos, 'ES_BETA', True)
    assert 'LLAVE_PUBLICA_DEL_SITIO' in compartidos._persist_share(envelope)['embed_html']


def test_create_map_abre_en_3d_con_capas_del_mapa(capturado):
    shares.create_map(layers=['poblacion'], vista_3d={'inclinacion': 60, 'rumbo': -30.25, 'extruir': ['poblacion', 'poblacion']})
    assert capturado['vista3d'] == {'pitch': 60, 'bearing': -30.2, 'exaggeration': 1.5, 'extruir': ['poblacion']}


@pytest.mark.parametrize('vista,mensaje', [
    ({'extruir': ['homicidio_doloso']}, 'capas del mapa'),
    ({'extruir': ['tabla_secreta']}, 'capas del mapa'),
    ({'inclinacion': 90}, 'vista_3d inválida'),
    ({'exageracion': 0}, 'vista_3d inválida'),
    ({'altura': 3}, None),
])
def test_create_map_valida_la_vista_3d(capturado, vista, mensaje):
    if mensaje is None:
        shares.create_map(layers=['poblacion'], vista_3d=vista)
        assert 'altura' not in capturado['vista3d']
        return
    with pytest.raises(ValueError, match=mensaje):
        shares.create_map(layers=['poblacion'], vista_3d=vista)


def test_create_swipe_acepta_extruir_capas_de_cualquier_lado(capturado):
    shares.create_swipe(pane_a_layers=['poblacion'], pane_b_layers=['homicidio_doloso'], vista_3d={'extruir': ['homicidio_doloso']})
    assert capturado['vista3d']['extruir'] == ['homicidio_doloso']


@pytest.fixture
def temporal(monkeypatch):
    nodos = {
        'homicidio_doloso': {'id': 'homicidio_doloso', 'label': 'Homicidio doloso', 'searchMeta': {'hasMunicipio': True, 'municipioField': 'clave_municipio'}},
        'poblacion': {'id': 'poblacion', 'label': 'Población'},
    }
    monkeypatch.setattr(shares, '_resolve_layer_fuzzy', lambda ref: {'id': ref, 'label': nodos[ref]['label'], 'node': nodos[ref]} if ref in nodos else None)
    monkeypatch.setattr(shares, 'periodicidad_detallada', lambda node: {2024: set()} if node['id'] == 'homicidio_doloso' else {})
    monkeypatch.setattr(shares, 'filtro_de_fecha', lambda node, year, month=None: f'fecha={year}')
    return nodos


def test_year_solo_filtra_las_capas_temporales(capturado, temporal):
    shares.create_map(layers=['homicidio_doloso', 'poblacion'], year='2024')
    assert capturado['layers'] == [{'slug': 'homicidio_doloso', 'filters': {'date': 'fecha=2024'}}, {'slug': 'poblacion'}]


def test_municipio_filtra_de_verdad_las_capas_que_lo_soportan(capturado, temporal, monkeypatch):
    monkeypatch.setattr(municipios, 'resolver_municipio', lambda texto: {'clave': '14039', 'nombre': 'Guadalajara'})
    shares.create_map(layers=['homicidio_doloso', 'poblacion'], municipio='Guadalajara')
    assert capturado['layers'][0]['filters'] == {'municipio': "clave_municipio = '14039'"}
    assert capturado['municipios'] == {'source': 'iieg', 'selected': ['14039']}
    with pytest.raises(ValueError, match='Ninguna capa'):
        shares.create_map(layers=['poblacion'], municipio='Guadalajara')


def test_swipe_por_anios_conserva_anotaciones_y_posicion(capturado, temporal):
    anotacion = {'id': 'a', 'type': 'Text', 'geometry': {'type': 'Point', 'coordinates': [-103.3, 20.6]}}
    shares.create_swipe(layer='homicidio_doloso', year_a='2024', year_b='2023', position=0.3, annotations=[anotacion])
    assert capturado['position'] == 0.3 and capturado['annotations'] == [anotacion]
    with pytest.raises(ValueError, match='distintos'):
        shares.create_swipe(layer='homicidio_doloso', year_a='2024', year_b='2024')


MUNICIPIOS = {'Guadalajara': '14039', 'Zapopan': '14120', 'gdl': '14039'}


@pytest.fixture
def grupo(monkeypatch):
    monkeypatch.setattr(municipios, 'resolver_municipio', lambda texto: {'clave': MUNICIPIOS[texto], 'nombre': texto})


def test_municipios_filtra_el_grupo_con_in_y_sin_repetir(capturado, temporal, grupo):
    shares.create_map(layers=['homicidio_doloso'], municipios=['Guadalajara', 'Zapopan', 'gdl'])
    assert capturado['layers'][0]['filters'] == {'municipio': "clave_municipio IN ('14039','14120')"}
    assert capturado['municipios'] == {'source': 'iieg', 'selected': ['14039', '14120']}


def test_municipio_y_municipios_no_van_juntos(capturado, temporal, grupo):
    with pytest.raises(ValueError, match='no ambos'):
        shares.create_map(layers=['homicidio_doloso'], municipio='Zapopan', municipios=['Guadalajara'])


def test_estadisticas_abre_el_panel_de_la_capa_elegida(capturado, temporal):
    shares.create_map(layers=['poblacion', 'homicidio_doloso'], selected='homicidio_doloso', estadisticas=True)
    assert capturado['estadisticas'] == {'capa': 'homicidio_doloso'}
    shares.create_map(layers=['poblacion'])
    assert capturado['estadisticas'] is None


def test_estadisticas_en_el_comparador_por_anios(capturado, temporal, grupo):
    shares.create_swipe(layer='homicidio_doloso', year_a='2024', year_b='2023', municipios=['Zapopan'], estadisticas=True)
    assert capturado['estadisticas'] == {'capa': 'homicidio_doloso'}
    assert capturado['municipios'] == {'source': 'iieg', 'selected': ['14120']}


def test_create_map_avisa_de_las_capas_sin_municipio(capturado, temporal, monkeypatch):
    monkeypatch.setattr(municipios, 'resolver_municipio', lambda texto: {'clave': '14039', 'nombre': 'Guadalajara'})
    monkeypatch.setattr(shares, 'create_single_share', lambda **kw: {'id': 'x'})
    resultado = shares.create_map(layers=['homicidio_doloso', 'poblacion'], municipio='Guadalajara')
    assert resultado['capas_sin_municipio'] == ['poblacion']
    assert 'poblacion' in resultado['avisos'][0]
    sin_aviso = shares.create_map(layers=['homicidio_doloso'], municipio='Guadalajara')
    assert 'capas_sin_municipio' not in sin_aviso and 'avisos' not in sin_aviso


def test_create_swipe_avisa_del_lado_sin_municipio(capturado, temporal, monkeypatch):
    monkeypatch.setattr(municipios, 'resolver_municipio', lambda texto: {'clave': '14039', 'nombre': 'Guadalajara'})
    monkeypatch.setattr(shares, 'create_swipe_share', lambda **kw: {'id': 'x'})
    resultado = shares.create_swipe(pane_a_layers=['homicidio_doloso'], pane_b_layers=['poblacion'], municipio='Guadalajara')
    assert resultado['capas_sin_municipio'] == ['poblacion']
    assert resultado['avisos']


def test_el_encuadre_que_falla_se_avisa(monkeypatch):
    monkeypatch.setattr(compartidos, '_persist_share', lambda envelope: {'id': 'x'})

    def falla(claves, srid=4326):
        raise RuntimeError('sin bd')

    monkeypatch.setattr(compartidos, 'bbox_de_municipios', falla)
    resultado = compartidos.create_single_share(layers=[{'slug': 'a'}], municipios={'source': 'iieg', 'selected': ['14039']})
    assert 'Jalisco' in resultado['avisos'][0]
    monkeypatch.setattr(compartidos, 'bbox_de_municipios', lambda claves, srid=4326: [-103.5, 20.6, -103.3, 20.8])
    assert 'avisos' not in compartidos.create_single_share(layers=[{'slug': 'a'}], municipios={'source': 'iieg', 'selected': ['14039']})
    assert 'avisos' not in compartidos.create_swipe_share([{'slug': 'a'}], [{'slug': 'a'}])
