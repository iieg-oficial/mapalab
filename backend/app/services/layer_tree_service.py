from __future__ import annotations

import hashlib
import threading
import time
from datetime import datetime
from typing import Any, Optional

from sqlalchemy.dialects.postgresql import insert

from app.consts.databases import DatabaseType
from app.databases.factory import DatabaseFactory
from app.models.layer import Layer, LayerAlias, LayerTreeCache, Workspace
from app.repositories.layers_repository import LayersRepository
from app.services.municipio_contrato import aplicar_contrato, columnas_por_capa
from app.utils.logger import Logger


def _resolve_acervo_icon(raw: str | None) -> str | None:
    if not raw:
        return None
    if raw.startswith('/acervo/') or raw.startswith('/api/') or '://' in raw:
        return raw
    return f'/acervo/{raw.lstrip("/")}'


_TREE_SCHEMA = '7'
_ETAG_PREFIX = f'W/"{_TREE_SCHEMA}-'
_GEOMETRIAS_VECTORIALES = frozenset({'point', 'line', 'polygon'})

_MEM_LOCK = threading.Lock()
_MEM_TTL_SECONDS = 30
_MEM_CACHE: dict[str, Any] = {
    'etag': None,
    'tree': None,
    'initial_order': None,
    'workspaces': None,
    'updated_at': None,
    'checked_at': 0.0,
}


def _snapshot() -> dict[str, Any]:
    return {
        'etag': _MEM_CACHE['etag'],
        'tree': _MEM_CACHE['tree'],
        'initial_order': _MEM_CACHE['initial_order'],
        'workspaces': _MEM_CACHE['workspaces'],
    }


def _workspace_to_dict(ws: Workspace) -> dict:
    return {
        'alias': ws.alias,
        'geoserverWorkspace': ws.geoserver_workspace,
        'dbSchema': ws.db_schema,
        'label': ws.label,
    }


def _layer_to_wms_config(layer: Layer, workspace_map: dict[str, Workspace]) -> Optional[dict]:
    if not layer.workspace_alias:
        return None
    ws = workspace_map.get(layer.workspace_alias)
    if not ws:
        return None
    return {
        'workspace': layer.workspace_alias,
        'geoserverLayer': layer.geoserver_layer,
        'geoserverWorkspace': ws.geoserver_workspace,
        'styles': layer.styles or '',
        'cqlFilter': layer.cql_filter or '',
        'wmsGroup': layer.wms_group,
        'tiled': bool(layer.tiled),
        'format': layer.image_format or 'image/png',
        'antialias': layer.antialias or 'text',
        'wfsAvailable': layer.wfs_available,
        'wfsLayerName': layer.wfs_layer_name,
        'timeEnabled': bool(layer.time_enabled) and layer.geometry_type not in _GEOMETRIAS_VECTORIALES,
        'timeStylePattern': layer.time_style_pattern,
        'metadataLayer': layer.metadata_layer,
        'legendVersion': ws.legend_version,
    }


def _layer_to_search_meta(layer: Layer) -> Optional[dict]:
    if not (layer.search_tags or layer.searchable_fields or layer.has_municipio or layer.has_direccion):
        return None
    meta: dict[str, Any] = {}
    if layer.search_tags:
        meta['tags'] = layer.search_tags
    if layer.searchable_fields:
        meta['searchableFields'] = layer.searchable_fields
    if layer.has_municipio:
        meta['hasMunicipio'] = True
        if layer.municipio_field:
            meta['municipioField'] = layer.municipio_field
        if layer.municipio_field_type:
            meta['municipioFieldType'] = layer.municipio_field_type
    if layer.has_direccion:
        meta['hasDireccion'] = True
        if layer.direccion_field:
            meta['direccionField'] = layer.direccion_field
    return meta


