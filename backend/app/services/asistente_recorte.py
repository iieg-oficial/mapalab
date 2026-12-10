import json
from typing import Any

MAX_RESULTADO = 3000
MAX_CADENA = 300


def _texto(datos: Any) -> str:
    return json.dumps(datos, ensure_ascii=False, separators=(',', ':'))


def _con_tope(datos: Any, tope: int) -> Any:
    if isinstance(datos, list):
        return {'resultados': datos[:tope], 'truncado': True, 'total': len(datos)}
    listas = {k: v for k, v in datos.items() if isinstance(v, list) and len(v) > tope}
    return {**datos, **{k: v[:tope] for k, v in listas.items()}, 'truncado': True, 'total': {k: len(v) for k, v in listas.items()}}


def _sin_cadenas_largas(datos: Any) -> Any:
    if not isinstance(datos, dict):
        return datos
    largas = {k: v[:MAX_CADENA] + '…' for k, v in datos.items() if isinstance(v, str) and len(v) > MAX_CADENA}
    return {**datos, **largas, 'truncado': True} if largas else datos


def _mayor_lista(datos: Any) -> int:
    if isinstance(datos, list):
        return len(datos)
    return max((len(v) for v in datos.values() if isinstance(v, list)), default=0)


def recortar_resultado(texto: str, maximo: int = MAX_RESULTADO) -> str:
    if len(texto) <= maximo:
        return texto
    try:
        datos = json.loads(texto)
    except ValueError:
        return texto[:maximo]
    if not isinstance(datos, (list, dict)):
        return texto[:maximo]
    datos = _sin_cadenas_largas(datos)
    if len(_texto(datos)) <= maximo:
        return _texto(datos)
    tope = _mayor_lista(datos)
    while tope > 0:
        tope -= max(1, tope // 4)
        recortado = _texto(_con_tope(datos, tope))
        if len(recortado) <= maximo:
            return recortado
    return _texto({'truncado': True, 'error': 'El resultado es demasiado grande; acota la búsqueda'})
