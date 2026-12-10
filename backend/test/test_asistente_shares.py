import asyncio
import json
from unittest.mock import MagicMock

import httpx
import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app.repositories.share_repository import ShareRepository, origen_mas_duradero
from app.routers import asistente as router
from app.services import asistente
from servers import compartidos


@pytest.mark.parametrize('actual,nuevo,esperado', [
    ('evaluacion', 'asistente', 'asistente'),
    ('asistente', 'visor', 'visor'),
    ('visor', 'evaluacion', 'visor'),
    ('mcp', 'asistente', 'mcp'),
    (None, 'evaluacion', 'visor'),
])
def test_al_reutilizar_gana_el_origen_que_mas_dura(actual, nuevo, esperado) -> None:
    assert origen_mas_duradero(actual, nuevo) == esperado


def test_reutilizar_una_share_de_la_evaluacion_la_promueve() -> None:
    existente = MagicMock(origen='evaluacion', access_count=0)
    sesion = MagicMock()
    sesion.query.return_value.filter.return_value.first.return_value = existente
    ShareRepository.upsert(sesion, 'abc', {}, 'single', 1, None, origen='asistente')
    assert existente.origen == 'asistente' and existente.access_count == 1


def test_una_share_nueva_guarda_su_origen() -> None:
    sesion = MagicMock()
    sesion.query.return_value.filter.return_value.first.return_value = None
    share = ShareRepository.upsert(sesion, 'abc', {}, 'single', 1, None, origen='evaluacion')
    assert share.origen == 'evaluacion'


def test_borrar_sin_ids_no_toca_la_base() -> None:
    sesion = MagicMock()
    assert ShareRepository.borrar_de_origen(sesion, [], 'evaluacion') == 0
    sesion.query.assert_not_called()


@pytest.mark.parametrize('cabecera,esperado', [
    ({'x-origen-mapa': 'asistente'}, 'asistente'),
    ({'x-origen-mapa': 'Evaluacion '}, 'evaluacion'),
    ({'x-origen-mapa': 'visor'}, 'mcp'),
    ({}, 'mcp'),
])
def test_el_mcp_solo_acepta_origenes_declarables(monkeypatch, cabecera, esperado) -> None:
    monkeypatch.setattr(compartidos, 'get_http_headers', lambda: cabecera)
    assert compartidos.origen_de_la_peticion() == esperado


def test_el_asistente_manda_su_origen_al_mcp(monkeypatch) -> None:
    vistos: list[dict] = []

    async def chat(cliente, mensajes, tools, opciones=None):
        vistos.append(dict(cliente.headers))
        raise httpx.ConnectError('sin ollama')

    async def tools(cliente):
        return []

    monkeypatch.setattr(asistente, '_chat', chat)
    monkeypatch.setattr(asistente, '_tools_ollama', tools)
    monkeypatch.setattr(asistente, '_candidatas', lambda cliente, texto: asyncio.sleep(0, []))

    async def juntar(**kwargs):
        return [json.loads(e) async for e in asistente.responder('¿qué temas hay?', **kwargs)]

    asyncio.run(juntar())
    asyncio.run(juntar(origen='evaluacion'))
    assert [v['x-origen-mapa'] for v in vistos] == ['asistente', 'evaluacion']


def test_el_router_limita_las_preguntas_por_ip(monkeypatch) -> None:
    monkeypatch.setattr(router, '_limite', router.RateLimiter(2, 600))
    monkeypatch.setattr(router.asistente, 'disponible', lambda: True)
    peticion = Request({'type': 'http', 'headers': [(b'x-real-ip', b'10.0.0.9')], 'client': ('10.0.0.9', 1)})
    cuerpo = router.Pregunta(pregunta='¿qué temas hay?')
    for _ in range(2):
        asyncio.run(router.preguntar(cuerpo, peticion))
    with pytest.raises(HTTPException) as error:
        asyncio.run(router.preguntar(cuerpo, peticion))
    assert error.value.status_code == 429
