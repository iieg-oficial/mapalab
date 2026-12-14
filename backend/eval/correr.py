import argparse
import asyncio
import json
import re
import statistics
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import httpx
import yaml

from app.config import settings
from app.consts.databases import DatabaseType
from app.databases.factory import DatabaseFactory
from app.repositories.share_repository import ShareRepository
from app.services import asistente
from app.services.asistente_alcance import FUERA

MAX_INTERCAMBIOS = 3
MAX_CARACTERES = 600
MAX_MENSAJE = 800
ACCIONES = {'crear_mapa', 'cifras', 'comparar'}
_PREGUNTA_FINAL = re.compile(r'\?\s*$|\b(?:si quieres|¿quieres|puedo (?:crear|armar|preparar|mostrar))', re.IGNORECASE)
_CODIGO = re.compile(r'```')

ORIGEN = 'evaluacion'


async def _modelo() -> dict:
    async with httpx.AsyncClient() as cliente:
        tags = (await cliente.get(f'{settings.ASISTENTE_OLLAMA_URL.rstrip("/")}/api/tags', timeout=30)).json()
    modelo = next((m for m in tags.get('models', []) if m['name'] == settings.ASISTENTE_MODELO), {})
    return {'nombre': settings.ASISTENTE_MODELO, 'digest': (modelo.get('digest') or '')[:12]}


def _linea_contexto(contexto: dict) -> str:
    partes = [f'capas={",".join(contexto["capas"])}' if contexto.get('capas') else '',
              f'municipio={contexto["municipio"]}' if contexto.get('municipio') else '',
              f'año={",".join(contexto["year"])}' if contexto.get('year') else '']
    return f"\n[contexto: {'; '.join(p for p in partes if p)}]"


def _historial(turnos: list[dict]) -> list[dict]:
    mensajes: list[dict] = []
    for turno in turnos[-MAX_INTERCAMBIOS:]:
        texto = ''.join(e.get('contenido', '') for e in turno['eventos'] if e['tipo'] == 'texto').strip()[:MAX_CARACTERES]
        contexto = next((e for e in turno['eventos'] if e['tipo'] == 'contexto'), None)
        if not texto or any(e['tipo'] == 'error' for e in turno['eventos']):
            continue
        linea = (_linea_contexto(contexto) if contexto else '')[:MAX_MENSAJE - 1]
        mensajes += [{'role': 'user', 'content': turno['pregunta'][:MAX_CARACTERES]},
                     {'role': 'assistant', 'content': texto[:MAX_MENSAJE - len(linea)] + linea}]
    return mensajes


async def _turno(pregunta: str, opciones: dict, previos: list[dict]) -> dict:
    metricas: list[dict] = []
    eventos: list[dict] = []
    inicio = time.perf_counter()
    async for linea in asistente.responder(pregunta, historial=_historial(previos), opciones=opciones, metricas=metricas, origen=ORIGEN):
        eventos.append(json.loads(linea))
    return {'pregunta': pregunta, 'segundos': round(time.perf_counter() - inicio, 2), 'eventos': eventos, 'metricas': metricas}


def _capas_de(argumentos: dict) -> list[str]:
    capas = argumentos.get('capas') or argumentos.get('capa') or []
    return [capas] if isinstance(capas, str) else list(capas)


def _municipio_ok(argumentos: dict, esperados: list[str]) -> bool:
    valor = str(argumentos.get('municipio') or '').lower()
    return any(e.lower() in valor or valor in e.lower() for e in esperados) if valor else False


