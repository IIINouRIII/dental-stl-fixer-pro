"""Full STL analysis for the upload endpoint."""
from typing import List

import numpy as np
import trimesh

from .components import Component, get_components, min_vertex_distance
from .loader import StlLoadError


def analyze_mesh(mesh: trimesh.Trimesh, filename: str, file_size: int,
                 file_format: str) -> dict:
    """Produce the AnalysisResponse payload as a plain dict."""
    try:
        components: List[Component] = get_components(mesh)
    except Exception as exc:
        raise StlLoadError(f"component detection failed: {exc}") from exc

    # Pairwise minimum vertex distances between shells.
    distances: List[dict] = []
    min_gap: float | None = None
    for i in range(len(components)):
        for j in range(i + 1, len(components)):
            vi = mesh.vertices[mesh.faces[components[i].faces]].reshape(-1, 3)
            vj = mesh.vertices[mesh.faces[components[j].faces]].reshape(-1, 3)
            d = min_vertex_distance(vi, vj)
            distances.append({"a": i, "b": j, "distance": round(d, 5)})
            if min_gap is None or d < min_gap:
                min_gap = d

    watertight = bool(mesh.is_watertight)
    winding = bool(mesh.is_winding_consistent) if len(mesh.faces) else False

    return {
        "filename": filename,
        "file_size": file_size,
        "file_format": file_format,
        "triangle_count": int(len(mesh.faces)),
        "vertex_count": int(len(mesh.vertices)),
        "component_count": len(components),
        "watertight": watertight,
        "winding_consistent": winding,
        "bounds": [[float(v) for v in mesh.bounds[0]],
                   [float(v) for v in mesh.bounds[1]]],
        "mesh_status": "Connected" if len(components) <= 1 else "Disconnected",
        "min_gap": round(min_gap, 5) if min_gap is not None else None,
        "components": [
            {
                "index": c.index,
                "label": c.label,
                "triangle_start": int(c.faces.min()),
                "triangle_count": c.triangle_count,
                "vertex_count": c.vertex_count,
                "volume": round(c.volume, 4),
                "centroid": [round(float(v), 4) for v in c.centroid],
                "bounds": c.bounds,
            }
            for c in components
        ],
        "distances": distances,
    }
