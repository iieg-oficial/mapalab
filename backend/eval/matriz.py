import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

METRICAS = ('tool_ok_pct', 'args_ok_pct', 'alcance_ok_pct', 'pregunto_pct', 'vueltas_prom', 'vueltas_max', 'p50_s', 'p95_s', 'tokens_prom')
PEOR_ES_MAYOR = {'pregunto_pct', 'vueltas_prom', 'vueltas_max', 'p50_s', 'p95_s', 'tokens_prom'}


def agrupar(carpeta: Path) -> dict[str, list[dict]]:
    grupos: dict[str, list[dict]] = defaultdict(list)
    for archivo in sorted(carpeta.glob('*.json')):
        reporte = json.loads(archivo.read_text(encoding='utf-8'))
        if reporte.get('etiqueta'):
            grupos[reporte['etiqueta']].append(reporte)
    return grupos


def celda(valores: list[float], metrica: str) -> str:
    valores = [v for v in valores if v is not None]
    if not valores:
        return '—'
    peor = max(valores) if metrica in PEOR_ES_MAYOR else min(valores)
    return f'{round(statistics.mean(valores), 2)} ({peor})'


def tabla(grupos: dict[str, list[dict]]) -> str:
    filas = ['| configuración | corridas | ' + ' | '.join(METRICAS) + ' |', '|---|---|' + '---|' * len(METRICAS)]
    for etiqueta, reportes in grupos.items():
        resumenes = [r['resumen'] for r in reportes]
        filas.append(f'| {etiqueta} | {len(reportes)} | ' + ' | '.join(celda([s.get(m) for s in resumenes], m) for m in METRICAS) + ' |')
    return '\n'.join(filas) + '\n\nCada celda: promedio de las corridas (peor corrida).\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('carpeta', type=Path)
    args = parser.parse_args()
    texto = tabla(agrupar(args.carpeta))
    (args.carpeta / 'matriz.md').write_text(texto, encoding='utf-8')
    print(texto)
