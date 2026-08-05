"""Smart fusion: boolean union plus dental gap fusion.

Method A (Mesh Union) handles touching/intersecting shells.

Method B (Dental Gap Fusion) connects shells separated by a small gap:
for every pair of shells closer than ``max_gap`` (mm) a small capsule is
welded between their closest vertices, then everything is boolean-unioned
into one body. Bridging only adds material inside the gap region — shell
anatomy, margins and occlusal surfaces are never moved or reshaped.
"""
import math
from typing import List, Tuple

import numpy as np
import trimesh
from scipy.spatial import cKDTree

from .components import get_components, pairwise_min_distances

# Capsule latitude/longitude counts for bridge geometry (small features).
_BRIDGE_COUNT = (16, 32)
# Minimum bridge radius (mm) — large enough for a robust boolean merge.
_MIN_BRIDGE_RADIUS = 0.04# A shell with fewer triangles than this is degenerate junk, not a part.
_MIN_SHELL_FACES = 4
# Fragments smaller than this fraction of the whole mesh are boolean
# slivers, not dental parts, and are dropped after the union.
_MIN_FRAGMENT_FRACTION = 0.0002


def _clean_union_result(mesh: trimesh.Trimesh) -> Tuple[trimesh.Trimesh, int]:
    """Merge duplicated seam vertices and drop tiny boolean slivers.

    Boolean-union output can carry duplicated vertices along seams — the
    in-memory adjacency then hides loose fragments, so the exported STL can
    silently contain a few tiny open slivers near grazing contacts. Merging
    the duplicate vertices reveals the real topology; fragments far too
    small to be a dental part are then removed so the result exports as one
    honest connected shell. Returns (cleaned_mesh, dropped_fragments).
    """
    result = mesh.copy()
    try:
        result.merge_vertices()
    except Exception:
        pass
    comps = get_components(result)
    if len(comps) <= 1:
        return result, 0
    total = len(result.faces)
    threshold = max(_MIN_SHELL_FACES, int(total * _MIN_FRAGMENT_FRACTION))
    keep = [c for c in comps if c.triangle_count >= threshold]
    dropped = len(comps) - len(keep)
    if dropped == 0:
        return result, 0
    if not keep:
        keep = comps[:1]
        dropped = len(comps) - 1
    faces = np.concatenate([c.faces for c in keep])
    return result.submesh([faces], append=True), dropped


def _make_bridge(pa: np.ndarray, pb: np.ndarray) -> trimesh.Trimesh:
    """Capsule welded between two surface points (balls at both ends).

    The capsule axis runs from ``pa`` to ``pb`` and the hemisphere ends are
    embedded ``radius`` past each point, so the bridge is guaranteed to
    overlap the interior of both shells and merge cleanly in the boolean
    union. When the points coincide a small ball is used instead.
    """
    gap = float(np.linalg.norm(pb - pa))
    radius = max(gap * 0.5, _MIN_BRIDGE_RADIUS)
    if gap <= 1e-9:
        ball = trimesh.creation.icosphere(subdivisions=2, radius=radius)
        ball.apply_translation(pa)
        return ball

    embed = radius
    height = gap + 2.0 * embed
    capsule = trimesh.creation.capsule(height=height, radius=radius,
                                       count=_BRIDGE_COUNT)
    direction = (pb - pa) / gap
    rotation = trimesh.geometry.align_vectors([0.0, 0.0, 1.0], direction)
    transform = np.eye(4)
    transform[:3, :3] = rotation[:3, :3]
    transform[:3, 3] = (pa + pb) / 2.0 - direction * (height / 2.0)
    capsule.apply_transform(transform)
    return capsule


def _bridge_pairs(mesh: trimesh.Trimesh, comps: list,
                  max_gap: float) -> List[Tuple[float, np.ndarray, np.ndarray]]:
    """Closest vertex pair for every shell pair closer than ``max_gap``."""
    n = len(comps)
    unique = [np.unique(mesh.faces[c.faces].reshape(-1)) for c in comps]
    verts = [np.ascontiguousarray(mesh.vertices[u]) for u in unique]
    trees = [cKDTree(v) for v in verts]

    pairs: List[Tuple[float, np.ndarray, np.ndarray]] = []
    for i, j, dist in pairwise_min_distances(mesh, comps, limit=max_gap):
        if dist > max_gap:
            continue
        d, idx = trees[j].query(verts[i], k=1)
        k = int(d.argmin())
        pairs.append((float(d[k]), verts[i][k], verts[j][idx[k]]))
    return pairs


