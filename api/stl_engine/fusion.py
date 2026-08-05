"""Smart fusion: boolean union of selected shells.

Method A (Mesh Union) is implemented for touching/intersecting components.
Gap bridging between separated shells (Dental Gap Fusion) is intentionally
not part of this build; a clear warning is returned instead.
"""
from typing import List, Tuple

import trimesh

from .components import get_components


def fuse_meshes(meshes: List[trimesh.Trimesh]) -> Tuple[trimesh.Trimesh, bool, List[str]]:
    """Union a list of shells into a single mesh.

    Returns (result_mesh, fused, warnings). ``fused`` is True only when the
    result is a single connected body.
    """
    warnings: List[str] = []
    if not meshes:
        raise ValueError("no meshes to fuse")

    if len(meshes) == 1:
        result = meshes[0].copy()
    else:
        try:
            result = trimesh.boolean.union(meshes)
        except Exception as exc:
            warnings.append(
                f"Boolean union could not be applied ({exc}); shells were "
                "combined into one STL without being fused."
            )
            result = trimesh.util.concatenate(meshes)

    # Did the union actually create one connected body?
    bodies = len(get_components(result))
    fused = bodies == 1
    if not fused:
        warnings.append(
            f"Components remain disconnected ({bodies} separate shells). "
            "Gap fusion (bridging small gaps) is not available in this build. "
            "The export will keep them as one STL with separate shells — "
            "verify the gap distance and dental-safe mode before use."
        )
    return result, fused, warnings
