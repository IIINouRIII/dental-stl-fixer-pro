"""SQLAlchemy ORM models for files, components, history and settings."""
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class FileRecord(Base):
    __tablename__ = "files"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32), default="uploaded")
    # original | processed
    kind: Mapped[str] = mapped_column(String(32), default="original")
    file_format: Mapped[str] = mapped_column(String(16), default="binary")
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    triangle_count: Mapped[int] = mapped_column(Integer, default=0)
    vertex_count: Mapped[int] = mapped_column(Integer, default=0)
    component_count: Mapped[int] = mapped_column(Integer, default=0)
    watertight: Mapped[bool] = mapped_column(default=False)
    mesh_status: Mapped[str] = mapped_column(String(32), default="Connected")
    # Snapshot of the full analysis (JSON) for fast re-fetch.
    analysis_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)


class ComponentRecord(Base):
    __tablename__ = "components"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    file_id: Mapped[str] = mapped_column(String(64), ForeignKey("files.id"))
    component_index: Mapped[int] = mapped_column(Integer)
    label: Mapped[str] = mapped_column(String(32))
    triangle_count: Mapped[int] = mapped_column(Integer, default=0)
    volume: Mapped[float] = mapped_column(Float, default=0.0)
    centroid_json: Mapped[str] = mapped_column(Text, default="[]")


class HistoryRecord(Base):
    __tablename__ = "processing_history"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    file_id: Mapped[str] = mapped_column(String(64), index=True)
    filename: Mapped[str] = mapped_column(String(255), default="")
    operation: Mapped[str] = mapped_column(String(32))
    result: Mapped[str] = mapped_column(String(32), default="ok")
    message: Mapped[str] = mapped_column(Text, default="")
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=_now)


class SettingRecord(Base):
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")
