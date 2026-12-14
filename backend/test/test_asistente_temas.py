from app.services.asistente import _respuesta_temas


def test_lista_de_temas_con_subtemas() -> None:
    texto = '{"temas": [{"tema": "Salud", "capas": 38, "subtemas": ["Salud pública"]}, {"tema": "Eventos", "capas": 2, "subtemas": []}]}'
    respuesta = _respuesta_temas(texto)
    assert '- **Salud** (38 capas): Salud pública' in respuesta
    assert '- **Eventos** (2 capas)\n' in respuesta


def test_un_tema_con_subtemas_y_capas() -> None:
    texto = '{"tema": "Educación", "subtemas": [{"subtema": "Oferta", "capas": 2}], "capas": [{"id": "alf", "nombre": "Alfabetización"}]}'
    assert _respuesta_temas(texto) == 'En **Educación** hay:\n\n- **Oferta** (2 capas)\n- Alfabetización'


def test_texto_que_no_es_de_temas() -> None:
    assert _respuesta_temas('Error de la tool') is None
    assert _respuesta_temas('{"conteo": 3}') is None
