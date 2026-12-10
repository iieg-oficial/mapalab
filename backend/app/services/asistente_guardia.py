import re
from typing import Optional

from app.services.asistente_alcance import FUERA

_NUMERO = re.compile(r'\d+(?:[.,]\d+)*')
_VINETA = re.compile(r'^\s*\d+[.)]\s', re.MULTILINE)
_URL = re.compile(r'\s*https?://\S+', re.IGNORECASE)
_COLGANTE = re.compile(r'[^.!?\n]*\b(?:verlo|verla|enlace|link|aqu[ií])\b[^.!?\n]*[:.]?\s*$', re.IGNORECASE)
LLAMADA_EN_TEXTO = re.compile(r'<tool_call>|<function=')
_PREGUNTA = re.compile(r'\?\s*$')
_NO_ENCONTRE = re.compile(r'\bno (?:encontr[eé]|hay|existe|tengo)\b', re.IGNORECASE)
_CONTEXTO = re.compile(r'^\s*\[contexto:[^\]\n]*\]\s*$', re.MULTILINE | re.IGNORECASE)
_LISTADO = re.compile(r'\b(?:qu[eé]|cu[aá]les)\s+(?:capas|temas|datos|informaci[oó]n)\b|\bqu[eé] hay\b', re.IGNORECASE)
_RELLENO = re.compile(r'\[[^\]\n]{1,80}\](?!\((?!#\)))')
_PROMESA_MAPA = re.compile(
    r'(?:aqu[ií] (?:tienes|est[aá])|he creado|\bcreé\b|\barmé\b|ya (?:est[aá]|puse|qued[oó])|te muestro|abr[ií])[^.!?\n]{0,40}\b(?:mapa|comparador)\b'
    r'|\b(?:mapa|comparador)\b[^.!?\n]{0,30}\b(?:listo|creado|abierto|actualizado)\b'
    r'|\b(?:el|este|tu) (?:mapa|comparador)\b[^.!?\n]{0,10}\b(?:muestra|señala|ubica|indica|resalta|marca|presenta)\b'
    r'|\ben el (?:mapa|comparador)\b[^.!?\n]{0,15}\b(?:puedes ver|ver[aá]s|se ven|aparecen)\b'
    r'|\bhaz clic\b|\b[áa]brelo\b'
    r'|^\s*(?:el )?(?:mapa|comparador) (?:de|del|con)\b',
    re.IGNORECASE,
)

_PROMESA_ACCION = re.compile(
    r'\b(?:voy a|procedo a|d[eé]jame)\s+(?:consultar|buscar|crear|mostrar|revisar|obtener|armar|calcular|contar)\b',
    re.IGNORECASE,
)

RECORDATORIOS = {
    'relleno': 'Escribiste un marcador entre corchetes en lugar del dato. Llama la tool que falta y escribe lo que devuelva.',
    'cifra': 'Ese número no salió de ninguna tool. Para contar usa cifras con un id de buscar_capas y responde solo con lo que devuelva.',
    'mapa': 'Dijiste que hay un mapa, pero no llamaste a crear_mapa ni a comparar. Llámala o no menciones el mapa.',
    'promesa': 'Dijiste que lo ibas a hacer, pero no llamaste ninguna tool. Llámala ahora.',
    'pregunta': 'No preguntes. Usa la primera capa de buscar_capas, todo Jalisco si no dieron municipio y el año más reciente; llama crear_mapa y di qué supusiste.',
}
RESPALDOS: dict[str, Optional[str]] = {
    'relleno': 'No pude completar la respuesta con los datos del visor. Prueba con una pregunta más concreta.',
    'cifra': 'No pude confirmar esa cifra con los datos del visor. Prueba nombrando la capa, por ejemplo «escuelas primarias».',
    'mapa': 'No pude armar el mapa. Prueba de nuevo nombrando la capa y el municipio.',
    'promesa': 'No pude completar la consulta. Prueba de nuevo nombrando la capa y el municipio.',
    'pregunta': None,
    'codigo': FUERA,
    'llamada': FUERA,
    'sin_base': FUERA,
}


def _normalizar(numero: str) -> str:
    return numero.replace(',', '').replace('.', '')


def numeros(texto: str) -> set[str]:
    return {_normalizar(n) for n in _NUMERO.findall(_VINETA.sub('', texto or ''))}


def problema(texto: str, evidencia: str, hubo_mapa: bool, hubo_capas: bool = False, sin_base: bool = False) -> Optional[str]:
    if '```' in (texto or ''):
        return 'codigo'
    if LLAMADA_EN_TEXTO.search(texto or ''):
        return 'llamada'
    if sin_base:
        return 'sin_base'
    if _RELLENO.search(texto or ''):
        return 'relleno'
    if not hubo_mapa and _PROMESA_MAPA.search(texto or ''):
        return 'mapa'
    if _PROMESA_ACCION.search(texto or ''):
        return 'promesa'
    if numeros(texto) - numeros(evidencia):
        return 'cifra'
    if hubo_capas and not hubo_mapa and _PREGUNTA.search(texto or '') and not _NO_ENCONTRE.search(texto or ''):
        return 'pregunta'
    return None


def es_listado(pregunta: str) -> bool:
    return bool(_LISTADO.search(pregunta or ''))


def limpiar(texto: str) -> str:
    texto = _CONTEXTO.sub('', texto or '').strip()
    sin_url = _URL.sub('', texto).strip()
    if sin_url != texto:
        sin_url = _COLGANTE.sub('', sin_url).strip()
    return sin_url
