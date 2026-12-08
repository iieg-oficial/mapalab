from app.routers.layers import _flatten_tree
from servers import resolve
from servers.busqueda import buscar, indice_de_capas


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