def _layer_to_dict(layer: Layer, workspace_map: dict[str, Workspace], aliases_map: dict[str, list[str]]) -> dict:
    result: dict[str, Any] = {
        'id': layer.id,
        'label': layer.label,
        'nodeType': layer.node_type,
        'sortOrder': layer.sort_order,
        'children': [],
    }

    if layer.disabled:
        result['disabled'] = True

    if layer.slug:
        result['slug'] = layer.slug

    layer_aliases = aliases_map.get(layer.id)
    if layer_aliases:
        result['aliases'] = layer_aliases

    if layer.node_type == 'category':
        result['isCategory'] = True
    elif layer.node_type == 'label':
        result['isLabel'] = True
    elif layer.node_type == 'group':
        result['forceGroup'] = True

    if layer.node_type == 'tema' and getattr(layer, 'icon_url', None):
        result['iconUrl'] = _resolve_acervo_icon(layer.icon_url)

    if layer.node_type == 'tema' and getattr(layer, 'icon_overrides', None):
        icon_overrides = layer.icon_overrides
        if isinstance(icon_overrides, dict):
            result['iconOverrides'] = {
                k: _resolve_acervo_icon(v) for k, v in icon_overrides.items()
            }

    if layer.hidden_in_menu:
        result['hiddenInMenu'] = True

    wms = _layer_to_wms_config(layer, workspace_map)
    if wms:
        result['wmsConfig'] = wms

    if layer.downloadable is False:
        result['downloadable'] = False

    if layer.default_date is not None:
        result['defaultDate'] = layer.default_date
    if layer.default_zoom is not None:
        result['defaultZoom'] = layer.default_zoom
    if layer.zoom_range is not None:
        result['zoomRange'] = layer.zoom_range
    if layer.raster_periodicity is not None:
        result['rasterPeriodicity'] = layer.raster_periodicity
    if layer.hide_periodicity:
        result['hidePeriodicity'] = True

    search_meta = _layer_to_search_meta(layer)
    if search_meta:
        result['searchMeta'] = search_meta

    if layer.infobox_config is not None:
        result['littleCard'] = layer.infobox_config

    notice = getattr(layer, 'notice', None)
    if notice and isinstance(notice, dict) and notice.get('enabled'):
        result['notice'] = notice

    badge = getattr(layer, 'badge', None)
    if badge and isinstance(badge, dict) and badge.get('enabled'):
        result['badge'] = badge

    highlight_color = getattr(layer, 'highlight_color', None)
    if highlight_color:
        result['highlightColor'] = highlight_color

    highlight_shape = getattr(layer, 'highlight_shape', None)
    if highlight_shape:
        result['highlightShape'] = highlight_shape

    geometry_type = getattr(layer, 'geometry_type', None)
    if geometry_type:
        result['geometryType'] = geometry_type

    return result


_MUNICIPIO_KEYS = ('hasMunicipio', 'municipioField', 'municipioFieldType')


def _inherit_municipio_meta(node: dict, inherited: Optional[dict] = None) -> None:
    own_meta = node.get('searchMeta') or {}
    own_has = own_meta.get('hasMunicipio') is True
    if own_has:
        next_inherited = {k: own_meta[k] for k in _MUNICIPIO_KEYS if k in own_meta}
    elif inherited is not None:
        merged = {**own_meta, **inherited}
        node['searchMeta'] = merged
        next_inherited = inherited
    else:
        next_inherited = None
    for child in node.get('children', []) or []:
        _inherit_municipio_meta(child, next_inherited)


