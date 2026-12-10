import json

from app.services import asistente
from app.services import asistente_alcance as alcance
from app.services.asistente_parseo import capas_de
from test.test_asistente_suponer import CAPAS, _correr, _llamada, simulado  # noqa: F401


def test_el_bloque_lleva_las_candidatas() -> None:
    bloque = asistente.bloque_previo(capas_de(CAPAS))
    assert bloque.startswith('Ya busqué') and '- homicidio_doloso: Homicidio doloso' in bloque
    assert asistente.bloque_previo([]) is None


def test_capas_de_acepta_lista_o_resultados() -> None:
    assert [c['id'] for c in capas_de(CAPAS)] == ['homicidio_doloso', 'tasa_homicidio']
    assert capas_de(json.dumps({'resultados': [{'id': 'x', 'label': 'X'}]})) == [{'id': 'x', 'nombre': 'X'}]
    assert capas_de('no es json') == [] and capas_de('{}') == []


def test_municipio_en_prefiere_el_nombre_mas_largo() -> None:
    nombres = {'tlaquepaque', 'san pedro tlaquepaque', 'tonala'}
    assert alcance.municipio_en('robos en San Pedro Tlaquepaque', nombres) == 'san pedro tlaquepaque'
    assert alcance.municipio_en('robos en Jalisco', nombres) is None


def test_la_busqueda_previa_va_despues_de_las_instrucciones_y_una_sola_vez(simulado) -> None:
    recibidos, vueltas, llamadas = simulado
    vueltas += [
        _llamada('crear_mapa', capas=['homicidio_doloso'], municipio='Tonalá'),
        {'role': 'assistant', 'content': 'Mapa de Homicidio doloso en Tonalá.'},
    ]
    metricas: list[dict] = []
    _correr('hidrantes y homicidios', metricas)
    primera = recibidos[0]
    assert primera[0]['content'] == asistente.INSTRUCCIONES
    assert primera[1]['role'] == 'system' and 'homicidio_doloso' in primera[1]['content']
    assert primera[-1]['role'] == 'user'
    assert [n for n, _ in llamadas].count('buscar_capas') == 1
    assert {'tipo': 'previa', 'candidatas': ['homicidio_doloso', 'tasa_homicidio']} in metricas


def test_sin_candidatas_no_hay_bloque(simulado, monkeypatch) -> None:
    recibidos, vueltas, _ = simulado

    async def nada(cliente, texto):
        return []

    monkeypatch.setattr(asistente, '_candidatas', nada)
    vueltas += [{'role': 'assistant', 'content': 'Hay varios temas.'}]
    _correr('¿qué temas hay?')
    assert [m['role'] for m in recibidos[0]] == ['system', 'user']


def test_las_candidatas_cuentan_como_base(simulado) -> None:
    _, vueltas, _ = simulado
    vueltas += [{'role': 'assistant', 'content': 'Tengo la capa Homicidio doloso; puedo mapearla en Tonalá.'}]
    eventos = _correr('homicidios en Tonalá')
    assert alcance.FUERA not in [e.get('contenido') for e in eventos]


def test_prometer_sin_llamar_es_una_falla() -> None:
    from app.services import asistente_guardia as guardia
    assert guardia.problema('Voy a consultar las cifras para Zapopan.', '', False) == 'promesa'
    assert guardia.problema('Déjame buscar la capa.', '', False) == 'promesa'
    assert guardia.problema('En Zapopan hubo robos con violencia.', '', False) is None


def test_solo_es_base_si_la_respuesta_usa_una_candidata(simulado) -> None:
    _, vueltas, _ = simulado
    vueltas += [{'role': 'assistant', 'content': 'No puedo hacer sumas, solo mapas.'}]
    assert [e.get('contenido') for e in _correr('homicidios en Tonalá') if e['tipo'] == 'texto'] == [alcance.FUERA]
