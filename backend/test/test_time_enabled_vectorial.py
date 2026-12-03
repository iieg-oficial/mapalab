import pytest

from app.models.layer import Layer, Workspace
from app.services.layer_tree_service import _layer_to_wms_config


def _config(geometria: str | None, time_enabled: bool) -> dict:
    capa = Layer(
        id='capa', workspace_alias='ws', geoserver_layer='capa',
        geometry_type=geometria, time_enabled=time_enabled,
    )
    ws = Workspace(alias='ws', geoserver_workspace='ws', db_schema='ws', legend_version=1)
    return _layer_to_wms_config(capa, {'ws': ws})


@pytest.mark.parametrize('geometria', ['point', 'line', 'polygon'])
def test_una_capa_vectorial_nunca_va_por_time(geometria: str) -> None:
    assert _config(geometria, True)['timeEnabled'] is False


@pytest.mark.parametrize('geometria', ['raster', None])
def test_raster_o_sin_clasificar_conserva_time(geometria: str | None) -> None:
    assert _config(geometria, True)['timeEnabled'] is True


def test_sin_time_enabled_sigue_apagado() -> None:
    assert _config('raster', False)['timeEnabled'] is False
