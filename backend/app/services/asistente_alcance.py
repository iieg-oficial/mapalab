import re
import threading
import time
import unicodedata
from typing import Awaitable, Callable, Optional

from app.consts.databases import DatabaseType
from app.databases.factory import DatabaseFactory
from app.repositories.municipios_repository import MunicipiosRepository
from app.utils.logger import Logger

FUERA = (
    'Solo puedo ayudarte a explorar y crear mapas de MapaLab. Por ejemplo:\n\n'
    '- Muéstrame las escuelas primarias en Zapopan\n'
    '- ¿Cuántos homicidios hubo en Tonalá?\n'
    '- ¿Qué temas hay?'
)
ALCANCE = 'Solo atiendes temas de MapaLab: capas, temas, municipios de Jalisco, cifras y mapas. No escribes código.'
MAX_PALABRAS_SEGUIMIENTO = 8
TTL_MUNICIPIOS_S = 3600
MIN_PALABRA_MUNICIPIO = 6

_CODIGO = re.compile(r'```|\b(?:python|javascript|typescript|sql|html|css|codigo|script|regex|programa (?:en|que)|funcion (?:en|que))\b')
_AYUDA = re.compile(r'\b(?:mapalab|visor|asistente|ayuda|como (?:uso|funciona|se usa))\b')
_DOMINIO = re.compile(
    r'\b(?:mapas?|capas?|temas?|municipios?|jalisco|cuant[oa]s?|donde|ubica\w*|muestra\w*|ensena\w*|ver|compar\w*|anos?'
    r'|datos?|estadistic\w*|indicador\w*|poblacion|censo|tasas?|porcentajes?|region\w*|colonias?)\b'
)
_GENERICAS = {'jalisco', 'grande', 'moreno', 'santa', 'nueva', 'union'}
_municipios: tuple[float, set[str]] = (0.0, set())
_candado = threading.Lock()


def normalizar(texto: str) -> str:
    sin_acentos = unicodedata.normalize('NFKD', texto or '').encode('ascii', 'ignore').decode()
    return re.sub(r'\s+', ' ', sin_acentos.lower()).strip()


def _nombres_de_municipios() -> set[str]:
    global _municipios
    with _candado:
        guardado, nombres = _municipios
        if nombres and time.monotonic() - guardado < TTL_MUNICIPIOS_S:
            return nombres
    try:
        conn = DatabaseFactory.get_connection(DatabaseType.MAPALAB)
        with conn.get_session() as session:
            items = MunicipiosRepository.list_all(session)
    except Exception as exc:
        Logger.warning(f'asistente.alcance.municipios error={type(exc).__name__}')
        return set()
    nombres = set()
    for item in items:
        nombre = normalizar(item.get('nombre') or '')
        nombres.add(nombre)
        nombres.update(p for p in nombre.split() if len(p) >= MIN_PALABRA_MUNICIPIO and p not in _GENERICAS)
    with _candado:
        _municipios = (time.monotonic(), nombres)
    return nombres


def municipio_en(texto: str, nombres: Optional[set[str]] = None) -> Optional[str]:
    limpio = f' {normalizar(texto)} '
    hallados = [n for n in (nombres if nombres is not None else _nombres_de_municipios()) if n and f' {n} ' in limpio]
    return max(hallados, key=len) if hallados else None


def menciona_municipio(texto: str, nombres: Optional[set[str]] = None) -> bool:
    return municipio_en(texto, nombres) is not None


async def motivo(pregunta: str, historial: list[dict], buscar: Callable[[str], Awaitable[bool]]) -> Optional[str]:
    texto = normalizar(pregunta)
    if _CODIGO.search(texto):
        return None
    if _AYUDA.search(texto):
        return 'ayuda'
    if _DOMINIO.search(texto):
        return 'palabra'
    if historial and len(texto.split()) <= MAX_PALABRAS_SEGUIMIENTO:
        return 'seguimiento'
    if menciona_municipio(texto):
        return 'municipio'
    if await buscar(pregunta):
        return 'busqueda'
    return None
