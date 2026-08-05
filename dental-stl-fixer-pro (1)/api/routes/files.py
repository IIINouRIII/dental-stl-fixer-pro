"""File endpoints: upload/analyze, merge, repair, export, raw STL."""
import json
import uuid
from typing import List

import trimesh
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import ComponentRecord, FileRecord, HistoryRecord
from ..schemas import (AnalysisResponse, MergeRequest, RepairRequest,
                       ValidationReport)
from ..stl_engine.analyzer import analyze_mesh
from ..stl_engine.components import get_components
from ..stl_engine.exporter import export_stl_bytes, validate_mesh
from ..stl_engine.fusion import fuse_meshes
from ..stl_engine.loader import StlLoadError, detect_format, load_stl_bytes, \
    load_stl_path
from ..stl_engine.repair import repair_mesh

router = APIRouter(prefix="/api", tags=["files"])


def _log(db: Session, file_id: str, filename: str, operation: str,
         result: str, message: str = "") -> None:
    db.add(HistoryRecord(
        id=uuid.uuid4().hex,
        file_id=file_id,
        filename=filename,
        operation=operation,
        result=result,
        message=message,
    ))
    db.commit()


def _get_record(db: Session, file_id: str) -> FileRecord:
    record = db.get(FileRecord, file_id)
    if record is None:
        raise HTTPException(status_code=404, detail="file not found")
    return record


def _mesh_path(record: FileRecord) -> str:
    return str((config.UPLOAD_DIR if record.kind == "original"
                else config.RESULTS_DIR) / f"{record.id}.stl")


@router.post("/files", response_model=AnalysisResponse)
async def upload_stl(file: UploadFile = File(...),
                     db: Session = Depends(get_db)):
    """Upload an STL, analyze it, and return the full analysis."""
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="empty file")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="file exceeds 512 MB limit")

    try:
        mesh, fmt = load_stl_bytes(data)
    except StlLoadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    file_id = uuid.uuid4().hex
    filename = file.filename or "untitled.stl"
    path = config.UPLOAD_DIR / f"{file_id}.stl"
    path.write_bytes(data)

    analysis = analyze_mesh(mesh, filename, len(data), fmt)
    analysis["file_id"] = file_id

    record = FileRecord(
        id=file_id,
        filename=filename,
        status="uploaded",
        kind="original",
        file_format=fmt,
        file_size=len(data),
        triangle_count=analysis["triangle_count"],
        vertex_count=analysis["vertex_count"],
        component_count=analysis["component_count"],
        watertight=analysis["watertight"],
        mesh_status=analysis["mesh_status"],
        analysis_json=json.dumps(analysis),
    )
    db.add(record)
    for comp in analysis["components"]:
        db.add(ComponentRecord(
            id=uuid.uuid4().hex,
            file_id=file_id,
            component_index=comp["index"],
            label=comp["label"],
            triangle_count=comp["triangle_count"],
            volume=comp["volume"],
            centroid_json=json.dumps(comp["centroid"]),
        ))
    db.commit()
    _log(db, file_id, filename, "upload",
         "ok" if analysis["watertight"] else "warning",
         f"{analysis['component_count']} component(s), "
         f"{analysis['triangle_count']} triangles")
    return AnalysisResponse(**analysis)


@router.get("/files/{file_id}", response_model=AnalysisResponse)
def get_file(file_id: str, db: Session = Depends(get_db)):
    record = _get_record(db, file_id)
    try:
        return AnalysisResponse(**json.loads(record.analysis_json))
    except Exception as exc:
        raise HTTPException(status_code=500,
                            detail=f"analysis snapshot missing: {exc}") from exc


@router.get("/files/{file_id}/stl")
def get_raw_stl(file_id: str, db: Session = Depends(get_db)):
    """Return the raw STL bytes for a file (original or processed)."""
    record = _get_record(db, file_id)
    return Response(
        content=_read_bytes(_mesh_path(record)),
        media_type="model/stl",
        headers={"Content-Disposition": f'inline; filename="{record.filename}"'},
    )


def _read_bytes(path: str) -> bytes:
    from pathlib import Path

    p = Path(path)
    if not p.exists():
        raise HTTPException(status_code=404,
                            detail="file data no longer available (session ended)")
    return p.read_bytes()


