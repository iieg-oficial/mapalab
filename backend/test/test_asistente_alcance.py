import asyncio
import json

import pytest

from app.services import asistente
from app.services import asistente_alcance as alcance
from app.services.asistente_guardia import problema

HISTORIAL = [{'role': 'user', 'content': 'robos en Guadalajara'}, {'role': 'assistant', 'content': 'Mapa de robos en Guadalajara.'}]


def _motivo(pregunta: str, historial: list | None = None, encontrado: bool = False) -> str | None:
    buscadas: list[str] = []

    async def buscar(texto: str) -> bool:
        buscadas.append(texto)
        return encontrado
    return asyncio.run(alcance.motivo(pregunta, historial or [], buscar))


@pytest.mark.parametrize('pregunta', [
    'Escríbeme una función en Python que ordene una lista',
    'hazme un script de bash',
    '```print(1)``` en Zapopan',
])
def test_las_peticiones_de_codigo_se_bloquean(pregunta) -> None:
    assert _motivo(pregunta, encontrado=True) is None


@pytest.mark.parametrize('pregunta,esperado', [
    ('Muéstrame las escuelas en Zapopan', 'palabra'),
    ('¿Cuántos hospitales hay?', 'palabra'),
    ('¿Cómo funciona el visor?', 'ayuda'),
    ('homisidios en guadalajara', 'municipio'),
    ('robos en tlaquepaque', 'municipio'),
])
def test_las_preguntas_del_visor_pasan(pregunta, esperado) -> None:
    assert _motivo(pregunta) == esperado


def test_un_seguimiento_corto_pasa_solo_con_historial() -> None:
    assert _motivo('¿y en Tonalá?', HISTORIAL) == 'seguimiento'
    assert _motivo('¿y el otro?', HISTORIAL) == 'seguimiento'
    assert _motivo('¿y el otro?') is None


def test_si_nada_coincide_decide_la_busqueda() -> None:
    assert _motivo('hidrantes', encontrado=True) == 'busqueda'
    assert _motivo('¿Quién ganó el mundial de 2022?') is None
    assert _motivo('receta de pozole') is None


def test_menciona_municipio_por_palabra_completa() -> None:
    nombres = {'tonala', 'el salto'}
    assert alcance.menciona_municipio('Robos en El Salto', nombres)
    assert not alcance.menciona_municipio('salto de altura', nombres)


def test_codigo_y_llamadas_en_texto_son_problema() -> None:
    assert problema('```python\nprint(1)\n```', '', hubo_mapa=False) == 'codigo'
    assert problema('<tool_call>{"name": "cifras"}', '', hubo_mapa=False) == 'llamada'
    assert problema('Brasil ganó.', '', hubo_mapa=False, sin_base=True) == 'sin_base'


@pytest.fixture
def simulado(monkeypatch):
    vueltas: list[dict] = []
    chats: list[int] = []

    async def chat(cliente, mensajes, tools, opciones=None):
        chats.append(1)
        return {'message': vueltas.pop(0)}

    async def tools(cliente):
        return []

    async def llamar(cliente, nombre, argumentos):
        return '[]', False

    monkeypatch.setattr(asistente, '_chat', chat)
    monkeypatch.setattr(asistente, '_tools_ollama', tools)
    monkeypatch.setattr(asistente, '_llamar_tool', llamar)
    return vueltas, chats


def _correr(pregunta: str, metricas: list | None = None) -> list[dict]:
    async def juntar():
        return [json.loads(e) async for e in asistente.responder(pregunta, metricas=metricas)]
    return asyncio.run(juntar())


def _textos(eventos: list[dict]) -> list[str]:
    return [e['contenido'] for e in eventos if e['tipo'] == 'texto']


def test_fuera_de_tema_responde_sin_llamar_al_modelo(simulado) -> None:
    _, chats = simulado
    metricas: list = []
    eventos = _correr('receta de pozole', metricas)
    assert _textos(eventos) == [alcance.FUERA] and eventos[-1]['tipo'] == 'fin'
    assert chats == [] and {'tipo': 'filtro', 'motivo': None} in metricas


@pytest.mark.parametrize('respuesta', ['```python\nsorted(x)\n```', 'Son 4.', '<function=cifras>'])
def test_respuestas_sin_base_van_al_texto_fijo_sin_reintento(simulado, respuesta) -> None:
    vueltas, chats = simulado
    vueltas.append({'role': 'assistant', 'content': respuesta})
    assert _textos(_correr('¿cuántos son dos más dos?')) == [alcance.FUERA]
    assert len(chats) == 1


def test_una_pregunta_de_ayuda_puede_contestar_sin_tools(simulado) -> None:
    vueltas, _ = simulado
    vueltas.append({'role': 'assistant', 'content': 'Escribe qué quieres ver y armo el mapa.'})
    assert _textos(_correr('¿Cómo funciona el visor?')) == ['Escribe qué quieres ver y armo el mapa.']
