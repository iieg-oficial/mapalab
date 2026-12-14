import json
import random

import pytest

from app.services import asistente
from eval.sintetico.generar import choca, conversacion, esperado_de, limpio, reservadas
from eval.sintetico.maestro import Descartar, Maestro
from eval.sintetico.plantillas import Caso, Generador, Objetivo, con_dedo, frase_de

NOMBRES = {'homicidio_doloso': 'Homicidio doloso', 'tasa_homicidio_doloso': 'Homicidio doloso (tasa)', 'imss_2': 'IMSS (Segundo nivel)'}
BLOQUE = 'Ya busqué capas para esta pregunta. Usa estos ids sin llamar buscar_capas, salvo que ninguno sirva:\n'


def conversacion_de(pregunta, bloque=None, tools=()):
    mensajes = [{'role': 'system', 'content': asistente.INSTRUCCIONES}]
    if bloque:
        mensajes.append({'role': 'system', 'content': BLOQUE + '\n'.join(f'- {i}: {n}' for i, n in bloque)})
    mensajes.append({'role': 'user', 'content': pregunta})
    for nombre, contenido in tools:
        mensajes.append({'role': 'tool', 'tool_name': nombre, 'content': contenido})
    return mensajes


def maestro(objetivo):
    m = Maestro(NOMBRES, ['Salud', 'Seguridad', 'Economía'])
    m.objetivo = objetivo
    return m


def llamada(mensaje):
    funcion = mensaje['tool_calls'][0]['function']
    return funcion['name'], funcion['arguments']


@pytest.mark.parametrize('nombre,frase', [
    ('Homicidio doloso (tasa)', 'la tasa de homicidio doloso'),
    ('Secretaría de Salud (Segundo nivel)', 'secretaría de Salud de segundo nivel'),
    ('Con violencia (Robo de autopartes)', 'robo de autopartes con violencia'),
    ('Ocupación informal (%)', 'ocupación informal'),
    ('IMSS', 'IMSS'),
])
def test_frase_natural_del_nombre(nombre, frase):
    assert frase_de(nombre) == frase


def test_dedo_quita_acentos_y_mete_un_error():
    texto = con_dedo('¿Dónde hay homicidios en Tlaquepaque?', random.Random(1))
    assert texto == texto.lower() and '¿' not in texto and '?' not in texto
    assert texto != 'donde hay homicidios en tlaquepaque'


def test_mapa_con_candidata_previa_va_directo_a_crear_mapa():
    m = maestro(Objetivo('crear_mapa', 'homicidio_doloso', 'Zapopan'))
    pregunta = 'Muéstrame homicidio doloso en Zapopan'
    bloque = [('homicidio_doloso', 'Homicidio doloso'), ('tasa_homicidio_doloso', 'Homicidio doloso (tasa)')]
    assert llamada(m.siguiente(conversacion_de(pregunta, bloque))) == ('crear_mapa', {'capas': ['homicidio_doloso'], 'municipio': 'Zapopan'})
    resultado = json.dumps({'url': 'https://x/mapalab/mapa?s=abc123', 'year': '2026'})
    final = m.siguiente(conversacion_de(pregunta, bloque, [('crear_mapa', resultado)]))['content']
    assert final == 'Mapa de Homicidio doloso en Zapopan, 2026. Supuse el año más reciente. También hay Homicidio doloso (tasa).'
    assert m.shares == {'abc123'}


def test_sin_candidata_busca_primero():
    m = maestro(Objetivo('crear_mapa', 'imss_2'))
    assert llamada(m.siguiente(conversacion_de('Ubica IMSS de segundo nivel'))) == ('buscar_capas', {'texto': 'IMSS de segundo nivel'})


def test_descarta_si_la_capa_no_es_la_primera_ni_la_nombrada():
    m = maestro(Objetivo('crear_mapa', 'tasa_homicidio_doloso'))
    bloque = [('homicidio_doloso', 'Homicidio doloso'), ('tasa_homicidio_doloso', 'Homicidio doloso (tasa)')]
    with pytest.raises(Descartar):
        m.siguiente(conversacion_de('homicidios', bloque))
    assert llamada(m.siguiente(conversacion_de('Mapa de la tasa de homicidio doloso', bloque)))[0] == 'crear_mapa'