@router.post("/files/{file_id}/merge", response_model=ValidationReport)
def merge_components(file_id: str, req: MergeRequest,
                     db: Session = Depends(get_db)):
    """Fuse selected components with a boolean union, then repair + validate."""
    record = _get_record(db, file_id)
    if record.kind != "original":
        raise HTTPException(status_code=400,
                            detail="merge applies to the original upload only")
    try:
        mesh = trimesh.load(_mesh_path(record))
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"cannot reload mesh: {exc}")

    components = get_components(mesh)
    indices = req.component_indices or list(range(len(components)))
    invalid = [i for i in indices if i < 0 or i >= len(components)]
    if invalid:
        raise HTTPException(
            status_code=422,
            detail=f"component indices out of range: {invalid}",
        )
    if not indices:
        raise HTTPException(status_code=422, detail="no components selected")

    submeshes = [mesh.submesh([components[i].faces], append=False,
                              only_watertight=False)[0] for i in indices]
    # Dental-safe repair first so the boolean engine sees watertight shells.
    repaired = [repair_mesh(s, req.repair_level) for s in submeshes]
    # Fuse: boolean union (touching shells) + dental gap fusion (small gaps).
    result, fused, warnings, notes = fuse_meshes(repaired, max_gap=req.max_gap)
    # Light cleanup pass (normals/duplicates) without further hole filling.
    result = repair_mesh(result, "Low")

    validation = validate_mesh(result)
    report = ValidationReport(
        result_file_id="",
        fused=fused,
        watertight=validation["watertight"],
        winding_consistent=validation["winding_consistent"],
        component_count=validation["component_count"],
        triangle_count=validation["triangle_count"],
        vertex_count=validation["vertex_count"],
        warnings=warnings,
        notes=notes,
        message=(
            "Fusion successful — single connected shell, CAD-ready."
            if fused
            else "Fusion incomplete — shells are not physically connected."
        ),
    )

    # Persist the processed result as a new file record.
    result_id = uuid.uuid4().hex
    result_path = config.RESULTS_DIR / f"{result_id}.stl"
    result_path.write_bytes(export_stl_bytes(result, "binary"))

    db.add(FileRecord(
        id=result_id,
        filename=f"fixed_{record.filename}",
        status="processed" if fused else "warning",
        kind="processed",
        file_format="binary",
        file_size=result_path.stat().st_size,
        triangle_count=report.triangle_count,
        vertex_count=report.vertex_count,
        component_count=report.component_count,
        watertight=report.watertight,
        mesh_status="Connected" if report.component_count <= 1 else "Disconnected",
        analysis_json=json.dumps({
            "file_id": result_id,
            "filename": f"fixed_{record.filename}",
            "file_size": result_path.stat().st_size,
            "file_format": "binary",
            "triangle_count": report.triangle_count,
            "vertex_count": report.vertex_count,
            "component_count": report.component_count,
            "watertight": report.watertight,
            "winding_consistent": report.winding_consistent,
            "bounds": [],
            "mesh_status": "Connected" if report.component_count <= 1
            else "Disconnected",
            "min_gap": None,
            "components": [],
            "distances": [],
        }),
    ))
    db.commit()

    report.result_file_id = result_id
    record.status = "processed" if fused else "warning"
    db.commit()
    _log(db, file_id, record.filename, "merge",
         "ok" if fused else "warning",
         "; ".join(warnings + notes) or report.message)
    return report


@router.post("/files/{file_id}/repair", response_model=ValidationReport)
def repair_file(file_id: str, req: RepairRequest, db: Session = Depends(get_db)):
    """Repair the whole mesh (all components) without fusing."""
    record = _get_record(db, file_id)
    if record.kind != "original":
        raise HTTPException(status_code=400,
                            detail="repair applies to the original upload only")
    try:
        mesh = trimesh.load(_mesh_path(record))
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"cannot reload mesh: {exc}")

    result = repair_mesh(mesh, req.repair_level)
    validation = validate_mesh(result)

    result_id = uuid.uuid4().hex
    result_path = config.RESULTS_DIR / f"{result_id}.stl"
    result_path.write_bytes(export_stl_bytes(result, "binary"))

    report = ValidationReport(
        result_file_id=result_id,
        fused=False,
        watertight=validation["watertight"],
        winding_consistent=validation["winding_consistent"],
        component_count=validation["component_count"],
        triangle_count=validation["triangle_count"],
        vertex_count=validation["vertex_count"],
        warnings=[],
        message="Repair pass complete — topology cleaned, anatomy preserved.",
    )

    db.add(FileRecord(
        id=result_id,
        filename=f"fixed_{record.filename}",
        status="processed",
        kind="processed",
        file_format="binary",
        file_size=result_path.stat().st_size,
        triangle_count=report.triangle_count,
        vertex_count=report.vertex_count,
        component_count=report.component_count,
        watertight=report.watertight,
        mesh_status="Connected" if report.component_count <= 1 else "Disconnected",
        analysis_json=json.dumps({
            "file_id": result_id,
            "filename": f"fixed_{record.filename}",
            "file_size": result_path.stat().st_size,
            "file_format": "binary",
            "triangle_count": report.triangle_count,
            "vertex_count": report.vertex_count,
            "component_count": report.component_count,
            "watertight": report.watertight,
            "winding_consistent": report.winding_consistent,
            "bounds": [],
            "mesh_status": "Connected" if report.component_count <= 1
            else "Disconnected",
            "min_gap": None,
            "components": [],
            "distances": [],
        }),
    ))
    db.commit()
    _log(db, file_id, record.filename, "repair", "ok", report.message)
    return report


@router.get("/files/{file_id}/export")
def export_file(file_id: str, format: str = "binary",
                db: Session = Depends(get_db)):
    """Stream the STL back as a download (binary or ASCII)."""
    record = _get_record(db, file_id)
    if format not in ("binary", "ascii"):
        raise HTTPException(status_code=422, detail="format must be binary|ascii")
    try:
        mesh = trimesh.load(_mesh_path(record))
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"cannot reload mesh: {exc}")

    data = export_stl_bytes(mesh, format)
    filename = f"fixed_{record.filename}"
    if not filename.lower().endswith(".stl"):
        filename += ".stl"
    return Response(
        content=data,
        media_type="model/stl",
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"',
            "X-Validation-Component-Count": str(
                len(get_components(mesh))),
        },
    )
