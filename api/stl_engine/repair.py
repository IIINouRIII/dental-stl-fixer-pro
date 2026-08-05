"""Dental-safe repair engine.

Topology repair only: we fix winding/normals, remove duplicate and
degenerate faces, merge duplicate vertices and fill *small* holes. We never
smooth, decimate or otherwise move anatomy — crown morphology, occlusal
surfaces, margins and contact points stay untouched.
"""
from typing import Optional

import numpy as np
import trimesh

REPAIR_LEVELS = ("Low", "Medium", "High")

# Small-hole fill limits (max hole edge count) per repair level.
HOLE_LIMITS = {"Low": 4, "Medium": 8, "High": 16}


def _hole_fill_pymeshfix(mesh: trimesh.Trimesh, limit: int) -> Optional[trimesh.Trimesh]:
    """Fill small holes with PyMeshFix; returns None if unavailable/fails."""
    try:
        import pymeshfix
    except ImportError:
        return None
    try:
        fix = pymeshfix.MeshFix(mesh.vertices, mesh.faces)
        fix.repair(verbose=False)
        fix.fill_holes(max_size=limit)
        repaired = fix.mesh
        if repaired is not None and len(repaired.faces) > 0:
            return repaired
    except Exception:
        return None
    return None


def repair_mesh(mesh: trimesh.Trimesh, level: str = "Medium") -> trimesh.Trimesh:
    """Run the repair pipeline. Returns a repaired copy."""
    if level not in REPAIR_LEVELS:
        level = "Medium"

    result = mesh.copy()
    try:
        # 1. Merge duplicate vertices (keeps face count/order).
        result.merge_vertices()
        # 2. Drop degenerate and duplicate faces.
        result.remove_degenerate_faces()
        if hasattr(result, "remove_duplicate_faces"):
            result.remove_duplicate_faces()
        # 3. Fix winding / face normals.
        trimesh.repair.fix_normals(result)
    except Exception:
        # Keep whatever survived; never crash the pipeline.
        pass

    # 4. Small-hole filling (only above Low, only small holes).
    limit = HOLE_LIMITS.get(level, 8)
    if level != "Low":
        repaired = _hole_fill_pymeshfix(result, limit)
        if repaired is not None:
            result = repaired
            # Re-run cleanup + normals after filling.
            try:
                result.merge_vertices()
                result.remove_degenerate_faces()
                trimesh.repair.fix_normals(result)
            except Exception:
                pass
    return result
