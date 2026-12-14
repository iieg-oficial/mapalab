from __future__ import annotations

import hashlib
import math
import threading
import time
from typing import Iterable, Optional

import httpx

from app.config import settings
from app.utils.logger import Logger

UMBRAL = 0.33
LOTE = 64
TIMEOUT_CONSULTA_S = 5.0
TIMEOUT_INDICE_S = 60.0
PAUSA_TRAS_FALLA_S = 60.0
KEEP_ALIVE = '30m'
INSTRUCCION = 'Instruct: Dada una pregunta sobre un mapa, encuentra las capas que la responden\nQuery: '

_vectores: dict[str, tuple[str, list[float]]] = {}
_centrados: dict[str, object] = {'clave': None, 'media': [], 'vectores': {}}
_candado = threading.Lock()
_pausa_hasta = 0.0


def activo() -> bool:
    return bool(settings.ASISTENTE_OLLAMA_URL and settings.ASISTENTE_EMBEDDINGS_MODELO) and time.monotonic() >= _pausa_hasta


def texto_de(entrada: dict) -> str:
    node = entrada['node']
    partes = [
        node.get('label') or '',
        ' > '.join(entrada['path'][:-1]),
        *((node.get('searchMeta') or {}).get('tags') or []),
        *(node.get('aliases') or []),
    ]
    return '. '.join(p for p in partes if p)


def _huella(texto: str) -> str:
    return hashlib.sha256(texto.encode('utf-8')).hexdigest()[:16]


def _unitario(vector: list[float]) -> list[float]:
    norma = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / norma for x in vector]


def _embed(textos: list[str], timeout: float) -> list[list[float]]:
    url = f"{settings.ASISTENTE_OLLAMA_URL.rstrip('/')}/api/embed"
    cuerpo = {'model': settings.ASISTENTE_EMBEDDINGS_MODELO, 'input': textos, 'keep_alive': KEEP_ALIVE}
    respuesta = httpx.post(url, json=cuerpo, timeout=timeout)
    respuesta.raise_for_status()
    vectores = respuesta.json()['embeddings']
    if len(vectores) != len(textos):
        raise ValueError('embeddings incompletos')
    return [_unitario(v) for v in vectores]


def _restar(vector: list[float], media: list[float]) -> list[float]:
    return _unitario([a - b for a, b in zip(vector, media)])


def _centrar(index: dict[str, dict]) -> tuple[list[float], dict[str, list[float]]]:
    ids = sorted(i for i in index if i in _vectores)
    clave = tuple(_vectores[i][0] for i in ids)
    if _centrados['clave'] != clave and ids:
        dimension = len(_vectores[ids[0]][1])
        media = [sum(_vectores[i][1][k] for i in ids) / len(ids) for k in range(dimension)]
        _centrados.update(clave=clave, media=media, vectores={i: _restar(_vectores[i][1], media) for i in ids})
    return _centrados['media'], _centrados['vectores']


def _actualizar(index: dict[str, dict]) -> None:
    pendientes = []
    for layer_id, entrada in index.items():
        texto = texto_de(entrada)
        huella = _huella(texto)
        guardado = _vectores.get(layer_id)
        if guardado is None or guardado[0] != huella:
            pendientes.append((layer_id, huella, texto))
    for inicio in range(0, len(pendientes), LOTE):
        lote = pendientes[inicio:inicio + LOTE]
        for (layer_id, huella, _), vector in zip(lote, _embed([t for _, _, t in lote], TIMEOUT_INDICE_S)):
            _vectores[layer_id] = (huella, vector)


def similitudes(index: dict[str, dict], consulta: str, permitidos: Optional[Iterable[str]] = None) -> list[tuple[float, str]]:
    global _pausa_hasta
    if not activo() or not consulta.strip():
        return []
    try:
        with _candado:
            _actualizar(index)
            media, centrados = _centrar(index)
        pregunta = _embed([INSTRUCCION + consulta], TIMEOUT_CONSULTA_S)[0]
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        _pausa_hasta = time.monotonic() + PAUSA_TRAS_FALLA_S
        Logger.warning(f"mcp.embeddings_falla {type(exc).__name__}")
        return []
    if not centrados:
        return []
    pregunta = _restar(pregunta, media)
    ids = list(permitidos) if permitidos is not None else list(index)
    puntuadas = [(sum(a * b for a, b in zip(pregunta, centrados[i])), i) for i in ids if i in centrados]
    return sorted(puntuadas, reverse=True)


def cercanas(index: dict[str, dict], consulta: str, limite: int = 10, permitidos: Optional[Iterable[str]] = None) -> list[str]:
    return [i for puntaje, i in similitudes(index, consulta, permitidos)[:limite] if puntaje >= UMBRAL]
