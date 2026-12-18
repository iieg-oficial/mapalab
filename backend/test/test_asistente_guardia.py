from app.services.asistente_guardia import RECORDATORIOS, RESPALDOS, limpiar, numeros, problema


def test_una_cifra_que_no_salio_de_ninguna_tool_es_problema() -> None:
    evidencia = '¿Cuántas secundarias hay en Tonalá?\n[{"clave":"14101","nombre":"Tonalá"}]'
    assert problema('Hay 28 escuelas secundarias en Tonalá.', evidencia, hubo_mapa=False) == 'cifra'


def test_una_cifra_respaldada_por_cifras_pasa() -> None:
    evidencia = '¿Cuántas primarias hay en Zapopan?\n{"conteo":525}'
    assert problema('En Zapopan hay 525 escuelas primarias.', evidencia, hubo_mapa=False) is None


def test_los_miles_con_coma_coinciden_con_el_numero_crudo() -> None:
    assert problema('Son 1,762 unidades.', '{"conteo":1762}', hubo_mapa=False) is None


def test_la_clave_y_los_anios_de_la_pregunta_cuentan_como_evidencia() -> None:
    evidencia = 'Compara 2010 contra 2020\n[{"clave":"14097","nombre":"Tlajomulco de Zúñiga"}]'
    assert problema('La clave es 14097; comparé 2010 y 2020.', evidencia, hubo_mapa=True) is None


def test_las_vinetas_numeradas_no_son_cifras() -> None:
    assert numeros('Puedo:\n1. Buscar capas\n2. Crear mapas') == set()


def test_prometer_un_mapa_sin_crearlo_es_problema() -> None:
    texto = 'Hay 28 secundarias. Aquí tienes el mapa para verlas.'
    assert problema(texto, '{"conteo":28}', hubo_mapa=False) == 'mapa'
    assert problema(texto, '{"conteo":28}', hubo_mapa=True) is None


def test_hablar_del_mapa_sin_prometerlo_pasa() -> None:
    assert problema('¿Quieres que arme un mapa con esas capas?', '', hubo_mapa=False) is None


def test_limpiar_quita_la_url_y_la_frase_que_queda_colgando() -> None:
    texto = 'He creado el mapa de Zapopan. Puedes verlo aquí: https://canario.iieg/mapalab/mapa?s=qnjw255lat'
    assert limpiar(texto) == 'He creado el mapa de Zapopan.'


def test_limpiar_no_toca_un_texto_sin_url() -> None:
    assert limpiar('Aquí tienes las capas de agua.') == 'Aquí tienes las capas de agua.'


def test_hay_respaldo_para_cada_problema() -> None:
    assert set(RESPALDOS) == set(RECORDATORIOS) == {'relleno', 'cifra', 'mapa'}


def test_mandar_a_hacer_clic_sin_mapa_es_problema() -> None:
    assert problema('Para verlas en el mapa, haz clic para abrirlo.', '', hubo_mapa=False) == 'mapa'


def test_marcador_entre_corchetes_es_relleno() -> None:
    assert problema('En Guadalajara hay [resultado] primarias.', 'primaria', False) == 'relleno'


def test_enlace_a_almohadilla_es_relleno() -> None:
    assert problema('Guadalajara: [cifras](#)', 'Guadalajara', False) == 'relleno'


def test_tabla_y_enlace_real_no_son_relleno() -> None:
    texto = '| Municipio | Primarias |\n|---|---|\n| Guadalajara | 587 |\nVer [Primaria](https://x.mx)'
    assert problema(texto, '587', False) is None


def test_decir_que_el_mapa_muestra_algo_sin_mapa_es_problema() -> None:
    texto = 'En Tonalá hay 19 centros de salud. El mapa muestra su ubicación en el municipio.'
    assert problema(texto, '19', hubo_mapa=False) == 'mapa'


def test_decir_que_en_el_mapa_se_ven_sin_mapa_es_problema() -> None:
    assert problema('En el mapa puedes ver las escuelas de Zapopan.', '', hubo_mapa=False) == 'mapa'


def test_ofrecer_un_mapa_no_es_problema() -> None:
    assert problema('Si quieres verlos en el mapa, dime y te lo preparo.', '', hubo_mapa=False) is None
    assert problema('¿Quieres que el mapa muestre los hospitales?', '', hubo_mapa=False) is None


def test_el_mapa_muestra_con_mapa_creado_pasa() -> None:
    assert problema('El mapa muestra las escuelas de Zapopan.', '', hubo_mapa=True) is None
