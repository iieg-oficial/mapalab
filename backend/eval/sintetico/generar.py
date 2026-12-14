import argparse
import asyncio
import collections
import json
import time
from pathlib import Path
from typing import Optional

import httpx
import yaml

from app.services import asistente
from app.services import asistente_registro as registro
from app.services.asistente_alcance import normalizar
from app.services.asistente_mcp import _tools_ollama
from eval import correr
from eval.sintetico import catalogo
from eval.sintetico.maestro import Descartar, Maestro
from eval.sintetico.plantillas import Caso, Generador, Objetivo

MAPAS_POR_MINUTO = 24
AVISO_CADA = 50
PREGUNTAS_EVAL = Path(__file__).resolve().parent.parent / 'preguntas.yaml'


def reservadas(archivo: Path = PREGUNTAS_EVAL) -> tuple[set[str], set[tuple[str, str]]]:
    datos = yaml.safe_load(archivo.read_text(encoding='utf-8'))
    preguntas, pares = set(), set()
    for caso in datos['preguntas']:
        preguntas.update(normalizar(t) for t in caso['turnos'])
        esperado = caso.get('esperado') or {}
        for capa in esperado.get('capas') or []:
            for municipio in esperado.get('municipio') or ['']:
                pares.add((capa, normalizar(str(municipio))))
    return preguntas, pares


def choca(caso: Caso, preguntas: set[str], pares: set[tuple[str, str]]) -> bool:
    if any(normalizar(t) in preguntas for t in caso.turnos):
        return True
    return any((o.capa, normalizar(o.municipio or '')) in pares for o in caso.objetivos if o.capa)


def esperado_de(o: Objetivo) -> dict:
    esperado: dict = {'tool': o.tool}
    if o.capa:
        esperado['capas'] = [o.capa]
    if o.municipio:
        esperado['municipio'] = [o.municipio]
    if o.year and o.tool != 'comparar':
        esperado['year'] = o.year
    return esperado


def limpio(calificacion: dict) -> bool:
    return calificacion['tool_ok'] and calificacion['args_ok'] is not False and not calificacion['guardia'] and not calificacion['error']


def conversacion(turno: dict) -> list[dict]:
    mensajes = [{'role': 'system', 'content': asistente.INSTRUCCIONES}]
    for traza in (m for m in turno['metricas'] if m['tipo'] == 'traza'):
        mensajes += [*traza['entrada'], traza['respuesta']]
    return mensajes


async def ejecutar(caso: Caso, maestro: Maestro) -> Optional[list[dict]]:
    turnos: list[dict] = []
    for pregunta, objetivo in zip(caso.turnos, caso.objetivos):
        maestro.objetivo = objetivo
        turno = await correr._turno(pregunta, {}, turnos)
        if not limpio(correr._calificar(turno, esperado_de(objetivo))):
            return None
        turnos.append(turno)
    return conversacion(turnos[-1])


async def esperar_cupo(marcas: list[float]) -> None:
    ahora = time.monotonic()
    marcas[:] = [m for m in marcas if ahora - m < 60]
    if len(marcas) >= MAPAS_POR_MINUTO:
        await asyncio.sleep(60 - (ahora - marcas[0]))


async def intentar(caso: Caso, maestro: Maestro) -> tuple[Optional[list[dict]], Optional[str]]:
    try:
        mensajes = await ejecutar(caso, maestro)
    except Descartar as motivo:
        return None, str(motivo)
    return mensajes, None if mensajes else 'calificación'


async def generar(total: int, semilla: int, salida: Path) -> dict:
    registro.activo = lambda: False
    async with httpx.AsyncClient() as cliente:
        capas = await catalogo.con_cifras(cliente, await catalogo.capas(cliente))
        temas = await catalogo.temas(cliente)
        tools = await _tools_ollama(cliente)
    maestro = Maestro({c['id']: c['nombre'] for c in capas}, temas)
    asistente._chat = maestro.chat
    generador = Generador(capas, catalogo.municipios(), temas, semilla)
    preguntas, pares = reservadas()
    vistas: set[str] = set()
    marcas: list[float] = []
    cuenta: collections.Counter = collections.Counter()
    salida.parent.mkdir(parents=True, exist_ok=True)
    with salida.open('w', encoding='utf-8') as archivo:
        intentos = 0
        while cuenta['ok'] < total and intentos < total * 4:
            intentos += 1
            caso = generador.caso()
            clave = normalizar(' | '.join(caso.turnos))
            if clave in vistas or choca(caso, preguntas, pares):
                cuenta['reservada' if clave not in vistas else 'repetida'] += 1
                continue
            vistas.add(clave)
            await esperar_cupo(marcas)
            antes = len(maestro.shares)
            mensajes, motivo = await intentar(caso, maestro)
            marcas += [time.monotonic()] * (len(maestro.shares) - antes)
            if motivo:
                cuenta[f'descartada: {motivo}'] += 1
                continue
            archivo.write(json.dumps({'categoria': caso.categoria, 'turnos': caso.turnos, 'messages': mensajes, 'tools': tools}, ensure_ascii=False) + '\n')
            archivo.flush()
            cuenta['ok'] += 1
            cuenta[f'ok {caso.categoria}'] += 1
            if cuenta['ok'] % AVISO_CADA == 0:
                print(f"{cuenta['ok']}/{total} en {intentos} intentos", flush=True)
    cuenta['shares_borrados'] = correr._borrar_shares(sorted(maestro.shares)) if maestro.shares else 0
    return dict(cuenta)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--total', type=int, default=1500)
    parser.add_argument('--semilla', type=int, default=7)
    parser.add_argument('--salida', type=Path, default=Path('/tmp/eval/sintetico.jsonl'))
    args = parser.parse_args()
    print(json.dumps(asyncio.run(generar(args.total, args.semilla, args.salida)), ensure_ascii=False, indent=1))
