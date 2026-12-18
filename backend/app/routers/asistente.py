from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.services import asistente

router = APIRouter(prefix='/asistente', tags=['Asistente'])


class Pregunta(BaseModel):
    pregunta: str = Field(min_length=2, max_length=300)


@router.post('/')
async def preguntar(cuerpo: Pregunta) -> StreamingResponse:
    if not asistente.disponible():
        raise HTTPException(status_code=503, detail='El asistente no está configurado.')
    return StreamingResponse(
        asistente.responder(cuerpo.pregunta.strip()),
        media_type='application/x-ndjson',
        headers={'Cache-Control': 'no-store', 'X-Accel-Buffering': 'no'},
    )
