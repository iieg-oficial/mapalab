import asyncio
import json

import pytest
from pydantic import ValidationError

from app.routers.asistente import Valoracion
from app.services import asistente, asistente_registro as registro
from servers import telemetry


@pytest.fixture
def activo(monkeypatch):
    monkeypatch.setattr(registro.settings, 'ASISTENTE_REGISTRO', True)
    monkeypatch.setattr(registro.settings, 'MARIACHI_BACKEND_URL', 'http://mariachi')
    monkeypatch.setattr(registro.settings, 'MAPALAB_INTERNAL_TOKEN', 'secreto')
    monkeypatch.setattr(registro, '_consultas', registro._Cola())
    monkeypatch.setattr(registro, '_valoraciones', registro._Cola())
    monkeypatch.setattr(registro, '_modelo', {'nombre': 'modelo', 'digest': 'abc123'})


@pytest.fixture
def simulado(monkeypatch):
    vueltas = [
        {'message': {'role': 'assistant', 'content': '', 'tool_calls': [{'function': {'name': 'crear_mapa', 'arguments': {'capas': ['primaria']}}}]}, 'prompt_eval_count': 900, 'eval_count': 30},
        {'message': {'role': 'assistant', 'content': 'Listo.'}, 'prompt_eval_count': 1000, 'eval_count': 5, 'done_reason': 'stop'},
    ]

    async def chat(cliente, mensajes, tools, opciones=None):
        return vueltas.pop(0)

    async def tools(cliente):
        return []

    async def llamar(cliente, nombre, argumentos):
        return json.dumps({'url': 'https://visor/mapa?s=abc123'}), False

    monkeypatch.setattr(asistente, '_chat', chat)
    monkeypatch.setattr(asistente, '_tools_ollama', tools)
    monkeypatch.setattr(asistente, '_llamar_tool', llamar)


def _correr(**kwargs) -> list[dict]:
    async def juntar():
        return [json.loads(e) async for e in asistente.responder('primarias en Zapopan', **kwargs)]
    return asyncio.run(juntar())


def test_registra_la_consulta_con_trazas(activo, simulado) -> None:
    eventos = _correr(ip_hash='h' * 64)
    [consulta] = registro._consultas.drenar()
    assert consulta['idConsulta'] == eventos[0]['id']
    assert consulta['pregunta'] == 'primarias en Zapopan' and consulta['vueltas'] == 2
    assert consulta['huboMapa'] and consulta['resultado'] == 'ok'
    assert consulta['promptTokens'] == 1900 and consulta['evalTokens'] == 35
    assert consulta['ipHash'] == 'h' * 64 and consulta['digest'] == 'abc123'
    assert consulta['tools'][0]['tool'] == 'crear_mapa'
    assert [t['vuelta'] for t in consulta['trazas']] == [0, 1]
    assert consulta['trazas'][0]['entrada'] == [{'role': 'user', 'content': 'primarias en Zapopan'}]
    assert consulta['trazas'][1]['entrada'][-1]['role'] == 'tool'


def test_apagado_no_registra(monkeypatch, simulado) -> None:
    monkeypatch.setattr(registro.settings, 'ASISTENTE_REGISTRO', False)
    monkeypatch.setattr(registro, '_consultas', registro._Cola())
    _correr()
    assert registro._consultas.drenar() == []


def test_si_mariachi_falla_se_devuelven_a_la_cola(activo, monkeypatch) -> None:
    registro.registrar({'idConsulta': 'a'})
    registro.valorar('0123456789abcdef', 1)
    monkeypatch.setattr(registro, '_enviar', lambda ruta, items: ruta == 'valoraciones')
    assert registro.flush_to_mariachi() == 1
    assert registro._consultas.drenar() == [{'idConsulta': 'a'}]
    assert registro._valoraciones.drenar() == []


def test_las_trazas_se_recortan() -> None:
    assert len(registro._recortar({'a': ['x' * 5000]})['a'][0]) == registro.MAX_TEXTO_TRAZA


def test_la_valoracion_solo_acepta_ids_y_valores_validos() -> None:
    assert Valoracion(id_consulta='0123456789abcdef', valor=-1).valor == -1
    for malo in ({'id_consulta': 'x', 'valor': 1}, {'id_consulta': '0123456789abcdef', 'valor': 5}):
        with pytest.raises(ValidationError):
            Valoracion(**malo)


def test_la_telemetria_del_mcp_toma_el_id_consulta(monkeypatch) -> None:
    registros: list = []
    monkeypatch.setattr(telemetry, 'get_logger', lambda: type('L', (), {'record': lambda self, r: registros.append(r)})())

    async def app(scope, receive, send):
        await send({'type': 'http.response.start', 'status': 200})
        await send({'type': 'http.response.body', 'body': b'{}'})

    async def correr(header: bytes):
        cuerpo = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {'name': 'cifras'}}).encode()
        mensajes = [{'type': 'http.request', 'body': cuerpo, 'more_body': False}]

        async def receive():
            return mensajes.pop(0)

        async def send(_):
            pass

        scope = {'type': 'http', 'method': 'POST', 'path': '/mcp-lite', 'headers': [(b'x-id-consulta', header)]}
        await telemetry.MCPTelemetryMiddleware(app)(scope, receive, send)

    asyncio.run(correr(b'0123456789abcdef'))
    asyncio.run(correr(b'<script>'))
    assert [r.id_consulta for r in registros] == ['0123456789abcdef', None]
    assert registros[0].to_payload()['idConsulta'] == '0123456789abcdef'
