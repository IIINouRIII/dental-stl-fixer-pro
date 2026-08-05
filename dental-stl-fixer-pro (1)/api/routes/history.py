"""Dashboard endpoints: history, statistics, logs."""
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import FileRecord, HistoryRecord
from ..schemas import FileSummary, HistoryItem, StatsResponse

router = APIRouter(prefix="/api", tags=["dashboard"])


def _iso(dt) -> str:
    return dt.isoformat() if dt else ""


@router.get("/history", response_model=List[FileSummary])
def get_history(db: Session = Depends(get_db)):
    records = (db.query(FileRecord)
               .order_by(FileRecord.created_at.desc())
               .limit(100)
               .all())
    return [
        FileSummary(
            id=r.id,
            filename=r.filename,
            status=r.status,
            kind=r.kind,
            file_format=r.file_format,
            file_size=r.file_size,
            triangle_count=r.triangle_count,
            vertex_count=r.vertex_count,
            component_count=r.component_count,
            watertight=r.watertight,
            mesh_status=r.mesh_status,
            created_at=_iso(r.created_at),
        )
        for r in records
    ]


@router.get("/stats", response_model=StatsResponse)
def get_stats(db: Session = Depends(get_db)):
    total = db.query(func.count(FileRecord.id)).scalar() or 0
    succeeded = (db.query(func.count(FileRecord.id))
                 .filter(FileRecord.status.in_(["processed", "exported"]))
                 .scalar() or 0)
    failed = (db.query(func.count(FileRecord.id))
              .filter(FileRecord.status == "failed")
              .scalar() or 0)
    total_bytes = (db.query(func.coalesce(func.sum(FileRecord.file_size), 0))
                   .scalar() or 0)
    return StatsResponse(
        processed=total,
        succeeded=succeeded,
        failed=failed,
        total_bytes=int(total_bytes),
    )


@router.get("/logs", response_model=List[HistoryItem])
def get_logs(db: Session = Depends(get_db)):
    rows = (db.query(HistoryRecord)
            .order_by(HistoryRecord.timestamp.desc())
            .limit(100)
            .all())
    return [
        HistoryItem(
            id=r.id,
            file_id=r.file_id,
            filename=r.filename,
            operation=r.operation,
            result=r.result,
            message=r.message,
            timestamp=_iso(r.timestamp),
        )
        for r in rows
    ]