def test_conteo_responde_en_tabla():
    m = maestro(Objetivo('cifras', 'homicidio_doloso', 'Zapopan'))
    resultado = json.dumps({'capa': 'Homicidio doloso', 'filtros': {'municipio': 'Zapopan', 'year': '2026'}, 'conteo': 71})
    final = m.siguiente(conversacion_de('¿Cuántos homicidios dolosos hubo en Zapopan?', [('homicidio_doloso', 'Homicidio doloso')], [('cifras', resultado)]))
    assert '| Homicidio doloso | Zapopan | 2026 | 71 |' in final['content']


def test_sin_resultado_dice_que_no_encontro():
    m = maestro(Objetivo(None, frase='gasolineras'))
    assert llamada(m.siguiente(conversacion_de('¿Dónde hay gasolineras?')))[0] == 'buscar_capas'
    final = m.siguiente(conversacion_de('¿Dónde hay gasolineras?', tools=[('buscar_capas', '[]')]))['content']
    assert final.startswith('No encontré capas de gasolineras.')
    with pytest.raises(Descartar):
        m.siguiente(conversacion_de('¿Dónde hay gasolineras?', [('imss_2', 'IMSS')]))


def test_seguimiento_usa_la_capa_del_contexto():
    m = maestro(Objetivo('crear_mapa', 'homicidio_doloso', 'Tonalá'))
    mensajes = conversacion_de('¿y en Tonalá?')
    mensajes.insert(1, {'role': 'user', 'content': 'Muéstrame homicidio doloso en Zapopan'})
    mensajes.insert(2, {'role': 'assistant', 'content': 'Mapa de Homicidio doloso en Zapopan.\n[contexto: capas=homicidio_doloso; municipio=Zapopan]'})
    assert llamada(m.siguiente(mensajes)) == ('crear_mapa', {'capas': ['homicidio_doloso'], 'municipio': 'Tonalá'})


def test_reserva_las_preguntas_y_pares_de_la_evaluacion():
    preguntas, pares = reservadas()
    assert 'muestrame los homicidios dolosos en tonala' in preguntas
    assert ('homicidio_doloso', 'tonala') in pares
    assert choca(Caso('mapa', ['Mapa de homicidio doloso en Tonalá'], [Objetivo('crear_mapa', 'homicidio_doloso', 'Tonalá')]), preguntas, pares)
    assert not choca(Caso('mapa', ['Mapa de homicidio doloso en Ameca'], [Objetivo('crear_mapa', 'homicidio_doloso', 'Ameca')]), preguntas, pares)


def test_esperado_y_limpieza():
    assert esperado_de(Objetivo('comparar', 'tasa_x', 'Ameca', '2025')) == {'tool': 'comparar', 'capas': ['tasa_x'], 'municipio': ['Ameca']}
    base = {'tool_ok': True, 'args_ok': True, 'guardia': [], 'error': None}
    assert limpio(base) and limpio({**base, 'args_ok': None})
    assert not limpio({**base, 'guardia': ['cifra']}) and not limpio({**base, 'tool_ok': False})


def test_conversacion_une_las_trazas():
    turno = {'metricas': [
        {'tipo': 'traza', 'vuelta': 0, 'entrada': [{'role': 'user', 'content': 'hola'}], 'respuesta': {'role': 'assistant', 'content': '', 'tool_calls': []}},
        {'tipo': 'tool'},
        {'tipo': 'traza', 'vuelta': 1, 'entrada': [{'role': 'tool', 'tool_name': 'temas', 'content': '{}'}], 'respuesta': {'role': 'assistant', 'content': 'listo'}},
    ]}
    mensajes = conversacion(turno)
    assert [m['role'] for m in mensajes] == ['system', 'user', 'assistant', 'tool', 'assistant']
    assert mensajes[0]['content'] == asistente.INSTRUCCIONES


def test_generador_respeta_capacidades_de_las_capas():
    capas = [
        {'id': 'tasa_a', 'nombre': 'A (tasa)', 'contable': True, 'municipal': False, 'year': '2026'},
        {'id': 'puntos', 'nombre': 'Puntos', 'contable': True, 'municipal': True, 'year': None},
        {'id': 'otros', 'nombre': 'Otros', 'contable': True, 'municipal': True},
    ]
    generador = Generador(capas, ['Ameca'], ['Salud'], 1)
    assert [c['id'] for c in generador.contables] == ['puntos']
    assert [c['id'] for c in generador.temporales] == ['tasa_a']
    for _ in range(50):
        caso = generador.caso()
        for o in caso.objetivos:
            assert o.capa != 'otros'
            assert not (o.capa == 'tasa_a' and o.municipio)
