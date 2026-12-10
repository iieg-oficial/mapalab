from app.services.asistente_guardia import RECORDATORIOS, RESPALDOS, es_listado, limpiar, numeros, problema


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
    assert set(RECORDATORIOS) == {'relleno', 'cifra', 'mapa', 'promesa', 'pregunta'}
    assert set(RESPALDOS) == set(RECORDATORIOS) | {'codigo', 'llamada', 'sin_base'}
    assert RESPALDOS['pregunta'] is None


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


def test_ofrecer_un_mapa_sin_capas_encontradas_no_es_problema() -> None:
    assert problema('Si quieres verlos en el mapa, dime y te lo preparo.', '', hubo_mapa=False) is None
    assert problema('¿Quieres que el mapa muestre los hospitales?', '', hubo_mapa=False) is None


def test_preguntar_con_capas_encontradas_es_problema() -> None:
    assert problema('Encontré dos capas. ¿Cuál prefieres?', '', hubo_mapa=False, hubo_capas=True) == 'pregunta'
    assert problema('¿Quieres que el mapa muestre los hospitales?', '', hubo_mapa=False, hubo_capas=True) == 'pregunta'


def test_preguntar_despues_de_crear_el_mapa_pasa() -> None:
    assert problema('Listo. ¿Quieres compararlo con otro año?', '', hubo_mapa=True, hubo_capas=True) is None


def test_una_respuesta_sin_pregunta_pasa() -> None:
    assert problema('Encontré Rezago educativo y Rezago educativo (%).', '', hubo_mapa=False, hubo_capas=True) is None


def test_reconoce_las_preguntas_de_listado() -> None:
    assert es_listado('¿Qué capas hay de educación?') and es_listado('qué hay de salud')
    assert not es_listado('Muéstrame los hospitales en Tonalá')


def test_el_mapa_muestra_con_mapa_creado_pasa() -> None:
    assert problema('El mapa muestra las escuelas de Zapopan.', '', hubo_mapa=True) is None


def test_limpiar_quita_la_linea_de_contexto_copiada() -> None:
    assert limpiar('Mapa de robos en Tonalá.\n[contexto: capas=robos; municipio=Tonalá]') == 'Mapa de robos en Tonalá.'


def test_empezar_con_mapa_de_sin_mapa_es_problema() -> None:
    assert problema('Mapa de Robo a casa habitación en Tonalá.', '', hubo_mapa=False) == 'mapa'
    assert problema('Mapa con la capa Secretaría de Salud.', '', hubo_mapa=False) == 'mapa'
    assert problema('Mapa de Robo a casa habitación en Tonalá.', '', hubo_mapa=True) is None


def test_decir_que_no_encontro_y_preguntar_pasa() -> None:
    assert problema('No encontré una capa de marginación. ¿Te refieres a otra?', '', hubo_mapa=False, hubo_capas=True) is None


def test_prometer_un_mapa_con_un_año_inventado_pide_el_mapa_y_no_contar() -> None:
    assert problema('Mapa de Homicidio doloso en Tonalá, 2019.', '', hubo_mapa=False) == 'mapa'
