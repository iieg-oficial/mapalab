import asyncio
import json

import pytest
from pydantic import ValidationError

from app.routers.asistente import MAX_CARACTERES_MENSAJE, Pregunta
from app.services import asistente

HISTORIAL = [
    {'role': 'user', 'content': 'robo a casa habitación en Guadalajara'},
    {'role': 'assistant', 'content': 'Listo, hubo 102 robos.\n[contexto: capas=tasa_robos_casa_habitacion; municipio=14039]'},
]


@pytest.fixture
def simulado(monkeypatch):
    recibidos: list[list[dict]] = []
    vueltas: list[dict] = []

    async def chat(cliente, mensajes, tools, opciones=None):
        recibidos.append([dict(m) for m in mensajes])
        return {'message': vueltas.pop(0)}

    async def tools(cliente):
        return []

    async def llamar(cliente, nombre, argumentos):
        return json.dumps({'url': 'https://visor/mapa?s=abc123'}), False

    monkeypatch.setattr(asistente, '_chat', chat)
    monkeypatch.setattr(asistente, '_tools_ollama', tools)
    monkeypatch.setattr(asistente, '_llamar_tool', llamar)
    return recibidos, vueltas


def _correr(pregunta: str, **kwargs) -> list[dict]:
    async def juntar():
        return [json.loads(e) async for e in asistente.responder(pregunta, **kwargs)]
    return asyncio.run(juntar())


def test_los_mensajes_van_system_historial_y_pregunta(simulado) -> None:
    recibidos, vueltas = simulado
    vueltas.append({'role': 'assistant', 'content': 'Listo.'})
    _correr('¿y en Tonalá?', historial=HISTORIAL)
    roles = [(m['role'], m['content']) for m in recibidos[0]]
    assert roles[0] == ('system', asistente.INSTRUCCIONES)
    assert roles[1:3] == [(m['role'], m['content']) for m in HISTORIAL]
    assert roles[3] == ('user', '¿y en Tonalá?')


def test_una_cifra_del_historial_no_dispara_la_guardia(simulado) -> None:
    _, vueltas = simulado
    vueltas.append({'role': 'assistant', 'content': 'Antes eran 102 robos.'})
    eventos = _correr('¿cuántos eran?', historial=HISTORIAL)
    assert {'tipo': 'texto', 'contenido': 'Antes eran 102 robos.'} in eventos


def test_emite_contexto_con_lo_que_uso_el_mapa(simulado) -> None:
    _, vueltas = simulado
    llamada = {'function': {'name': 'crear_mapa', 'arguments': {'capas': ['tasa_robos_casa_habitacion'], 'municipio': '14101', 'year': '2024'}}}
    vueltas.extend([{'role': 'assistant', 'content': '', 'tool_calls': [llamada]}, {'role': 'assistant', 'content': 'Listo.'}])
    eventos = _correr('¿y en Tonalá?', historial=HISTORIAL)
    assert eventos[-2] == {'tipo': 'contexto', 'capas': ['tasa_robos_casa_habitacion'], 'municipio': '14101', 'year': ['2024']}
    assert eventos[-1] == {'tipo': 'fin'}


def test_sin_tools_de_mapa_no_hay_contexto(simulado) -> None:
    _, vueltas = simulado
    vueltas.append({'role': 'assistant', 'content': 'Hola.'})
    assert all(e['tipo'] != 'contexto' for e in _correr('hola'))


def test_contexto_de_comparar_junta_los_dos_years() -> None:
    assert asistente.contexto_de('comparar', {'capa': 'x', 'year_a': '2020', 'year_b': '2024'}) == {'capas': ['x'], 'year': ['2020', '2024']}
    assert asistente.contexto_de('buscar_capas', {'texto': 'x'}) is None


def test_el_router_acepta_historial_alternado() -> None:
    assert len(Pregunta(pregunta='¿y en Tonalá?', historial=HISTORIAL).historial) == 2
    assert Pregunta(pregunta='hola').historial == []


@pytest.mark.parametrize('historial', [
    [{'role': 'assistant', 'content': 'a'}, {'role': 'user', 'content': 'b'}],
    [{'role': 'user', 'content': 'a'}],
    [{'role': 'user', 'content': 'a'}, {'role': 'user', 'content': 'b'}],
    [{'role': 'system', 'content': 'a'}, {'role': 'assistant', 'content': 'b'}],
    [{'role': 'user', 'content': 'a'}, {'role': 'assistant', 'content': 'x' * (MAX_CARACTERES_MENSAJE + 1)}],
    [{'role': 'user' if n % 2 == 0 else 'assistant', 'content': 'a'} for n in range(8)],
    [{'role': 'user' if n % 2 == 0 else 'assistant', 'content': 'x' * 700} for n in range(6)],
])
def test_el_router_rechaza_historial_invalido(historial) -> None:
    with pytest.raises(ValidationError):
        Pregunta(pregunta='hola', historial=historial)
