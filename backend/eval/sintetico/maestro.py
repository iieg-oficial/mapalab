import json
import random
import re
from typing import Any, Optional

from app.services.asistente_alcance import normalizar
from app.services.asistente_parseo import _mapa_de, capas_de
from eval.sintetico.plantillas import Objetivo, frase_de

ACCIONES = ('crear_mapa', 'cifras', 'comparar')
_BLOQUE = re.compile(r'^- ([^:\s]+): (.+)$', re.MULTILINE)
MAX_OTRAS = 2


class Descartar(Exception):
    pass


class Maestro:
    def __init__(self, nombres: dict[str, str], temas: list[str]) -> None:
        self.nombres, self.temas = nombres, temas
        self.objetivo: Optional[Objetivo] = None
        self.shares: set[str] = set()

    async def chat(self, cliente: Any, mensajes: list[dict], tools: list[dict], opciones: Optional[dict] = None) -> dict:
        return {'message': self.siguiente(mensajes), 'done_reason': 'stop'}

    def siguiente(self, mensajes: list[dict]) -> dict:
        o = self.objetivo
        ultima = max(i for i, m in enumerate(mensajes) if m['role'] == 'user')
        pregunta = mensajes[ultima]['content']
        hechos = {m['tool_name']: m['content'] for m in mensajes[ultima + 1:] if m['role'] == 'tool'}
        self.shares.update(m['id'] for n in ACCIONES if n in hechos and (m := _mapa_de(hechos[n])))
        bloque = [(i, n) for m in mensajes if m['role'] == 'system' for i, n in _BLOQUE.findall(m['content'])]
        if o.tool is None:
            return self._sin_resultado(o, hechos, bloque)
        if o.tool == 'temas':
            if hechos:
                raise Descartar('temas sin respuesta directa')
            return _llamada('temas', {'tema': o.tema} if o.tema else {})
        if o.tool in hechos:
            return self._final(o, hechos[o.tool], pregunta, self._candidatas(bloque, hechos))
        candidatas = self._candidatas(bloque, hechos)
        entre_candidatas = o.capa in {c['id'] for c in candidatas}
        del_contexto = any(o.capa in (m.get('content') or '') for m in mensajes[1:ultima] if m['role'] != 'system')
        conocida = entre_candidatas or del_contexto
        if not conocida and 'buscar_capas' not in hechos:
            return _llamada('buscar_capas', {'texto': frase_de(self.nombres[o.capa])})
        if not conocida:
            raise Descartar('la búsqueda no trae la capa')
        if entre_candidatas:
            self._revisar_orden(o.capa, pregunta, candidatas)
        return _llamada(o.tool, _argumentos(o))

    def _candidatas(self, bloque: list[tuple[str, str]], hechos: dict[str, str]) -> list[dict]:
        if 'buscar_capas' in hechos:
            return capas_de(hechos['buscar_capas'])
        return [{'id': i, 'nombre': n} for i, n in bloque]

    def _revisar_orden(self, capa: str, pregunta: str, candidatas: list[dict]) -> None:
        texto = normalizar(pregunta)
        if candidatas and candidatas[0]['id'] == capa:
            return
        nombradas = sorted((c for c in candidatas if normalizar(frase_de(c['nombre'])) in texto), key=lambda c: -len(frase_de(c['nombre'])))
        if not nombradas or nombradas[0]['id'] != capa:
            raise Descartar('la capa no es la primera ni la nombrada')

    def _sin_resultado(self, o: Objetivo, hechos: dict[str, str], bloque: list) -> dict:
        if bloque:
            raise Descartar('hubo candidatas previas')
        if 'buscar_capas' not in hechos:
            return _llamada('buscar_capas', {'texto': o.frase})
        if capas_de(hechos['buscar_capas']):
            raise Descartar('la búsqueda sí encontró capas')
        azar = random.Random(o.frase)
        temas = azar.sample(self.temas, k=min(3, len(self.temas)))
        return _texto(f"No encontré capas de {o.frase}. ¿Te sirve algo de {', '.join(temas[:-1])} o {temas[-1]}?")

    def _final(self, o: Objetivo, resultado: str, pregunta: str, candidatas: list[dict]) -> dict:
        try:
            datos = json.loads(resultado)
        except ValueError:
            print(f'falla {o.tool} {o.capa} {o.municipio}: {resultado[:120]}', flush=True)
            raise Descartar(f'falló {o.tool}')
        nombre = next((c['nombre'] for c in candidatas if c['id'] == o.capa), self.nombres[o.capa])
        lugar = f'en {o.municipio}' if o.municipio else 'en todo Jalisco'
        supuestos = [] if o.municipio else ['todo Jalisco']
        if o.tool == 'cifras':
            filtros = datos.get('filtros') or {}
            if 'conteo' not in datos:
                raise Descartar('sin conteo')
            fila = f"| {datos.get('capa') or nombre} | {o.municipio or 'Jalisco'} | {filtros.get('year') or '—'} | {datos['conteo']} |"
            nota = ' Supuse el año más reciente.' if filtros.get('year') and not o.year else ''
            return _texto(f'| Capa | Municipio | Año | Conteo |\n|---|---|---|---|\n{fila}\n{nota}'.rstrip())
        if o.tool == 'comparar':
            a, b = (datos.get('years') or [None, None])[:2]
            if not a or not b:
                raise Descartar('sin años')
            supuestos.append('los dos años más recientes')
            return _texto(f'Comparador de {nombre} {lugar}: {a} contra {b}. Supuse {" y ".join(supuestos)}.')
        year = datos.get('year')
        if year and not o.year:
            supuestos.append('el año más reciente')
        partes = [f"Mapa de {nombre} {lugar}{f', {year}' if year else ''}."]
        if supuestos:
            partes.append(f"Supuse {' y '.join(supuestos)}.")
        relacionadas = any(c['id'] == o.capa for c in candidatas)
        otras = [c['nombre'] for c in candidatas if c['id'] != o.capa][:MAX_OTRAS] if relacionadas else []
        if otras:
            partes.append(f"También hay {' y '.join(otras)}.")
        return _texto(' '.join(partes))


def _argumentos(o: Objetivo) -> dict:
    clave = 'capas' if o.tool == 'crear_mapa' else 'capa'
    valor = [o.capa] if o.tool == 'crear_mapa' else o.capa
    extra = {'municipio': o.municipio, 'year': None if o.tool == 'comparar' else o.year}
    return {clave: valor, **{k: v for k, v in extra.items() if v}}


def _llamada(nombre: str, argumentos: dict) -> dict:
    return {'role': 'assistant', 'content': '', 'tool_calls': [{'function': {'name': nombre, 'arguments': argumentos}}]}


def _texto(contenido: str) -> dict:
    return {'role': 'assistant', 'content': contenido}
