import asyncio
import json

import pytest

from app.services import asistente

STATS = {'prompt_eval_count': 900, 'prompt_eval_duration': 1_000_000, 'eval_count': 40, 'eval_duration': 2_000_000, 'load_duration': 5, 'total_duration': 9, 'done_reason': 'stop'}


def _respuesta_ollama(mensaje: dict) -> dict:
    return {'message': mensaje, **STATS}


@pytest.fixture
def simulado(monkeypatch):
    vueltas = [
        _respuesta_ollama({'role': 'assistant', 'content': '', 'tool_calls': [{'function': {'name': 'cifras', 'arguments': {'id': 'primaria'}}}]}),
        _respuesta_ollama({'role': 'assistant', 'content': 'Hay 525 escuelas en Primaria.'}),
    ]
    enviados: list[dict] = []

    async def chat(cliente, mensajes, tools, opciones=None):
        enviados.append({'opciones': opciones})
        return vueltas.pop(0)

    async def tools(cliente):
        return []

    async def llamar(cliente, nombre, argumentos):
        return json.dumps({'capa': 'Primaria', 'id': 'primaria', 'filtros': {}, 'conteo': 525, 'relleno': 'x' * 4000}), False

    monkeypatch.setattr(asistente, '_chat', chat)
    monkeypatch.setattr(asistente, '_tools_ollama', tools)
    monkeypatch.setattr(asistente, '_llamar_tool', llamar)
    return enviados


def _correr(**kwargs) -> list[dict]:
    async def juntar():
        return [json.loads(e) async for e in asistente.responder('¿cuántas primarias hay?', **kwargs)]
    return asyncio.run(juntar())


def test_las_metricas_de_cada_vuelta_se_guardan(simulado) -> None:
    metricas: list[dict] = []
    _correr(metricas=metricas)
    vueltas = [m for m in metricas if m['tipo'] == 'vuelta']
    assert [v['vuelta'] for v in vueltas] == [0, 1]
    assert vueltas[0]['tool_calls'] == ['cifras']
    assert vueltas[1]['prompt_eval_count'] == 900 and vueltas[1]['done_reason'] == 'stop'


def test_el_resultado_recortado_sigue_siendo_json_valido(simulado) -> None:
    metricas: list[dict] = []
    _correr(metricas=metricas)
    tool = next(m for m in metricas if m['tipo'] == 'tool')
    assert tool['caracteres'] > asistente.MAX_RESULTADO
    assert tool['recortado'] and tool['json_valido']


def test_sin_metricas_la_respuesta_no_cambia(simulado) -> None:
    eventos = _correr()
    assert eventos[-2] == {'tipo': 'texto', 'contenido': 'Hay 525 escuelas en Primaria.'}
    assert eventos[-1] == {'tipo': 'fin'}
    assert simulado[0]['opciones'] is None


def test_las_opciones_llegan_a_ollama(simulado) -> None:
    _correr(opciones={'seed': 7})
    assert simulado[0]['opciones'] == {'seed': 7}


def test_detecta_llamadas_escritas_como_texto() -> None:
    medida = asistente._medida_vuelta(0, STATS, {'content': '<tool_call>{"name": "cifras"}</tool_call>'})
    assert medida['llamada_en_texto']


def test_chat_manda_todas_las_opciones_del_modelo(monkeypatch) -> None:
    enviado: dict = {}

    class Respuesta:
        def raise_for_status(self) -> None:
            pass

        def json(self) -> dict:
            return {'message': {'content': 'ok'}}

    class Cliente:
        async def post(self, url, json, timeout):
            enviado.update(json)
            return Respuesta()

    monkeypatch.setattr(asistente.settings, 'ASISTENTE_OLLAMA_URL', 'http://ollama')
    asyncio.run(asistente._chat(Cliente(), [], [], {'seed': 7}))
    assert enviado['options'] == {**asistente.OPCIONES_MODELO, 'seed': 7}
    assert set(asistente.OPCIONES_MODELO) >= {'num_ctx', 'temperature', 'top_k', 'top_p', 'presence_penalty', 'repeat_penalty'}
    assert enviado['keep_alive'] == asistente.KEEP_ALIVE and enviado['think'] is False
