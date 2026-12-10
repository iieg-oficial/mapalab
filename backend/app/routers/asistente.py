from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator

from app.services import asistente, asistente_registro
from app.services.share_service import hash_ip
from app.utils.client_ip import get_client_ip
from app.utils.rate_limiter import RateLimiter

router = APIRouter(prefix='/asistente', tags=['Asistente'])

MAX_MENSAJES = 6
MAX_CARACTERES_MENSAJE = 800
MAX_CARACTERES_HISTORIAL = 4000
LIMITE_PREGUNTAS = 20
VENTANA_LIMITE_S = 600.0

_limite = RateLimiter(LIMITE_PREGUNTAS, VENTANA_LIMITE_S)


class Mensaje(BaseModel):
    role: Literal['user', 'assistant']
    content: str = Field(min_length=1, max_length=MAX_CARACTERES_MENSAJE)


class Pregunta(BaseModel):
    pregunta: str = Field(min_length=2, max_length=300)
    historial: list[Mensaje] = Field(default_factory=list, max_length=MAX_MENSAJES)

    @field_validator('historial')
    @classmethod
    def _alternado(cls, historial: list[Mensaje]) -> list[Mensaje]:
        esperados = ['user' if n % 2 == 0 else 'assistant' for n in range(len(historial))]
        if [m.role for m in historial] != esperados or len(historial) % 2:
            raise ValueError('El historial debe alternar user y assistant, empezando por user y terminando en assistant')
        if sum(len(m.content) for m in historial) > MAX_CARACTERES_HISTORIAL:
            raise ValueError('El historial es demasiado largo')
        return historial


class Valoracion(BaseModel):
    id_consulta: str = Field(pattern=r'^[0-9a-f]{16}$')
    valor: Literal[1, -1]


@router.post('/')
async def preguntar(cuerpo: Pregunta, request: Request) -> StreamingResponse:
    if not asistente.disponible():
        raise HTTPException(status_code=503, detail='El asistente no está configurado.')
    ip = get_client_ip(request)
    if not _limite.hit(ip or 'desconocida'):
        raise HTTPException(status_code=429, detail='Hiciste muchas preguntas seguidas. Intenta en unos minutos.')
    historial = [{'role': m.role, 'content': m.content.strip()} for m in cuerpo.historial]
    return StreamingResponse(
        asistente.responder(cuerpo.pregunta.strip(), historial=historial, ip_hash=hash_ip(ip)),
        media_type='application/x-ndjson',
        headers={'Cache-Control': 'no-store', 'X-Accel-Buffering': 'no'},
    )


@router.post('/valoracion', status_code=204)
async def valorar(cuerpo: Valoracion) -> None:
    asistente_registro.valorar(cuerpo.id_consulta, cuerpo.valor)
