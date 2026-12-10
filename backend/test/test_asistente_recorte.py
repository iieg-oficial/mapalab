import json

from app.services.asistente import _fuente_de, _respuesta_temas
from app.services.asistente_recorte import MAX_RESULTADO, recortar_resultado


def _capas(n: int) -> list[dict]:
    return [{'id': f'capa_{i}', 'nombre': f'Capa número {i} con un nombre largo'} for i in range(n)]


def test_lo_que_cabe_no_cambia() -> None:
    texto = json.dumps(_capas(3))
    assert recortar_resultado(texto) == texto


def test_una_lista_grande_queda_en_json_valido_con_total() -> None:
    datos = json.loads(recortar_resultado(json.dumps(_capas(200))))
    assert datos['truncado'] is True and datos['total'] == 200
    assert 0 < len(datos['resultados']) < 200
    assert datos['resultados'][0]['id'] == 'capa_0'


def test_un_objeto_recorta_sus_listas_y_conserva_lo_demas() -> None:
    temas = [{'tema': f'Tema {i}', 'capas': i, 'subtemas': ['Uno', 'Dos', 'Tres']} for i in range(150)]
    texto = recortar_resultado(json.dumps({'temas': temas}))
    datos = json.loads(texto)
    assert len(texto) <= MAX_RESULTADO
    assert datos['truncado'] is True and datos['total'] == {'temas': 150}
    assert _respuesta_temas(texto).startswith('Estos son los temas del visor')


def test_un_conteo_grande_conserva_el_conteo() -> None:
    texto = json.dumps({'capa': 'Primaria', 'id': 'primaria', 'filtros': {}, 'conteo': 525, 'clases': [{'clase': f'c{i}', 'n': i} for i in range(400)]})
    assert _fuente_de(recortar_resultado(texto))['conteo'] == 525


def test_texto_que_no_es_json_se_corta_por_caracteres() -> None:
    assert recortar_resultado('x' * 5000) == 'x' * MAX_RESULTADO


def test_una_cadena_larga_se_acorta_y_conserva_lo_demas() -> None:
    datos = json.loads(recortar_resultado(json.dumps({'conteo': 525, 'nota': 'x' * 5000})))
    assert datos['conteo'] == 525 and datos['truncado'] is True and len(datos['nota']) <= 301


def test_lo_que_no_cabe_de_ningun_modo_regresa_un_aviso_valido() -> None:
    datos = json.loads(recortar_resultado(json.dumps({f'campo_{i}': 'x' * 290 for i in range(20)})))
    assert datos['truncado'] is True and 'error' in datos
