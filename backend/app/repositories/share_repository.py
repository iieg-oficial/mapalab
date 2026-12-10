from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models.share import MapShare

ORIGENES = ('evaluacion', 'asistente', 'mcp', 'visor')


def origen_mas_duradero(actual: Optional[str], nuevo: str) -> str:
    return max(actual or 'visor', nuevo, key=ORIGENES.index)


class ShareRepository:

    @staticmethod
    def get(session: Session, share_id: str) -> Optional[MapShare]:
        return session.query(MapShare).filter(MapShare.id == share_id).first()

    @staticmethod
    def upsert(
        session: Session,
        share_id: str,
        payload: dict,
        kind: str,
        schema_version: int,
        created_ip_hash: Optional[str],
        origen: str = 'visor',
    ) -> MapShare:
        existing = session.query(MapShare).filter(MapShare.id == share_id).first()
        if existing is not None:
            existing.last_accessed_at = datetime.utcnow()
            existing.access_count = (existing.access_count or 0) + 1
            existing.origen = origen_mas_duradero(existing.origen, origen)
            session.flush()
            return existing
        share = MapShare(
            id=share_id,
            payload=payload,
            kind=kind,
            schema_version=schema_version,
            created_ip_hash=created_ip_hash,
            origen=origen,
        )
        session.add(share)
        session.flush()
        return share

    @staticmethod
    def borrar_de_origen(session: Session, ids: list[str], origen: str) -> int:
        if not ids:
            return 0
        borrados = (
            session.query(MapShare)
            .filter(MapShare.id.in_(ids), MapShare.origen == origen, MapShare.pinned_until.is_(None))
            .delete(synchronize_session=False)
        )
        session.flush()
        return borrados

    @staticmethod
    def bump_access(session: Session, share: MapShare) -> None:
        share.last_accessed_at = datetime.utcnow()
        share.access_count = (share.access_count or 0) + 1
        session.flush()

    @staticmethod
    def pin(session: Session, share: MapShare, until: datetime) -> None:
        share.pinned_until = until
        session.flush()

    @staticmethod
    def unpin(session: Session, share: MapShare) -> None:
        share.pinned_until = None
        session.flush()
