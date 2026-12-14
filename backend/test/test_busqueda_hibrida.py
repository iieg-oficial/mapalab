import httpx
import pytest

from servers import vectores
from servers.busqueda import buscar, fusionar, indice_de_capas

EJES = ('violencia', 'agua', 'salud', 'pobreza')


def capa(id_, label, tags=()):
    return {'id': id_, 'label': label, 'wmsConfig': {'workspace': 'x'}, 'searchMeta': {'tags': list(tags)}}


ARBOL = [
    {'id': 'seguridad', 'label': 'Seguridad', 'children': [
        capa('violencia_familiar', 'Violencia familiar', ['violencia']),
        capa('robos_casa', 'Robo a casa habitación'),
    ]},
    {'id': 'recursos', 'label': 'Recursos', 'children': [capa('acuiferos', 'Disponibilidad de acuíferos', ['agua'])]},
    {'id': 'salud', 'label': 'Salud', 'children': [capa('imss_1', 'IMSS', ['salud'])]},
    {'id': 'social', 'label': 'Social', 'children': [capa('tasa_pobreza', 'Pobreza', ['pobreza'])]},
]


def vector_de(texto):
    texto = texto.lower()
    sinonimos = {'violencia': ('violencia', 'golpes'), 'agua': ('agua', 'acuifer'), 'salud': ('salud', 'hospital'), 'pobreza': ('pobreza',)}
    return [1.0 if any(p in texto for p in sinonimos[eje]) else 0.0 for eje in EJES] + [0.1]


@pytest.fixture
def llamadas(monkeypatch):
    registro = []

    def embed(textos, timeout):
        registro.append(list(textos))
        return [vectores._unitario(vector_de(t)) for t in textos]

    monkeypatch.setattr(vectores.settings, 'ASISTENTE_OLLAMA_URL', 'http://ollama')
    monkeypatch.setattr(vectores.settings, 'ASISTENTE_EMBEDDINGS_MODELO', 'emb')
    monkeypatch.setattr(vectores, '_embed', embed)
    monkeypatch.setattr(vectores, '_vectores', {})
    monkeypatch.setattr(vectores, '_centrados', {'clave': None, 'media': [], 'vectores': {}})
    monkeypatch.setattr(vectores, '_pausa_hasta', 0.0)
    return registro


@pytest.fixture
def indice():
    return indice_de_capas(ARBOL)


def test_fusionar_suma_rangos_y_no_repite():
    assert fusionar(['a', 'b'], ['b', 'c']) == ['b', 'a', 'c']
    assert fusionar(['a'], []) == ['a']


def test_encuentra_por_significado_lo_que_las_palabras_no(llamadas, indice):
    assert 'violencia_familiar' not in buscar(indice, 'golpes en casa')
    assert vectores.cercanas(indice, 'golpes en casa')[0] == 'violencia_familiar'


def test_lo_que_queda_bajo_el_umbral_no_pasa(indice, monkeypatch):
    monkeypatch.setattr(vectores, 'similitudes', lambda *a, **k: [(vectores.UMBRAL + 0.1, 'acuiferos'), (vectores.UMBRAL - 0.01, 'imss_1')])
    assert vectores.cercanas(indice, 'cuéntame un chiste') == ['acuiferos']


def test_respeta_permitidos(llamadas, indice):
    assert vectores.cercanas(indice, 'hospital', permitidos=['acuiferos']) == []


def test_solo_vuelve_a_calcular_las_capas_que_cambian(llamadas, indice):
    vectores.cercanas(indice, 'agua')
    indice['imss_1']['node']['label'] = 'IMSS primer nivel'
    vectores.cercanas(indice, 'agua')
    indexadas = [t for lote in llamadas for t in lote if not t.startswith('Instruct')]
    assert len(indexadas) == len(indice) + 1


def test_apagado_sin_modelo_no_llama_a_ollama(llamadas, indice, monkeypatch):
    monkeypatch.setattr(vectores.settings, 'ASISTENTE_EMBEDDINGS_MODELO', None)
    assert vectores.cercanas(indice, 'agua') == []
    assert llamadas == []


def test_si_ollama_falla_se_pausa_y_queda_la_busqueda_por_palabras(llamadas, indice, monkeypatch):
    intentos = []

    def falla(textos, timeout):
        intentos.append(1)
        raise httpx.ConnectError('caído')

    monkeypatch.setattr(vectores, '_embed', falla)
    assert vectores.cercanas(indice, 'agua') == []
    assert vectores.cercanas(indice, 'agua') == []
    assert len(intentos) == 1
    assert fusionar(buscar(indice, 'acuiferos'), vectores.cercanas(indice, 'acuiferos')) == ['acuiferos']