def _inherit_little_card(nodes_by_id: dict[str, dict], layers: list[Layer]) -> None:
    """Propaga `littleCard` desde el ancestro `group` mas cercano hacia quien no tenga propia.

    Una propiedad —hoja hija de un grupo— es un filtro CQL sobre el mismo feature type, asi
    que su tarjetita es la del grupo salvo que tenga una. Resolverlo aqui evita que el visor
    recorra ancestros: `InfoBox` lee el `littleCard` de la capa del clic y nada mas, y ese
    clic se resuelve por nombre de capa de GeoServer, que el grupo y sus propiedades comparten
    —el resultado dependia de en que orden se encendieron.

    **Espejo exacto de `_inherit_little_card` de `dataengine/jobs/run_refresh_layer_tree.py`.**
    Los dos codigos construyen el mismo arbol; el job corre en el cron de las 04:00 y este
    endpoint en `refresh-cache`. Si uno propaga y el otro no, la tarjetita de una propiedad
    cambia segun quien reconstruyo el cache. `inheritedFrom` es la pista de origen y la lee
    el editor de mariachi para decir de quien se hereda.
    """
    parent_of: dict[str, Optional[str]] = {layer.id: layer.parent_id for layer in layers}
    type_of: dict[str, str] = {layer.id: layer.node_type for layer in layers}
    own_card: dict[str, bool] = {layer.id: layer.infobox_config is not None for layer in layers}

    def ancestro_con_tarjeta(layer_id: str) -> Optional[tuple[str, dict]]:
        cur = parent_of.get(layer_id)
        while cur is not None:
            ancestro = nodes_by_id.get(cur)
            if ancestro is None:
                break
            if type_of.get(cur) == 'group' and ancestro.get('littleCard') is not None:
                return cur, ancestro['littleCard']
            cur = parent_of.get(cur)
        return None

    for layer in layers:
        if own_card.get(layer.id):
            continue
        if layer.node_type not in ('leaf', 'group'):
            continue
        encontrado = ancestro_con_tarjeta(layer.id)
        if encontrado is None:
            continue
        ancestro_id, card = encontrado
        nodes_by_id[layer.id]['littleCard'] = card
        nodes_by_id[layer.id]['inheritedFrom'] = ancestro_id


def _build_tree_from_rows(
    layers: list[Layer],
    workspace_map: dict[str, Workspace],
    aliases_map: dict[str, list[str]],
    incluir_privadas: bool = False,
) -> list[dict]:
    nodes_by_id: dict[str, dict] = {}
    roots: list[dict] = []

    if not incluir_privadas:
        layers = [layer for layer in layers if not layer.privada]

    for layer in layers:
        nodes_by_id[layer.id] = _layer_to_dict(layer, workspace_map, aliases_map)

    for layer in layers:
        node = nodes_by_id[layer.id]
        if layer.parent_id is None:
            roots.append(node)
        else:
            parent = nodes_by_id.get(layer.parent_id)
            if parent is not None:
                parent['children'].append(node)

    _inherit_little_card(nodes_by_id, layers)

    for root in roots:
        _inherit_municipio_meta(root)

    return roots


def ids_del_arbol(nodes: list[dict]) -> set[str]:
    ids: set[str] = set()
    for node in nodes:
        ids.add(node['id'])
        ids |= ids_del_arbol(node.get('children') or [])
    return ids


def _legend_signature(workspaces: list[Workspace]) -> str:
    return ','.join(f'{w.alias}:{w.legend_version}' for w in sorted(workspaces, key=lambda w: w.alias))


def _compute_etag(max_updated_at: Optional[datetime], count: int, legend_signature: str = '') -> str:
    ts = max_updated_at.isoformat() if max_updated_at else 'empty'
    raw = f'{ts}|{count}|{legend_signature}'
    digest = hashlib.md5(raw.encode()).hexdigest()[:16]
    return f'{_ETAG_PREFIX}{digest}"'


def _is_current_schema(etag: Optional[str]) -> bool:
    return bool(etag) and etag.startswith(_ETAG_PREFIX)


