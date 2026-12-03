import pytest

from app.services.layer_metadata_service import _metadato_with_acervo

BASE = 'https://iieg.jalisco.gob.mx/acervo'


@pytest.mark.parametrize('enlace, esperado', [
    ('metadato_x.txt', f'{BASE}/mapalab/metadata/txt/metadato_x.txt'),
    ('/metadato_x.xlsx', f'{BASE}/mapalab/metadata/xlsx/metadato_x.xlsx'),
    ('metadata/txt/metadato_x.txt', f'{BASE}/mapalab/metadata/txt/metadato_x.txt'),
    ('/metadata/xlsx/metadato_x.xlsx', f'{BASE}/mapalab/metadata/xlsx/metadato_x.xlsx'),
    ('mapalab/metadata/txt/metadato_x.txt', f'{BASE}/mapalab/metadata/txt/metadato_x.txt'),
    ('https://otro.sitio/x.txt', 'https://otro.sitio/x.txt'),
])
def test_enlace_sin_prefijo_duplicado(enlace: str, esperado: str) -> None:
    resultado = _metadato_with_acervo([{'nombre': 'Capa', 'enlace': enlace}], BASE)
    assert resultado == [{'nombre': 'Capa', 'enlace': esperado}]
