import pytest

from app.routers.layers import _flatten_tree
from servers import herramientas_lite as lite
from servers import resolve
from servers.busqueda import buscar, indice_de_capas, indice_de_nodos


def capa(id_: str, label: str, **extra: object) -> dict:
    return {'id': id_, 'label': label, 'wmsConfig': {'workspace': 'x'}, **extra}


ARBOL = [
    {'id': 'general', 'label': 'General', 'children': [
        capa('limite_estatal', 'Límite estatal', hiddenInMenu=True),
        capa('cabeceras', 'Cabeceras municipales'),
        {'id': 'atlas', 'label': 'Atlas de carreteras', 'hiddenInMenu': True, 'children': [
            capa('carretera_libre', 'Carretera libre'),
        ]},
    ]},
    {'id': 'eventos', 'label': 'Eventos', 'hiddenInMenu': True, 'children': [capa('sismo', 'Sismo')]},
]


def test_el_indice_del_mcp_omite_ocultas_y_sus_hijas() -> None:
    assert set(indice_de_capas(ARBOL)) == {'cabeceras'}
    assert buscar(indice_de_capas(ARBOL), 'carretera') == []


def test_el_endpoint_de_busqueda_omite_ocultas_y_sus_hijas() -> None:
    assert set(_flatten_tree(ARBOL)) == {'general', 'cabeceras'}


def test_buscar_por_tema_omite_ocultas(monkeypatch) -> None:
    monkeypatch.setattr(resolve, 'get_cached_state', lambda: {'tree': ARBOL})
    assert [c['id'] for c in resolve.search_by_theme('General')] == ['cabeceras']
    assert resolve.search_by_theme('Eventos') == []


ARBOL_GRUPOS = [
    {'id': 'salud', 'label': 'Salud', 'children': [
        {'id': 'segundo_nivel', 'label': 'Segundo nivel', 'children': [capa(f'h{n}', f'Hospital {n}') for n in range(10)]},
        {'id': 'tercer_nivel', 'label': 'Tercer nivel', 'children': [
            capa('t1', 'Alta especialidad'),
            capa('t2', 'Oculta', hiddenInMenu=True),
            capa('t3', 'Apagada', disabled=True),
        ]},
        {'id': 'marginacion', 'label': 'Marginación', 'hiddenInMenu': True, 'children': [capa('grado', 'Grado de marginación')]},
    ]},
]


def test_el_indice_con_grupos_solo_cuenta_hojas_visibles() -> None:
    indice = indice_de_nodos(ARBOL_GRUPOS, incluir_grupos=True)
    assert indice['tercer_nivel']['hojas'] == ['t1']
    assert indice['salud']['tipo'] == 'grupo' and 'marginacion' not in indice and 'grado' not in indice
    assert set(indice_de_capas(ARBOL_GRUPOS)) == {f'h{n}' for n in range(10)} | {'t1'}


def test_crear_mapa_expande_grupos_con_tope_y_aviso(monkeypatch) -> None:
    monkeypatch.setattr(lite, 'capa_visible', lambda ref: ref)
    capas, avisos = lite.expandir_capas(['segundo_nivel', 'h0', 't1'], ARBOL_GRUPOS)
    assert capas == [f'h{n}' for n in range(lite.MAX_CAPAS)] and avisos
    assert lite.expandir_capas(['tercer_nivel'], ARBOL_GRUPOS) == (['t1'], [])


def test_un_id_de_capa_oculta_se_rechaza(monkeypatch) -> None:
    monkeypatch.setattr(lite, '_arbol', lambda: ARBOL_GRUPOS)
    monkeypatch.setattr(lite, 'resolver_capa', lambda ref: {'id': ref})
    assert lite.capa_visible('t1') == 't1'
    for oculta in ('t2', 'grado'):
        with pytest.raises(ValueError, match='no está disponible'):
            lite.capa_visible(oculta)


def test_temas_no_muestra_ocultas() -> None:
    raiz = lite.temas_del_arbol(ARBOL_GRUPOS)
    assert raiz['temas'][0]['capas'] == 11 and 'Marginación' not in raiz['temas'][0]['subtemas']
    with pytest.raises(ValueError):
        lite.temas_del_arbol(ARBOL_GRUPOS, 'Marginación')
    assert [c['id'] for c in lite.temas_del_arbol(ARBOL_GRUPOS, 'Tercer nivel')['capas']] == ['t1']
