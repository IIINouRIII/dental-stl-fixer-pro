"""User-configurable fusion settings."""
from typing import Dict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import SettingRecord
from ..schemas import SettingsResponse, SettingsUpdate

router = APIRouter(prefix="/api", tags=["settings"])


def _read_settings(db: Session) -> Dict[str, str]:
    rows = db.query(SettingRecord).all()
    return {row.key: row.value for row in rows}


@router.get("/settings", response_model=SettingsResponse)
def get_settings(db: Session = Depends(get_db)):
    values = {**config.DEFAULT_SETTINGS, **_read_settings(db)}
    return SettingsResponse(
        max_gap=float(values["max_gap"]),
        repair_level=str(values["repair_level"]),
        voxel_resolution=float(values["voxel_resolution"]),
    )


@router.put("/settings", response_model=SettingsResponse)
def update_settings(update: SettingsUpdate, db: Session = Depends(get_db)):
    changes = {
        "max_gap": update.max_gap,
        "repair_level": update.repair_level,
        "voxel_resolution": update.voxel_resolution,
    }
    for key, value in changes.items():
        if value is None:
            continue
        if key == "repair_level":
            if value not in ("Low", "Medium", "High"):
                raise ValueError("repair_level must be Low|Medium|High")
        db.merge(SettingRecord(key=key, value=str(value)))
    db.commit()

    values = {**config.DEFAULT_SETTINGS, **_read_settings(db)}
    return SettingsResponse(
        max_gap=float(values["max_gap"]),
        repair_level=str(values["repair_level"]),
        voxel_resolution=float(values["voxel_resolution"]),
    )
