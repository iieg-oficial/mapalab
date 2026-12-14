import asyncio
import os
import time

import pytest

from app.services import asistente_cola as cola


def turno(directorio, **ajustes):
    return cola.Turno(str(directorio), **{'max_espera_s': 2.0, 'aviso_cada_s': 0.05, 'sondeo_s': 0.01, **ajustes})


async def tomar(t):
    posiciones = [p async for p in t.esperar()]
    return posiciones


def test_sin_fila_entra_sin_avisar(tmp_path):
    t = turno(tmp_path)
    assert asyncio.run(tomar(t)) == []
    t.soltar()


def test_respeta_el_orden_de_llegada(tmp_path):
    async def escenario():
        orden = []
        primero = turno(tmp_path)
        await tomar(primero)

        async def cliente(nombre):
            t = turno(tmp_path)
            posiciones = await tomar(t)
            orden.append((nombre, posiciones[0]))
            await asyncio.sleep(0.02)
            t.soltar()

        segundo = asyncio.create_task(cliente('b'))
        await asyncio.sleep(0.05)
        tercero = asyncio.create_task(cliente('c'))
        await asyncio.sleep(0.05)
        primero.soltar()
        await asyncio.gather(segundo, tercero)
        return orden

    assert asyncio.run(escenario()) == [('b', 1), ('c', 2)]


def test_sin_turno_a_tiempo_avisa_ocupado_y_limpia(tmp_path):
    async def escenario():
        dueno = turno(tmp_path)
        await tomar(dueno)
        with pytest.raises(cola.Ocupado):
            await tomar(turno(tmp_path, max_espera_s=0.1))
        dueno.soltar()

    asyncio.run(escenario())
    assert not [n for n in os.listdir(tmp_path) if n.startswith(cola.PREFIJO)]


def test_una_espera_abandonada_no_bloquea_la_fila(tmp_path):
    os.makedirs(tmp_path, exist_ok=True)
    (tmp_path / 'turno.lock').write_text('5')
    vieja = tmp_path / f'{cola.PREFIJO}{3:012d}'
    vieja.touch()
    hace_rato = time.time() - 60
    os.utime(vieja, (hace_rato, hace_rato))
    t = turno(tmp_path)
    assert asyncio.run(tomar(t)) == []
    t.soltar()
    assert not vieja.exists()


def test_soltar_dos_veces_no_falla(tmp_path):
    t = turno(tmp_path)
    asyncio.run(tomar(t))
    t.soltar()
    t.soltar()
