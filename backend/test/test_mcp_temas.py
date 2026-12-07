import pytest

from servers.herramientas_lite import nombres_claros, temas_del_arbol


def capa(id_: str, label: str) -> dict:
    return {'id': id_, 'label': label, 'wmsConfig': {'workspace': 'x'}}


ARBOL = [
    {'id': 'educacion', 'label': 'Educación', 'children': [
        {'id': 'oferta', 'label': 'Oferta e infraestructura ', 'children': [
            capa('preescolar', 'Preescolar'),
            capa('primaria', 'Primaria'),
        ]},
        capa('alfabetizacion', 'Alfabetización'),
    ]},
    {'id': 'salud', 'label': 'Salud', 'children': [capa('hospitales', 'Hospitales')]},
    {'id': 'ortofotos', 'label': 'Ortofotos', 'children': []},
]


def test_sin_tema_lista_los_temas_con_capas() -> None:
    resultado = temas_del_arbol(ARBOL)
    assert resultado == {'temas': [
        {'tema': 'Educación', 'capas': 3, 'subtemas': ['Oferta e infraestructura']},
        {'tema': 'Salud', 'capas': 1, 'subtemas': []},
    ]}


def test_con_tema_abre_subtemas_y_capas_sin_acentos() -> None:
    resultado = temas_del_arbol(ARBOL, 'educacion')
    assert resultado['tema'] == 'Educación'
    assert resultado['subtemas'] == [{'subtema': 'Oferta e infraestructura', 'capas': 2}]
    assert resultado['capas'] == [{'id': 'alfabetizacion', 'nombre': 'Alfabetización'}]


def test_abre_un_subtema_anidado() -> None:
    resultado = temas_del_arbol(ARBOL, 'Oferta e infraestructura')
    assert [c['id'] for c in resultado['capas']] == ['preescolar', 'primaria']


def test_tema_inexistente_explica_que_hacer() -> None:
    with pytest.raises(ValueError, match='sin argumento'):
        temas_del_arbol(ARBOL, 'astronomia')


def test_nombres_repetidos_llevan_su_grupo() -> None:
    arbol = [{'id': 'salud', 'label': 'Salud', 'children': [
        {'id': 'n1', 'label': 'Primer nivel', 'children': [capa('ss1', 'Secretaría de Salud')]},
        {'id': 'n2', 'label': 'Segundo nivel ', 'children': [capa('ss2', 'Secretaría de Salud'), capa('imss', 'IMSS')]},
    ]}]
    assert nombres_claros(arbol) == {'ss1': 'Secretaría de Salud (Primer nivel)', 'ss2': 'Secretaría de Salud (Segundo nivel)'}
