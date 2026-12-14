import re
from typing import Optional

_NUMERO = re.compile(r'\d+(?:[.,]\d+)*')
_VINETA = re.compile(r'^\s*\d+[.)]\s', re.MULTILINE)
_URL = re.compile(r'\s*https?://\S+', re.IGNORECASE)
_COLGANTE = re.compile(r'[^.!?\n]*\b(?:verlo|verla|enlace|link|aqu[ií])\b[^.!?\n]*[:.]?\s*$', re.IGNORECASE)
_RELLENO = re.compile(r'\[[^\]\n]{1,80}\](?!\((?!#\)))')
_PROMESA_MAPA = re.compile(
    r'(?:aqu[ií] (?:tienes|est[aá])|he creado|\bcreé\b|\barmé\b|ya (?:est[aá]|puse|qued[oó])|te muestro|abr[ií])[^.!?\n]{0,40}\b(?:mapa|comparador)\b'
    r'|\b(?:mapa|comparador)\b[^.!?\n]{0,30}\b(?:listo|creado|abierto|actualizado)\b'
    r'|\b(?:el|este|tu) (?:mapa|comparador)\b[^.!?\n]{0,10}\b(?:muestra|señala|ubica|indica|resalta|marca|presenta)\b'
    r'|\ben el (?:mapa|comparador)\b[^.!?\n]{0,15}\b(?:puedes ver|ver[aá]s|se ven|aparecen)\b'
    r'|\bhaz clic\b|\b[áa]brelo\b',
    re.IGNORECASE,
)

RECORDATORIOS = {
    'relleno': 'Escribiste un marcador entre corchetes en lugar del dato. Llama la tool que falta y escribe lo que devuelva.',
    'cifra': 'Ese número no salió de ninguna tool. Para contar usa cifras con un id de buscar_capas y responde solo con lo que devuelva.',
    'mapa': 'Dijiste que hay un mapa, pero no llamaste a crear_mapa ni a comparar. Llámala o no menciones el mapa.',
}
RESPALDOS = {
    'relleno': 'No pude completar la respuesta con los datos del visor. Prueba con una pregunta más concreta.',
    'cifra': 'No pude confirmar esa cifra con los datos del visor. Prueba nombrando la capa, por ejemplo «escuelas primarias».',
    'mapa': 'No pude armar el mapa. Prueba de nuevo nombrando la capa y el municipio.',
}


def _normalizar(numero: str) -> str:
    return numero.replace(',', '').replace('.', '')


def numeros(texto: str) -> set[str]:
    return {_normalizar(n) for n in _NUMERO.findall(_VINETA.sub('', texto or ''))}


def problema(texto: str, evidencia: str, hubo_mapa: bool) -> Optional[str]:
    if _RELLENO.search(texto or ''):
        return 'relleno'
    if numeros(texto) - numeros(evidencia):
        return 'cifra'
    if not hubo_mapa and _PROMESA_MAPA.search(texto or ''):
        return 'mapa'
    return None


def limpiar(texto: str) -> str:
    sin_url = _URL.sub('', texto or '').strip()
    if sin_url != (texto or '').strip():
        sin_url = _COLGANTE.sub('', sin_url).strip()
    return sin_url
