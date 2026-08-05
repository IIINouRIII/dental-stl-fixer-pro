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
    """Fill small holes with PyMeshFix; returns None if unavailable/fails.

    Watertight shells skip hole-filling entirely — pymeshfix is only needed
    to close open boundaries before boolean fusion, and it is pathologically
    slow on low-poly, long-edge shells that are already closed.
    """
    if mesh.is_watertight:
        return None
    try:
        import pymeshfix
    except ImportError:
        return None
    try:
        fix = pymeshfix.MeshFix(mesh.vertices, mesh.faces)
        # Topology repair only: never join separate shells, never delete
        # components that are not the largest.
        fix.repair(joincomp=False, remove_smallest_components=False)
        fix.fill_holes(n_edges=limit)
        faces = np.asarray(fix.faces)
        if faces is None or len(faces) == 0:
            return None
        points = np.asarray(fix.points)
        return trimesh.Trimesh(vertices=points.copy(), faces=faces.copy(),
                               process=False)
    except Exception:
        return None


def repair_mesh(mesh: trimesh.Trimesh, level: str = "Medium") -> trimesh.Trimesh:
    """Run the repair pipeline. Returns a repaired copy."""
    if level not in REPAIR_LEVELS:
        level = "Medium"

    result = mesh.copy()
    was_watertight = bool(result.is_watertight)
    try:
        # 1. Merge duplicate vertices (keeps face count/order).
        result.merge_vertices()
        # 2. Drop degenerate and duplicate faces (trimesh 5.0 API).
        if hasattr(result, "nondegenerate_faces"):
            result.update_faces(result.nondegenerate_faces())
        if hasattr(result, "unique_faces"):
            result.update_faces(result.unique_faces())
        # 3. Fix winding / face normals.
        trimesh.repair.fix_normals(result)
    except Exception:
        # Keep whatever survived; never crash the pipeline.
        pass

    # Dental-safe guard: boolean-union output can contain *load-bearing*
    # degenerate faces — dropping them (or merging seam vertices) opens a
    # surface that was closed. Never let the cleanup make a watertight mesh
    # worse: restore the original faces and only re-orient normals.
    if was_watertight and not bool(result.is_watertight):
        result = mesh.copy()
        try:
            trimesh.repair.fix_normals(result)
        except Exception:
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
                if hasattr(result, "nondegenerate_faces"):
                    result.update_faces(result.nondegenerate_faces())
                trimesh.repair.fix_normals(result)
            except Exception:
                pass
    return result
