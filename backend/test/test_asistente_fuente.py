import json

from app.services.asistente import _fuente_de


def test_la_fuente_trae_capa_conteo_y_filtros() -> None:
    texto = json.dumps({'capa': 'Hospitales', 'id': 'hospitales_imss', 'filtros': {'municipio': 'Guadalajara', 'year': '2024'}, 'conteo': 2})
    assert _fuente_de(texto) == {'capa': 'Hospitales', 'id': 'hospitales_imss', 'conteo': 2, 'municipio': 'Guadalajara', 'year': '2024'}


def test_sin_filtros_no_manda_llaves_vacias() -> None:
    assert _fuente_de(json.dumps({'capa': 'Primaria', 'id': 'primaria', 'filtros': {}, 'conteo': 525})) == {'capa': 'Primaria', 'id': 'primaria', 'conteo': 525}


def test_lo_que_no_es_un_conteo_no_es_fuente() -> None:
    assert _fuente_de('Error de la tool') is None
    assert _fuente_de(json.dumps({'url': 'https://x/mapa?s=abc'})) is None


def test_la_clave_del_municipio_se_muestra_con_su_nombre() -> None:
    texto = json.dumps({'capa': 'Primaria', 'id': 'primaria', 'filtros': {'municipio': '14120'}, 'conteo': 525})
    assert _fuente_de(texto, {'14120': 'Zapopan'})['municipio'] == 'Zapopan'