def _gap_fuse(mesh: trimesh.Trimesh, max_gap: float,
              max_passes: int = 4) -> Tuple[trimesh.Trimesh, int]:
    """Bridge all shell gaps up to ``max_gap``; returns (mesh, bridges_added)."""
    added = 0
    for _ in range(max_passes):
        comps = get_components(mesh)
        if len(comps) <= 1:
            break
        pairs = _bridge_pairs(mesh, comps, max_gap)
        if not pairs:
            break
        bridges = [_make_bridge(pa, pb) for _, pa, pb in pairs]
        try:
            mesh = trimesh.boolean.union([mesh, *bridges])
            added += len(bridges)
        except Exception:
            # Leave whatever survived; the caller warns about the outcome.
            break
    return mesh, added


def _min_remaining_gap(mesh: trimesh.Trimesh) -> float:
    """Closest vertex distance between shells of a disconnected mesh."""
    comps = get_components(mesh)
    if len(comps) < 2:
        return 0.0
    gaps = [d for _, _, d in pairwise_min_distances(mesh, comps)]
    return min(gaps) if gaps else 0.0


def fuse_meshes(meshes: List[trimesh.Trimesh],
                max_gap: float = 0.10) -> Tuple[trimesh.Trimesh, bool,
                                                List[str], List[str]]:
    """Fuse shells into a single connected body.

    Parameters
    ----------
    meshes : list of trimesh.Trimesh
        Shells to fuse (typically the selected components).
    max_gap : float, optional
        Maximum gap (mm) between shells that dental gap fusion may bridge.

    Returns
    -------
    (result, fused, warnings, notes)
        ``fused`` is True only when the result is a single connected body.
        ``warnings`` flag problems; ``notes`` carry informational messages
        such as how many fusion bridges were added.
    """
    warnings: List[str] = []
    notes: List[str] = []
    if not meshes:
        raise ValueError("no meshes to fuse")

    if len(meshes) == 1:
        return meshes[0].copy(), True, warnings, notes

    usable = [m for m in meshes if len(m.faces) >= _MIN_SHELL_FACES]
    if len(usable) < len(meshes):
        warnings.append(
            f"{len(meshes) - len(usable)} degenerate shell(s) with fewer "
            f"than {_MIN_SHELL_FACES} triangles were dropped before fusion."
        )
    if not usable:
        raise ValueError("no valid shells to fuse")

    # Method A: boolean union of touching/overlapping shells.
    try:
        result = trimesh.boolean.union(usable)
    except Exception as exc:
        warnings.append(
            f"Boolean union could not be applied ({exc}); shells were "
            "combined into one STL without being fused."
        )
        result = trimesh.util.concatenate(usable)

    # Method B: dental gap fusion for shells separated by small gaps.
    if max_gap > 0 and len(get_components(result)) > 1:
        bridged, bridges_added = _gap_fuse(result, max_gap)
        if bridges_added > 0:
            notes.append(
                f"{bridges_added} fusion bridge(s) added to connect shells "
                f"across gaps up to {max_gap:.2f} mm."
            )
        result = bridged

    # The boolean engine can leave duplicated seam vertices and tiny open
    # slivers near grazing contacts. Clean those so the exported STL is one
    # honest connected shell — only fragments far smaller than any real
    # dental part are ever removed.
    result, dropped_fragments = _clean_union_result(result)
    if dropped_fragments > 0:
        warnings.append(
            f"{dropped_fragments} tiny fragment(s) left over from the "
            "boolean engine were removed so the result exports as a single "
            "shell."
        )

    bodies = len(get_components(result))
    fused = bodies == 1
    if not fused:
        gap = _min_remaining_gap(result)
        # Round the required limit up to the next 0.05 mm step plus a small
        # margin, so the suggested setting is comfortably above the measured
        # gap (float noise can make the exact gap value miss by a hair).
        suggested = math.ceil(gap * 20) / 20 + 0.05
        warnings.append(
            f"Components remain disconnected ({bodies} separate shells). "
            f"The closest remaining gap between shells is about {gap:.2f} mm, "
            f"which exceeds the maximum fusion gap of {max_gap:.2f} mm. "
            f"Raise the maximum fusion gap to at least {suggested:.2f} mm "
            f"(≥ {gap:.2f} mm) in the settings and retry to connect all "
            f"{bodies} shells."
        )
    return result, fused, warnings, notes
