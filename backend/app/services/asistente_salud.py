from __future__ import annotations

import os
from typing import Any

import httpx

from app.config import settings
from app.services.ventana_eventos import VentanaEventos

RESULTADOS = ('ok', 'respaldo', 'error', 'ocupado')
MINIMO_PARA_P95 = 3
TIMEOUT_PING_S = 2.0

_STATE_PATH = os.getenv('ASISTENTE_SALUD_STATE_PATH', '/tmp/mapalab_asistente_salud.json')

_ventana = VentanaEventos(_STATE_PATH, lambda: settings.ASISTENTE_SALUD_VENTANA_MINUTOS)


def record(resultado: str, ms: int) -> None:
    _ventana.record(resultado if resultado in RESULTADOS else 'error', ms=int(ms))


def _p95(valores: list[int]) -> int:
    ordenados = sorted(valores)
    return ordenados[min(len(ordenados) - 1, round(0.95 * (len(ordenados) - 1)))]


def _ollama_responde() -> bool:
    try:
        respuesta = httpx.get(f'{settings.ASISTENTE_OLLAMA_URL.rstrip("/")}/api/version', timeout=TIMEOUT_PING_S)
    except httpx.HTTPError:
        return False
    return respuesta.status_code == 200


def snapshot(ping: bool = True) -> dict[str, Any]:
    if not settings.ASISTENTE_OLLAMA_URL:
        return {'status': 'ok', 'configurado': False}
    eventos = _ventana.eventos()
    por_tipo = {t: sum(1 for e in eventos if e.get('type') == t) for t in RESULTADOS}
    tiempos = [int(e['ms']) for e in eventos if e.get('type') in ('ok', 'respaldo') and isinstance(e.get('ms'), (int, float))]
    p95_s = round(_p95(tiempos) / 1000, 1) if len(tiempos) >= MINIMO_PARA_P95 else None
    problemas = []
    if ping and not _ollama_responde():
        problemas.append('Ollama no responde')
    if por_tipo['error'] >= settings.ASISTENTE_SALUD_ERRORES_MAX:
        problemas.append(f"{por_tipo['error']} consultas fallidas")
    if por_tipo['ocupado'] >= settings.ASISTENTE_SALUD_ERRORES_MAX:
        problemas.append(f"{por_tipo['ocupado']} consultas sin turno")
    if p95_s is not None and p95_s > settings.ASISTENTE_SALUD_P95_MAX_S:
        problemas.append(f'p95 de {p95_s} s')
    if por_tipo['respaldo'] >= settings.ASISTENTE_SALUD_RESPALDOS_MAX:
        problemas.append(f"{por_tipo['respaldo']} respuestas de respaldo de la guardia")
    resultado: dict[str, Any] = {
        'status': 'degraded' if problemas else 'ok',
        'consultas': len(eventos),
        **por_tipo,
        'p95_s': p95_s,
        'window_minutes': settings.ASISTENTE_SALUD_VENTANA_MINUTOS,
    }
    if problemas:
        resultado['detail'] = f"Asistente: {', '.join(problemas)} en {settings.ASISTENTE_SALUD_VENTANA_MINUTOS} min"
    return resultado
