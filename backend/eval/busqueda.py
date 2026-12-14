from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from app.config import settings
from servers.herramientas_lectura import buscar_capas_en_arbol

TOP = 5
SIN_CAPA = {'fuera_de_tema', 'sin_resultados'}


def ids_de(texto: str) -> list[str]:
    return [c['id'] for c in buscar_capas_en_arbol(texto)[:TOP]]


def medir(preguntas: list[dict], modelo: str | None) -> dict:
    settings.ASISTENTE_EMBEDDINGS_MODELO = modelo
    filas = []
    for p in preguntas:
        esperadas = set((p.get('esperado') or {}).get('capas') or [])
        if not esperadas and p['categoria'] not in SIN_CAPA:
            continue
        ids = ids_de(p['turnos'][-1])
        acierto = bool(esperadas & set(ids)) if esperadas else not ids
        filas.append({'id': p['id'], 'categoria': p['categoria'], 'acierto': acierto, 'ids': ids})
    con_capa = [f for f in filas if f['categoria'] not in SIN_CAPA]
    sin_capa = [f for f in filas if f['categoria'] in SIN_CAPA]
    return {
        'modelo': modelo,
        'recall_pct': round(100 * sum(f['acierto'] for f in con_capa) / max(len(con_capa), 1)),
        'vacias_pct': round(100 * sum(f['acierto'] for f in sin_capa) / max(len(sin_capa), 1)),
        'filas': filas,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--preguntas', type=Path, default=Path(__file__).with_name('preguntas.yaml'))
    parser.add_argument('--modelo', default=settings.ASISTENTE_EMBEDDINGS_MODELO)
    args = parser.parse_args()
    preguntas = yaml.safe_load(args.preguntas.read_text(encoding='utf-8'))['preguntas']
    antes, despues = medir(preguntas, None), medir(preguntas, args.modelo)
    for a, d in zip(antes['filas'], despues['filas']):
        if a['acierto'] != d['acierto']:
            print(f"{'+' if d['acierto'] else '-'} {a['id']}: {a['ids']} -> {d['ids']}")
    print(json.dumps({k: v for k, v in antes.items() if k != 'filas'}))
    print(json.dumps({k: v for k, v in despues.items() if k != 'filas'}))


if __name__ == '__main__':
    main()
