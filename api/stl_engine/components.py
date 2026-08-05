"""Connected shell detection inside a single STL mesh.

A dental STL often holds several disconnected bodies (crown + abutment...).
This module splits the mesh into independent shells by face adjacency and
keeps the *original* face indices so the 3D viewer can color each shell.
"""
from dataclasses import dataclass
from typing import List

import numpy as np
import trimesh


@dataclass
class Component:
    index: int
    label: str
    faces: np.ndarray          # original face indices
    triangle_count: int
    vertex_count: int
    volume: float
    centroid: List[float]
    bounds: List[List[float]]


def face_components(mesh: trimesh.Trimesh) -> List[np.ndarray]:
    """List of face-index groups (one per connected shell), largest first."""
    if len(mesh.faces) == 0:
        return []
    nodes = np.arange(len(mesh.faces))
    if len(mesh.face_adjacency) == 0:
        groups = [nodes]
    else:
        groups = trimesh.graph.connected_components(
            mesh.face_adjacency, nodes=nodes
        )
    return sorted(groups, key=len, reverse=True)


def get_components(mesh: trimesh.Trimesh) -> List[Component]:
    """Analyze the mesh into labelled components with per-shell stats."""
    groups = face_components(mesh)
    components: List[Component] = []
    for idx, faces in enumerate(groups):
        faces = np.asarray(faces, dtype=np.int64)
        sub = mesh.submesh([faces], append=False, only_watertight=False)[0]
        components.append(
            Component(
                index=idx,
                label=f"Component {chr(65 + idx)}",
                faces=faces,
                triangle_count=int(len(faces)),
                vertex_count=int(len(sub.vertices)),
                volume=float(abs(sub.volume)) if np.isfinite(sub.volume) else 0.0,
                centroid=[float(v) for v in sub.vertices.mean(axis=0)],
                bounds=[[float(v) for v in sub.bounds[0]],
                        [float(v) for v in sub.bounds[1]]],
            )
        )
    return components


def min_vertex_distance(a_verts: np.ndarray, b_verts: np.ndarray) -> float:
    """Minimum Euclidean distance between two vertex clouds."""
    from scipy.spatial import cKDTree

    if len(a_verts) == 0 or len(b_verts) == 0:
        return float("inf")
    tree = cKDTree(b_verts)
    dist, _ = tree.query(a_verts, k=1)
    return float(dist.min())
