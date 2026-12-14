import asyncio
import json

import httpx
import pytest

from app.services import asistente, asistente_salud as salud
from app.services.ventana_eventos import VentanaEventos


@pytest.fixture
def ventana(tmp_path, monkeypatch):
    monkeypatch.setattr(salud, '_ventana', VentanaEventos(str(tmp_path / 'salud.json'), lambda: 30))
    monkeypatch.setattr(salud.settings, 'ASISTENTE_OLLAMA_URL', 'http://ollama')
    monkeypatch.setattr(salud.settings, 'ASISTENTE_SALUD_VENTANA_MINUTOS', 30)
    monkeypatch.setattr(salud.settings, 'ASISTENTE_SALUD_P95_MAX_S', 20.0)
    monkeypatch.setattr(salud.settings, 'ASISTENTE_SALUD_RESPALDOS_MAX', 2)
    monkeypatch.setattr(salud.settings, 'ASISTENTE_SALUD_ERRORES_MAX', 2)
    monkeypatch.setattr(salud, '_ollama_responde', lambda: True)


def test_sin_configurar_esta_ok(monkeypatch) -> None:
    monkeypatch.setattr(salud.settings, 'ASISTENTE_OLLAMA_URL', None)
    assert salud.snapshot() == {'status': 'ok', 'configurado': False}


def test_consultas_rapidas_estan_ok(ventana) -> None:
    for ms in (8000, 12000, 15000):
        salud.record('ok', ms)
    estado = salud.snapshot()
    assert estado['status'] == 'ok' and estado['consultas'] == 3 and estado['p95_s'] == 15.0


def test_p95_alto_degrada_con_detalle(ventana) -> None:
    for ms in (8000, 30000, 40000):
        salud.record('ok', ms)
    estado = salud.snapshot()
    assert estado['status'] == 'degraded' and 'p95 de 40.0 s' in estado['detail']


def test_pocas_consultas_no_calculan_p95(ventana) -> None:
    salud.record('ok', 90000)
    assert salud.snapshot()['p95_s'] is None and salud.snapshot()['status'] == 'ok'


def test_respaldos_y_errores_degradan(ventana) -> None:
    salud.record('respaldo', 9000)
    salud.record('respaldo', 9000)
    salud.record('error', 100)
    salud.record('error', 100)
    detalle = salud.snapshot()['detail']
    assert '2 consultas fallidas' in detalle and '2 respuestas de respaldo' in detalle


def test_ollama_caido_degrada_aunque_no_haya_consultas(ventana, monkeypatch) -> None:
    monkeypatch.setattr(salud, '_ollama_responde', lambda: False)
    estado = salud.snapshot()
    assert estado['status'] == 'degraded' and 'Ollama no responde' in estado['detail']


def test_nunca_marca_down(ventana, monkeypatch) -> None:
    monkeypatch.setattr(salud, '_ollama_responde', lambda: False)
    for _ in range(10):
        salud.record('error', 1)
    assert salud.snapshot()['status'] == 'degraded'


def test_responder_emite_id_consulta_lo_manda_al_mcp_y_registra(ventana, monkeypatch) -> None:
    encabezados: list[str] = []

    async def chat(cliente, mensajes, tools, opciones=None):
        encabezados.append(cliente.headers.get(asistente.HEADER_CONSULTA))
        raise httpx.ConnectError('sin ollama')

    async def tools(cliente):
        return []

    monkeypatch.setattr(asistente, '_chat', chat)
    monkeypatch.setattr(asistente, '_tools_ollama', tools)
    monkeypatch.setattr(asistente, '_candidatas', lambda cliente, texto: asyncio.sleep(0, []))

    async def juntar():
        return [json.loads(e) async for e in asistente.responder('hola, ¿qué temas hay?')]

    eventos = asyncio.run(juntar())
    assert eventos[0]['tipo'] == 'consulta' and len(eventos[0]['id']) == 16
    assert encabezados == [eventos[0]['id']]
    assert eventos[-1]['tipo'] == 'error'
    assert salud.snapshot()['error'] == 1


def test_consultas_sin_turno_degradan_sin_entrar_al_p95(ventana) -> None:
    for ms in (5000, 6000, 7000):
        salud.record('ok', ms)
    salud.record('ocupado', 90000)
    salud.record('ocupado', 90000)
    estado = salud.snapshot()
    assert estado['status'] == 'degraded'
    assert estado['ocupado'] == 2
    assert estado['p95_s'] == 7.0
    assert '2 consultas sin turno' in estado['detail']
