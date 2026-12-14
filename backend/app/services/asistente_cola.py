from __future__ import annotations

import asyncio
import contextlib
import fcntl
import os
import tempfile
import time
from typing import AsyncIterator, Optional, TextIO

MAX_ESPERA_S = 90.0
AVISO_CADA_S = 10.0
SONDEO_S = 0.25
PREFIJO = 'espera_'
OCUPADO = 'El asistente está ocupado. Intenta en un momento.'
_DIRECTORIO = os.path.join(tempfile.gettempdir(), 'mapalab_asistente_cola')


class Ocupado(Exception):
    pass


class Turno:
    def __init__(self, directorio: str = _DIRECTORIO, max_espera_s: float = MAX_ESPERA_S,
                 aviso_cada_s: float = AVISO_CADA_S, sondeo_s: float = SONDEO_S) -> None:
        self._directorio = directorio
        self._max_espera_s = max_espera_s
        self._aviso_cada_s = aviso_cada_s
        self._sondeo_s = sondeo_s
        self._ticket = 0
        self._slot: Optional[TextIO] = None

    def _ruta(self, nombre: str) -> str:
        return os.path.join(self._directorio, nombre)

    def _tomar_ticket(self) -> int:
        os.makedirs(self._directorio, exist_ok=True)
        with open(self._ruta('turno.lock'), 'a+') as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            handle.seek(0)
            ticket = int(handle.read().strip() or 0) + 1
            handle.seek(0)
            handle.truncate()
            handle.write(str(ticket))
            handle.flush()
        return ticket

    def _delante(self) -> int:
        limite = time.time() - self._max_espera_s - self._aviso_cada_s
        delante = 0
        for nombre in os.listdir(self._directorio):
            if not nombre.startswith(PREFIJO) or int(nombre[len(PREFIJO):]) >= self._ticket:
                continue
            with contextlib.suppress(FileNotFoundError):
                if os.path.getmtime(self._ruta(nombre)) < limite:
                    os.remove(self._ruta(nombre))
                else:
                    delante += 1
        return delante

    def _intentar(self) -> bool:
        handle = open(self._ruta('slot.lock'), 'a')
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            handle.close()
            return False
        self._slot = handle
        return True

    async def esperar(self) -> AsyncIterator[int]:
        self._ticket = self._tomar_ticket()
        espera = self._ruta(f'{PREFIJO}{self._ticket:012d}')
        open(espera, 'a').close()
        inicio, aviso = time.monotonic(), None
        try:
            while True:
                delante = self._delante()
                if not delante and self._intentar():
                    return
                ahora = time.monotonic()
                if ahora - inicio >= self._max_espera_s:
                    raise Ocupado()
                if aviso is None or ahora - aviso >= self._aviso_cada_s:
                    aviso = ahora
                    yield delante + 1
                await asyncio.sleep(self._sondeo_s)
        finally:
            with contextlib.suppress(FileNotFoundError):
                os.remove(espera)

    def soltar(self) -> None:
        if self._slot is None:
            return
        try:
            fcntl.flock(self._slot, fcntl.LOCK_UN)
        finally:
            self._slot.close()
            self._slot = None
