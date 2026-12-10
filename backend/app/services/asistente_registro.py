from __future__ import annotations

import threading
from collections import deque
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from app.config import settings
from app.utils.logger import Logger

MAX_PENDIENTES = 1000
MAX_TEXTO_TRAZA = 600
TIMEOUT_HTTP_S = 8.0


class _Cola:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: deque[dict] = deque(maxlen=MAX_PENDIENTES)

    def agregar(self, item: dict) -> None:
        with self._lock:
            self._items.append(item)

    def drenar(self) -> list[dict]:
        with self._lock:
            items = list(self._items)
            self._items.clear()
        return items

    def devolver(self, items: list[dict]) -> None:
        with self._lock:
            self._items.extendleft(reversed(items))


_consultas = _Cola()
_valoraciones = _Cola()


def activo() -> bool:
    return bool(settings.ASISTENTE_REGISTRO and settings.MARIACHI_BACKEND_URL and settings.MAPALAB_INTERNAL_TOKEN)


def _recortar(valor: Any) -> Any:
    if isinstance(valor, str):
        return valor[:MAX_TEXTO_TRAZA]
    if isinstance(valor, list):
        return [_recortar(v) for v in valor]
    if isinstance(valor, dict):
        return {k: _recortar(v) for k, v in valor.items()}
    return valor


def consulta_de(
    id_consulta: str,
    pregunta: str,
    historial: list[dict],
    medidas: list[dict],
    resultado: str,
    latencia_ms: int,
    ip_hash: Optional[str],
    modelo: dict,
    instrucciones: str,
) -> dict:
    vueltas = [m for m in medidas if m['tipo'] == 'vuelta']
    tools = [m for m in medidas if m['tipo'] == 'tool']
    guardias = [m for m in medidas if m['tipo'] == 'guardia']
    return {
        'idConsulta': id_consulta,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'pregunta': pregunta,
        'historialMensajes': len(historial),
        'tools': [{k: t[k] for k in ('tool', 'argumentos', 'error', 'caracteres', 'recortado')} for t in tools],
        'vueltas': len(vueltas),
        'fallasGuardia': [g['falla'] for g in guardias if g['falla']],
        'reintentado': any(g['reintentado'] for g in guardias),
        'huboMapa': any(t['tool'] in ('crear_mapa', 'comparar') and not t['error'] for t in tools),
        'resultado': resultado,
        'latenciaMs': latencia_ms,
        'promptTokens': sum(v.get('prompt_eval_count') or 0 for v in vueltas),
        'evalTokens': sum(v.get('eval_count') or 0 for v in vueltas),
        'doneLength': any(v.get('done_reason') == 'length' for v in vueltas),
        'modelo': modelo.get('nombre'),
        'digest': modelo.get('digest'),
        'instrucciones': instrucciones,
        'ipHash': ip_hash,
        'trazas': [_recortar({k: v for k, v in m.items() if k != 'tipo'}) for m in medidas if m['tipo'] == 'traza'],
        'metricasVueltas': [{k: v for k, v in m.items() if k != 'tipo'} for m in vueltas],
    }


_modelo: Optional[dict] = None


async def modelo_info(cliente: httpx.AsyncClient) -> dict:
    global _modelo
    if _modelo is None:
        try:
            respuesta = await cliente.get(f'{settings.ASISTENTE_OLLAMA_URL.rstrip("/")}/api/tags', timeout=TIMEOUT_HTTP_S)
            modelos = respuesta.json().get('models', [])
        except (httpx.HTTPError, ValueError):
            return {'nombre': settings.ASISTENTE_MODELO}
        encontrado = next((m for m in modelos if m.get('name') == settings.ASISTENTE_MODELO), {})
        _modelo = {'nombre': settings.ASISTENTE_MODELO, 'digest': (encontrado.get('digest') or '')[:12] or None}
    return _modelo


def registrar(consulta: dict) -> None:
    if activo():
        _consultas.agregar(consulta)


def valorar(id_consulta: str, valor: int) -> None:
    if activo():
        _valoraciones.agregar({'idConsulta': id_consulta, 'valor': valor, 'timestamp': datetime.now(timezone.utc).isoformat()})


def _enviar(ruta: str, items: list[dict]) -> bool:
    url = f"{settings.MARIACHI_BACKEND_URL.rstrip('/')}/api/mariachi/internal/mapalab/asistente/{ruta}"
    try:
        with httpx.Client(timeout=TIMEOUT_HTTP_S, verify=settings.MARIACHI_VERIFY_SSL) as cliente:
            respuesta = cliente.post(url, json={'items': items}, headers={'X-Internal-Token': settings.MAPALAB_INTERNAL_TOKEN})
    except httpx.RequestError as exc:
        Logger.warning(f'asistente.registro.flush.error ruta={ruta} {exc}')
        return False
    if respuesta.status_code != 200:
        Logger.warning(f'asistente.registro.flush.status ruta={ruta} status={respuesta.status_code}')
        return False
    return True


def flush_to_mariachi() -> int:
    if not activo():
        return 0
    enviados = 0
    for ruta, cola in (('consultas', _consultas), ('valoraciones', _valoraciones)):
        items = cola.drenar()
        if not items:
            continue
        if _enviar(ruta, items):
            enviados += len(items)
        else:
            cola.devolver(items)
    return enviados