def refresh_cache() -> dict[str, Any]:
    conn = DatabaseFactory.get_connection(DatabaseType.MAPALAB)
    with conn.get_session() as session:
        workspaces = LayersRepository.get_all_workspaces(session)
        ws_map = {w.alias: w for w in workspaces}
        layers = LayersRepository.get_all_layers(session)
        aliases_map = LayersRepository.get_aliases_by_layer(session)
        max_updated_at = LayersRepository.get_max_updated_at(session)
        count = len(layers)

        tree = _build_tree_from_rows(layers, ws_map, aliases_map)
        aplicar_contrato(tree, columnas_por_capa(session))
        publicas = ids_del_arbol(tree)
        initial_order = [i for i in LayersRepository.get_initial_order(session) if i in publicas]
        ws_list = [_workspace_to_dict(w) for w in workspaces]
        etag = _compute_etag(max_updated_at, count, _legend_signature(workspaces))

        stmt = insert(LayerTreeCache).values(
            id=1,
            etag=etag,
            tree=tree,
            initial_order=initial_order,
            workspaces=ws_list,
            source_max_updated_at=max_updated_at,
            layer_count=count,
            updated_at=datetime.utcnow(),
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=['id'],
            set_={
                'etag': stmt.excluded.etag,
                'tree': stmt.excluded.tree,
                'initial_order': stmt.excluded.initial_order,
                'workspaces': stmt.excluded.workspaces,
                'source_max_updated_at': stmt.excluded.source_max_updated_at,
                'layer_count': stmt.excluded.layer_count,
                'updated_at': stmt.excluded.updated_at,
            },
        )
        session.execute(stmt)
        session.commit()

        with _MEM_LOCK:
            _MEM_CACHE['etag'] = etag
            _MEM_CACHE['tree'] = tree
            _MEM_CACHE['initial_order'] = initial_order
            _MEM_CACHE['workspaces'] = ws_list
            _MEM_CACHE['updated_at'] = datetime.utcnow()
            _MEM_CACHE['checked_at'] = time.monotonic()

        Logger.info(f'layer_tree_cache refreshed: {count} capas, etag={etag}')

        return {
            'etag': etag,
            'tree': tree,
            'initial_order': initial_order,
            'workspaces': ws_list,
            'layer_count': count,
        }


def get_cached_state() -> dict[str, Any]:
    now = time.monotonic()
    with _MEM_LOCK:
        if (
            _MEM_CACHE['tree'] is not None
            and _is_current_schema(_MEM_CACHE['etag'])
            and (now - _MEM_CACHE['checked_at']) < _MEM_TTL_SECONDS
        ):
            return _snapshot()

    try:
        conn = DatabaseFactory.get_connection(DatabaseType.MAPALAB)
        with conn.get_session() as session:
            db_etag = session.query(LayerTreeCache.etag).filter(LayerTreeCache.id == 1).scalar()

            with _MEM_LOCK:
                if db_etag and _MEM_CACHE['etag'] == db_etag and _MEM_CACHE['tree'] is not None:
                    _MEM_CACHE['checked_at'] = now
                    return _snapshot()

            row = None if not _is_current_schema(db_etag) else (
                session.query(LayerTreeCache).filter(LayerTreeCache.id == 1).first()
            )
            if row is None:
                result = refresh_cache()
                return {
                    'etag': result['etag'],
                    'tree': result['tree'],
                    'initial_order': result['initial_order'],
                    'workspaces': result['workspaces'],
                }

            with _MEM_LOCK:
                _MEM_CACHE['etag'] = row.etag
                _MEM_CACHE['tree'] = row.tree
                _MEM_CACHE['initial_order'] = row.initial_order
                _MEM_CACHE['workspaces'] = row.workspaces
                _MEM_CACHE['updated_at'] = row.updated_at
                _MEM_CACHE['checked_at'] = time.monotonic()
                return _snapshot()
    except Exception:
        with _MEM_LOCK:
            if _MEM_CACHE['tree'] is not None:
                Logger.warning('layer_tree_cache: BD no disponible, sirviendo cache en memoria')
                return _snapshot()
        raise


def invalidate_memory_cache() -> None:
    with _MEM_LOCK:
        _MEM_CACHE['etag'] = None
        _MEM_CACHE['tree'] = None
        _MEM_CACHE['initial_order'] = None
        _MEM_CACHE['workspaces'] = None
        _MEM_CACHE['updated_at'] = None
        _MEM_CACHE['checked_at'] = 0.0
