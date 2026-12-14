import random
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Optional

MAPA = [
    'Muéstrame {capa}{lugar}{año}', 'Quiero ver {capa}{lugar}{año}', 'Mapa de {capa}{lugar}{año}',
    '¿Dónde hay {capa}{lugar}?', 'Ubica {capa}{lugar}', 'Pon en el mapa {capa}{lugar}{año}',
    'Enséñame {capa}{lugar}{año}', '{capa}{lugar}{año}', 'Necesito un mapa de {capa}{lugar}{año}',
    '¿Me muestras {capa}{lugar}{año}?',
]
CONTEO = [
    '¿Cuántos registros de {capa} hay{lugar}{año}?', '¿Cuántos casos de {capa} hubo{lugar}{año}?',
    'Dame la cifra de {capa}{lugar}{año}', '¿Cuánto suma {capa}{lugar}{año}?', 'Conteo de {capa}{lugar}{año}',
]
COMPARAR = [
    'Compara {capa}{lugar} entre años', '¿Cómo cambió {capa}{lugar}?',
    'Compara {capa}{lugar} con el año anterior', 'Quiero comparar {capa}{lugar} en dos años',
]
SEGUIR_MUNICIPIO = ['¿y en {m}?', 'y en {m}', 'ahora en {m}', '¿Y para {m}?', 'lo mismo en {m}']
SEGUIR_MAPA = ['ahora muéstralo en el mapa', 'ponlo en el mapa', '¿me lo muestras en el mapa?']
TEMAS = ['¿Qué temas hay?', '¿Qué información tienen?', '¿Qué datos hay en el visor?']
TEMA = ['¿Qué capas hay de {t}?', '¿Qué hay de {t}?', 'Capas de {t}', '¿Qué información tienen de {t}?']
SIN_RESULTADO = [
    ('Muéstrame los precios de la vivienda en {m}', 'precios de la vivienda'), ('Mapa de accidentes viales en {m}', 'accidentes viales'),
    ('¿Dónde hay gasolineras en {m}?', 'gasolineras'), ('Mapa de la contaminación del aire', 'contaminación del aire'),
    ('Ubica los cines de {m}', 'cines'), ('Mapa de ventas de autos por municipio', 'ventas de autos'),
    ('¿Dónde están los hoteles en {m}?', 'hoteles'), ('Muéstrame las rutas de camión de {m}', 'rutas de camión'),
]
GENERICAS = {'otros', 'internacional', 'nacional', 'estatal', 'local', 'total'}
REPARTO = {'mapa': 40, 'conteo': 18, 'comparar': 10, 'seguimiento': 14, 'dedo': 10, 'temas': 5, 'sin_resultado': 3}


@dataclass
class Objetivo:
    tool: Optional[str]
    capa: Optional[str] = None
    municipio: Optional[str] = None
    year: Optional[str] = None
    tema: Optional[str] = None
    frase: Optional[str] = None


@dataclass
class Caso:
    categoria: str
    turnos: list[str]
    objetivos: list[Objetivo] = field(default_factory=list)


def sin_acentos(texto: str) -> str:
    return unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode()


def frase_de(nombre: str) -> str:
    calificado = re.match(r'^((?:Con|Sin) .+) \((.+)\)$', nombre)
    if calificado:
        return f'{calificado.group(2)[0].lower()}{calificado.group(2)[1:]} {calificado.group(1).lower()}'
    nivel = re.match(r'^(.+) \((\w+ nivel)\)$', nombre)
    if nivel:
        nombre = f'{nivel.group(1)} de {nivel.group(2).lower()}'
    base = re.sub(r'\s*\((?:tasa|tasa anual|%)\)\s*$', '', nombre).strip()
    base = base[0].lower() + base[1:] if base[:2] != base[:2].upper() else base
    tasa = re.search(r'\((tasa(?: anual)?)\)$', nombre)
    return f'la {tasa.group(1)} de {base}' if tasa else base


def normalizar_nombre(nombre: str) -> str:
    return sin_acentos(nombre).lower().strip()


def con_dedo(texto: str, azar: random.Random) -> str:
    palabras = texto.split()
    largas = [i for i, p in enumerate(palabras) if len(p) >= 6]
    if largas:
        i = azar.choice(largas)
        p = palabras[i]
        j = azar.randrange(1, len(p) - 2)
        palabras[i] = p[:j] + p[j + 1] + p[j] + p[j + 2:] if azar.random() < 0.5 else p[:j] + p[j + 1:]
    return sin_acentos(' '.join(palabras)).lower().rstrip('?').lstrip('¿')


