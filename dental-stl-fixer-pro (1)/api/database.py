"""SQLAlchemy engine, session and schema bootstrap for the local SQLite DB."""
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from . import config


class Base(DeclarativeBase):
    pass


engine = create_engine(
    f"sqlite:///{config.DB_PATH}",
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _seed_default_settings(db: Session) -> None:
    from .models import SettingRecord

    for key, value in config.DEFAULT_SETTINGS.items():
        if db.get(SettingRecord, key) is None:
            db.add(SettingRecord(key=key, value=str(value)))
    db.commit()


def init_db() -> None:
    config.ensure_dirs()
    # Import models so they register on Base.metadata before create_all.
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        _seed_default_settings(db)
    finally:
        db.close()
