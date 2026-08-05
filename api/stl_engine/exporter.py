"""STL export (binary / ASCII) with validation-aware reporting."""
import trimesh

from .components import get_components


def export_stl_bytes(mesh: trimesh.Trimesh, fmt: str = "binary") -> bytes:
    if fmt not in ("binary", "ascii"):
        fmt = "binary"
    if fmt == "binary":
        return trimesh.exchange.stl.export_stl(mesh)
    return trimesh.exchange.stl.export_stl_ascii(mesh).encode("ascii")


def validate_mesh(mesh: trimesh.Trimesh) -> dict:
    """Pre-export validation: single body, watertightness, winding."""
    components = get_components(mesh)
    return {
        "component_count": len(components),
        "watertight": bool(mesh.is_watertight),
        "winding_consistent": bool(mesh.is_winding_consistent)
        if len(mesh.faces)
        else False,
        "triangle_count": int(len(mesh.faces)),
        "vertex_count": int(len(mesh.vertices)),
    }