def _lugar(municipio: Optional[str], azar: random.Random) -> str:
    return f" {azar.choice(['en', 'de'])} {municipio}" if municipio else ''


def _pregunta(plantillas: list[str], capa: dict, municipio: Optional[str], year: Optional[str], azar: random.Random) -> str:
    texto = azar.choice(plantillas).format(capa=frase_de(capa['nombre']), lugar=_lugar(municipio, azar), año=f' en {year}' if year else '')
    return texto[0].upper() + texto[1:]


class Generador:
    def __init__(self, capas: list[dict], municipios: list[str], temas: list[str], semilla: int) -> None:
        self.capas = [c for c in capas if normalizar_nombre(c['nombre']) not in GENERICAS]
        self.municipios, self.temas = municipios, [t for t in temas if t != 'General']
        self.contables = [c for c in self.capas if c.get('contable') and not c['id'].startswith('tasa_') and '(%)' not in c['nombre']]
        self.temporales = [c for c in self.capas if c['id'].startswith('tasa_') and c.get('year')]
        self.azar = random.Random(semilla)

    def _municipio(self, capa: dict, probabilidad: float = 0.7) -> Optional[str]:
        return self.azar.choice(self.municipios) if capa.get('municipal') and self.azar.random() < probabilidad else None

    def _year(self, capa: dict, probabilidad: float = 0.2) -> Optional[str]:
        return capa.get('year') if capa.get('year') and self.azar.random() < probabilidad else None

    def mapa(self, plantillas: list[str] = MAPA) -> Caso:
        capa = self.azar.choice(self.capas)
        municipio = self._municipio(capa)
        year = self._year(capa)
        pregunta = _pregunta(plantillas, capa, municipio, year, self.azar)
        return Caso('mapa', [pregunta], [Objetivo('crear_mapa', capa['id'], municipio, year)])

    def conteo(self) -> Caso:
        capa = self.azar.choice(self.contables)
        municipio = self._municipio(capa, 0.85)
        year = self._year(capa)
        return Caso('conteo', [_pregunta(CONTEO, capa, municipio, year, self.azar)], [Objetivo('cifras', capa['id'], municipio, year)])

    def comparar(self) -> Caso:
        capa = self.azar.choice(self.temporales)
        municipio = self._municipio(capa, 0.4)
        return Caso('comparar', [_pregunta(COMPARAR, capa, municipio, None, self.azar)], [Objetivo('comparar', capa['id'], municipio)])

    def seguimiento(self) -> Caso:
        if self.azar.random() < 0.6:
            primero = self.mapa()
            if not primero.objetivos[0].municipio:
                return primero
            otro = self.azar.choice(self.municipios)
            segundo = self.azar.choice(SEGUIR_MUNICIPIO).format(m=otro)
            return Caso('seguimiento', [primero.turnos[0], segundo], [primero.objetivos[0], Objetivo('crear_mapa', primero.objetivos[0].capa, otro)])
        primero = self.conteo()
        anterior = primero.objetivos[0]
        return Caso('seguimiento', [primero.turnos[0], self.azar.choice(SEGUIR_MAPA)], [anterior, Objetivo('crear_mapa', anterior.capa, anterior.municipio, anterior.year)])

    def dedo(self) -> Caso:
        caso = self.mapa() if self.azar.random() < 0.7 else self.conteo()
        return Caso('dedo', [con_dedo(caso.turnos[0], self.azar)], caso.objetivos)

    def temas_caso(self) -> Caso:
        if self.azar.random() < 0.3:
            return Caso('temas', [self.azar.choice(TEMAS)], [Objetivo('temas')])
        tema = self.azar.choice(self.temas)
        return Caso('temas', [self.azar.choice(TEMA).format(t=tema.lower())], [Objetivo('temas', tema=tema)])

    def sin_resultado(self) -> Caso:
        plantilla, frase = self.azar.choice(SIN_RESULTADO)
        return Caso('sin_resultado', [plantilla.format(m=self.azar.choice(self.municipios))], [Objetivo(None, frase=frase)])

    def caso(self) -> Caso:
        categoria = self.azar.choices(list(REPARTO), weights=list(REPARTO.values()))[0]
        return {'temas': self.temas_caso}.get(categoria, getattr(self, categoria))()