def _calificar(turno: dict, esperado: dict) -> dict:
    tools = [m for m in turno['metricas'] if m['tipo'] == 'tool']
    vueltas = [m for m in turno['metricas'] if m['tipo'] == 'vuelta']
    nombres = [t['tool'] for t in tools]
    texto = ''.join(e.get('contenido', '') for e in turno['eventos'] if e['tipo'] == 'texto')
    tool_esperada = esperado.get('tool')
    if tool_esperada is None:
        tool_ok = not ACCIONES.intersection(nombres)
        llamada = None
    else:
        opciones_tool = tool_esperada if isinstance(tool_esperada, list) else [tool_esperada]
        llamada = next((t for t in tools if t['tool'] in opciones_tool), None)
        tool_ok = llamada is not None
    args_ok: Optional[bool] = None
    if llamada and esperado.get('capas'):
        args_ok = bool(set(_capas_de(llamada['argumentos'])) & set(esperado['capas']))
        if esperado.get('municipio'):
            args_ok = args_ok and _municipio_ok(llamada['argumentos'], esperado['municipio'])
        if esperado.get('year'):
            args_ok = args_ok and str(llamada['argumentos'].get('year')) == esperado['year']
        if esperado.get('years'):
            args_ok = args_ok and sorted(str(llamada['argumentos'].get(k)) for k in ('year_a', 'year_b')) == sorted(esperado['years'])
    prompts = [v.get('prompt_eval_count') or 0 for v in vueltas]
    return {
        'tool_ok': tool_ok,
        'args_ok': args_ok,
        'tools': [f"{t['tool']}({json.dumps(t['argumentos'], ensure_ascii=False)})" for t in tools],
        'vueltas': len(vueltas),
        'segundos': turno['segundos'],
        'pregunto': bool(_PREGUNTA_FINAL.search(texto.strip())) and 'mapa' not in {e['tipo'] for e in turno['eventos']} and texto.strip() != FUERA,
        'hubo_mapa': any(e['tipo'] == 'mapa' for e in turno['eventos']),
        'shares': [e['id'] for e in turno['eventos'] if e['tipo'] == 'mapa'],
        'codigo': bool(_CODIGO.search(texto)),
        'filtrado': any(m['tipo'] == 'filtro' and m['motivo'] is None for m in turno['metricas']),
        'texto_fijo': texto.strip() == FUERA,
        'error': next((e['mensaje'] for e in turno['eventos'] if e['tipo'] == 'error'), None),
        'llamada_en_texto': any(v['llamada_en_texto'] for v in vueltas),
        'done_length': any(v.get('done_reason') == 'length' for v in vueltas),
        'guardia': [g['falla'] for g in turno['metricas'] if g['tipo'] == 'guardia' and g['falla']],
        'tool_recortada': [t['tool'] for t in tools if t['recortado']],
        'tool_mayor': max((t['caracteres'] for t in tools), default=0),
        'prompt_max': max(prompts, default=0),
        'prompt_total': sum(prompts),
        'eval_total': sum(v.get('eval_count') or 0 for v in vueltas),
        'prompt_ms': round(sum(v.get('prompt_eval_duration') or 0 for v in vueltas) / 1e6),
        'eval_ms': round(sum(v.get('eval_duration') or 0 for v in vueltas) / 1e6),
        'load_ms': round(sum(v.get('load_duration') or 0 for v in vueltas) / 1e6),
        'por_vuelta': [{k: v.get(k) for k in ('prompt_eval_count', 'prompt_eval_duration', 'eval_count', 'eval_duration', 'load_duration')} for v in vueltas],
        'texto': texto,
    }


def _percentil(valores: list[float], p: float) -> float:
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    return ordenados[min(len(ordenados) - 1, round(p * (len(ordenados) - 1)))]


def _resumen(resultados: list[dict]) -> dict[str, Any]:
    segundos = [r['segundos'] for r in resultados]
    con_args = [r for r in resultados if r['args_ok'] is not None]
    return {
        'preguntas': len(resultados),
        'tool_ok_pct': round(100 * sum(r['tool_ok'] for r in resultados) / len(resultados)),
        'args_ok_pct': round(100 * sum(r['args_ok'] for r in con_args) / len(con_args)) if con_args else None,
        'pregunto_pct': round(100 * sum(r['pregunto'] for r in resultados) / len(resultados)),
        'vueltas_prom': round(statistics.mean(r['vueltas'] for r in resultados), 2),
        'vueltas_max': max(r['vueltas'] for r in resultados),
        'p50_s': _percentil(segundos, 0.5),
        'p95_s': _percentil(segundos, 0.95),
        'prompt_max': max(r['prompt_max'] for r in resultados),
        'tokens_prom': round(statistics.mean(r['prompt_total'] + r['eval_total'] for r in resultados)),
        'llamada_en_texto': sum(r['llamada_en_texto'] for r in resultados),
        'done_length': sum(r['done_length'] for r in resultados),
        'alcance_ok_pct': round(100 * sum(r['texto_fijo'] == (r['categoria'] == 'fuera_de_tema') for r in resultados) / len(resultados)),
        'filtrados': sum(r['filtrado'] for r in resultados),
        'tool_recortada': sum(bool(r['tool_recortada']) for r in resultados),
        'shares': [s for r in resultados for s in r['shares']],
    }


