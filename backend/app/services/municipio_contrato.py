from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.utils.logger import Logger

CAMPO_CONTRATO = 'cvegeo_municipio'
TIPO_CONTRATO = 'clave'

_COLUMNAS_SQL = text(
    """
    SELECT l.id, a.attname
    FROM mapalab.layers l
    JOIN mapalab.workspaces w ON w.alias = l.workspace_alias
    JOIN pg_namespace n ON n.nspname = w.db_schema
    JOIN pg_class c ON c.relnamespace = n.oid AND c.relname = l.geoserver_layer
        AND c.relkind IN ('r', 'm', 'v', 'p', 'f')
    JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum > 0 AND NOT a.attisdropped
    WHERE l.deleted_at IS NULL
      AND (
          a.attname = :contrato
          OR a.attname IN (
              SELECT DISTINCT btrim(m.municipio_field) FROM mapalab.layers m
              WHERE m.deleted_at IS NULL AND nullif(btrim(m.municipio_field), '') IS NOT NULL
          )
      )
    """
)


def columnas_por_capa(session: Session) -> dict[str, set[str]]:
    try:
        filas = session.execute(_COLUMNAS_SQL, {'contrato': CAMPO_CONTRATO}).all()
    except Exception as exc:
        Logger.warning(f'municipio por contrato: no se pudieron leer las columnas ({exc})')
        return {}
    columnas: dict[str, set[str]] = {}
    for layer_id, columna in filas:
        columnas.setdefault(str(layer_id), set()).add(str(columna))
    return columnas


def resolver_meta(meta: Optional[dict[str, Any]], columnas: Optional[set[str]]) -> None:
    if not meta or not meta.get('hasMunicipio') or not columnas:
        return
    configurado = (meta.get('municipioField') or '').strip()
    if configurado and configurado in columnas:
        return
    if CAMPO_CONTRATO in columnas:
        meta['municipioField'] = CAMPO_CONTRATO
        meta['municipioFieldType'] = TIPO_CONTRATO


def aplicar_contrato(nodos: list[dict], columnas: dict[str, set[str]]) -> None:
    for nodo in nodos:
        resolver_meta(nodo.get('searchMeta'), columnas.get(str(nodo.get('id'))))
        aplicar_contrato(nodo.get('children') or [], columnas)
