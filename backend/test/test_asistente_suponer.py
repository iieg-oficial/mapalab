import asyncio
import json

import pytest

from app.services import asistente
from app.services.asistente_guardia import RECORDATORIOS
from servers import herramientas_lite as lite

CAPAS = json.dumps([{'id': 'homicidio_doloso', 'nombre': 'Homicidio doloso'}, {'id': 'tasa_homicidio', 'nombre': 'Tasa'}])


def _llamada(nombre: str, **argumentos) -> dict:
    return {'role': 'assistant', 'content': '', 'tool_calls': [{'function': {'name': nombre, 'arguments': argumentos}}]}


@pytest.fixture
def simulado(monkeypatch):
    recibidos: list[list[dict]] = []
    vueltas: list[dict] = []
    llamadas: list[tuple[str, dict]] = []
    respuestas = {
        'buscar_capas': CAPAS,
        'crear_mapa': json.dumps({'url': 'https://visor/mapa?s=abc123', 'year': '2025'}),
        'cifras': json.dumps({'capa': 'Homicidio doloso', 'id': 'homicidio_doloso', 'conteo': 41, 'filtros': {'municipio': 'Tonalá', 'year': '2025'}}),
    }

    async def chat(cliente, mensajes, tools, opciones=None):
        recibidos.append([dict(m) for m in mensajes])
        return {'message': vueltas.pop(0)}

    async def tools(cliente):
        return []

    async def llamar(cliente, nombre, argumentos):
        llamadas.append((nombre, argumentos))
        return respuestas[nombre], False

    monkeypatch.setattr(asistente, '_chat', chat)
    monkeypatch.setattr(asistente, '_tools_ollama', tools)
    monkeypatch.setattr(asistente, '_llamar_tool', llamar)
    return recibidos, vueltas, llamadas


def _correr(pregunta: str, metricas: list | None = None) -> list[dict]:
    async def juntar():
        return [json.loads(e) async for e in asistente.responder(pregunta, metricas=metricas)]
    return asyncio.run(juntar())


def test_si_pregunta_con_capas_encontradas_se_le_pide_suponer(simulado) -> None:
    recibidos, vueltas, _ = simulado
    vueltas += [
        _llamada('buscar_capas', texto='homicidios'),
        {'role': 'assistant', 'content': 'Encontré dos capas. ¿Cuál prefieres?'},
        _llamada('crear_mapa', capas=['homicidio_doloso'], municipio='Tonalá'),
        {'role': 'assistant', 'content': 'Mapa de Homicidio doloso en Tonalá. También hay Tasa.'},
    ]
    eventos = _correr('homicidios en Tonalá')
    assert recibidos[2][-1] == {'role': 'user', 'content': RECORDATORIOS['pregunta']}
    assert [e['contenido'] for e in eventos if e['tipo'] == 'texto'] == ['Mapa de Homicidio doloso en Tonalá. También hay Tasa.']


def test_si_insiste_en_preguntar_se_queda_su_texto(simulado) -> None:
    _, vueltas, _ = simulado
    vueltas += [
        _llamada('buscar_capas', texto='homicidios'),
        {'role': 'assistant', 'content': '¿Cuál prefieres?'},
        {'role': 'assistant', 'content': '¿Número o tasa?'},
    ]
    metricas: list = []
    eventos = _correr('homicidios', metricas)
    assert [e['contenido'] for e in eventos if e['tipo'] == 'texto'] == ['¿Número o tasa?']
    assert [m['falla'] for m in metricas if m['tipo'] == 'guardia'] == ['pregunta', 'pregunta']


def test_una_pregunta_de_listado_puede_terminar_preguntando(simulado) -> None:
    recibidos, vueltas, _ = simulado
    vueltas += [_llamada('buscar_capas', texto='educación'), {'role': 'assistant', 'content': 'Hay Rezago educativo. ¿Quieres verla?'}]
    _correr('¿Qué capas hay de educación?')
    assert len(recibidos) == 2


def test_crear_mapa_cuenta_la_capa_sin_otra_vuelta(simulado) -> None:
    recibidos, vueltas, llamadas = simulado
    vueltas += [_llamada('crear_mapa', capas=['homicidio_doloso'], municipio='Tonalá'), {'role': 'assistant', 'content': 'Mapa listo.'}]
    metricas: list = []
    eventos = _correr('homicidios en Tonalá', metricas)
    assert llamadas[-1] == ('cifras', {'capa': 'homicidio_doloso', 'municipio': 'Tonalá', 'year': '2025'})
    assert [e for e in eventos if e['tipo'] == 'fuente'] == [{'tipo': 'fuente', 'capa': 'Homicidio doloso', 'id': 'homicidio_doloso', 'conteo': 41, 'municipio': 'Tonalá', 'year': '2025'}]
    assert all(m['role'] != 'tool' or m['tool_name'] != 'cifras' for m in recibidos[-1])
    assert any(m.get('automatica') for m in metricas)


def test_no_cuenta_dos_veces_una_capa_ya_contada(simulado) -> None:
    _, vueltas, llamadas = simulado
    vueltas += [
        _llamada('cifras', capa='homicidio_doloso', municipio='Tonalá'),
        _llamada('crear_mapa', capas=['homicidio_doloso'], municipio='Tonalá'),
        {'role': 'assistant', 'content': 'En Tonalá hubo 41 homicidios en 2025.'},
    ]
    eventos = _correr('cuántos homicidios en Tonalá y muéstramelos')
    assert [n for n, _ in llamadas] == ['buscar_capas', 'cifras', 'crear_mapa']
    assert len([e for e in eventos if e['tipo'] == 'fuente']) == 1


@pytest.fixture
def años(monkeypatch):
    tabla = {'a': [2022, 2023, 2024], 'b': [2023, 2024, 2025], 'fija': [], 'una': [2024]}
    monkeypatch.setattr(lite, 'años_de', lambda capa: tabla[capa])


def test_año_comun_es_el_mas_reciente_compartido(años) -> None:
    assert lite.año_comun(['a']) == '2024'
    assert lite.año_comun(['a', 'b', 'fija']) == '2024'
    assert lite.año_comun(['fija']) is None


def test_comparar_sin_años_usa_penultimo_y_ultimo(años) -> None:
    assert lite.años_a_comparar('b', None, None) == ('2024', '2025')
    assert lite.años_a_comparar('b', '2023', None) == ('2023', '2025')
    assert lite.años_a_comparar('b', None, '2025') == ('2024', '2025')
    assert lite.años_a_comparar('una', None, None) == (None, None)


def test_años_de_lee_la_periodicidad_del_nodo(monkeypatch) -> None:
    monkeypatch.setattr(lite, 'resolver_capa', lambda capa: {'id': capa, 'node': {'id': capa, 'p': {2025: set(), 2023: set()}}})
    monkeypatch.setattr(lite, 'periodicidad_detallada', lambda nodo: nodo['p'])
    assert lite.años_de('x') == [2023, 2025]


def test_años_de_no_usa_proyecciones_si_hay_años_pasados(monkeypatch) -> None:
    monkeypatch.setattr(lite, 'resolver_capa', lambda capa: {'id': capa, 'node': {}})
    monkeypatch.setattr(lite, 'periodicidad_detallada', lambda nodo: {2020: set(), 2024: set(), 2039: set(), 2040: set()})
    assert lite.años_de('x') == [2020, 2024]
    monkeypatch.setattr(lite, 'periodicidad_detallada', lambda nodo: {2039: set(), 2040: set()})
    assert lite.años_de('x') == [2039, 2040]