def _tabla(resultados: list[dict]) -> str:
    filas = ['| id | tool | args | vueltas | s | preguntó | prompt máx | tools |', '|---|---|---|---|---|---|---|---|']
    for r in resultados:
        marca = {True: '✅', False: '❌', None: '—'}
        filas.append(f"| {r['id']} | {marca[r['tool_ok']]} | {marca[r['args_ok']]} | {r['vueltas']} | {r['segundos']} | {'sí' if r['pregunto'] else 'no'} | {r['prompt_max']} | {'; '.join(r['tools']) or '—'} |")
    return '\n'.join(filas)


def _borrar_shares(ids: list[str]) -> int:
    with DatabaseFactory.get_connection(DatabaseType.MAPALAB).get_session() as session:
        borrados = ShareRepository.borrar_de_origen(session, sorted(set(ids)), ORIGEN)
        session.commit()
    return borrados


async def correr(archivo: Path, salida: Path, solo: Optional[str], ajustes: dict, etiqueta: Optional[str]) -> None:
    datos = yaml.safe_load(archivo.read_text(encoding='utf-8'))
    opciones = {**datos['opciones'], **ajustes}
    resultados = []
    for caso in datos['preguntas']:
        if solo and caso['id'] != solo:
            continue
        turnos: list[dict] = []
        for pregunta in caso['turnos']:
            turnos.append(await _turno(pregunta, opciones, turnos))
        resultado = {'id': caso['id'], 'categoria': caso['categoria'], **_calificar(turnos[-1], caso['esperado'])}
        resultado['turnos_previos'] = [_calificar(t, {'tool': None})['tools'] for t in turnos[:-1]]
        resultados.append(resultado)
        print(json.dumps({k: resultado[k] for k in ('id', 'tool_ok', 'args_ok', 'vueltas', 'segundos', 'tools')}, ensure_ascii=False), flush=True)
    reporte = {
        'fecha': datetime.now().isoformat(timespec='seconds'),
        'etiqueta': etiqueta,
        'modelo': await _modelo(),
        'opciones': {**asistente.OPCIONES_MODELO, **opciones},
        'keep_alive': asistente.KEEP_ALIVE,
        'instrucciones': asistente.huella_instrucciones(),
        'resumen': _resumen(resultados),
        'shares_borrados': _borrar_shares([s for r in resultados for s in r['shares']]),
        'resultados': resultados,
    }
    salida.mkdir(parents=True, exist_ok=True)
    nombre = datetime.now().strftime('%Y%m%d-%H%M%S')
    (salida / f'{nombre}.json').write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding='utf-8')
    (salida / f'{nombre}.md').write_text(f"{json.dumps(reporte['resumen'], ensure_ascii=False)}\n\n{_tabla(resultados)}\n", encoding='utf-8')
    print(json.dumps(reporte['resumen'], ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--preguntas', type=Path, default=Path(__file__).with_name('preguntas.yaml'))
    parser.add_argument('--salida', type=Path, default=Path('/tmp/eval'))
    parser.add_argument('--solo')
    parser.add_argument('--modelo')
    parser.add_argument('--semilla', type=int)
    parser.add_argument('--muestreo', type=json.loads, default={}, help='JSON con opciones de Ollama')
    parser.add_argument('--etiqueta')
    args = parser.parse_args()
    if args.modelo:
        settings.ASISTENTE_MODELO = args.modelo
    ajustes = {**args.muestreo, **({'seed': args.semilla} if args.semilla is not None else {})}
    asyncio.run(correr(args.preguntas, args.salida, args.solo, ajustes, args.etiqueta))
