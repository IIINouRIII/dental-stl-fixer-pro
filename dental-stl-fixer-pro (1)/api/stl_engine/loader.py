"""STL loading and format detection (binary + ASCII)."""
from pathlib import Path
from typing import Tuple

import trimesh

from .. import config


class StlLoadError(Exception):
    pass


def detect_format(data: bytes) -> str:
    """Heuristic binary vs ASCII STL detection."""
    head = data[:256]
    if head.lstrip().startswith(b"solid"):
        # ASCII STLs have "facet normal" within the first KBs.
        if b"facet" in data[:2048] or b"outer loop" in data[:2048]:
            return "ascii"
    return "binary"


def validate_stl_bytes(data: bytes) -> None:
    if not data:
        raise StlLoadError("empty file")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise StlLoadError("file exceeds the 512 MB safety limit")
    # Minimal sanity: binary STL must be at least an 84 byte header + 1 triangle.
    fmt = detect_format(data)
    if fmt == "binary" and len(data) < 84:
        raise StlLoadError("file is too small to be a binary STL")
    if fmt == "ascii" and b"solid" not in data[:1024]:
        raise StlLoadError("file does not look like an ASCII STL")


def load_stl_path(path: Path) -> Tuple[trimesh.Trimesh, str]:
    """Load an STL from disk. Returns (mesh, format)."""
    data = path.read_bytes()
    return load_stl_bytes(data)


def load_stl_bytes(data: bytes) -> Tuple[trimesh.Trimesh, str]:
    """Load an STL from raw bytes. Returns (mesh, format)."""
    validate_stl_bytes(data)
    fmt = detect_format(data)
    try:
        mesh = trimesh.load(trimesh.util.wrap_as_stream(data), file_type="stl",
                            force="mesh")
    except Exception as exc:  # pragma: no cover - defensive
        raise StlLoadError(f"could not parse STL: {exc}") from exc
    if mesh is None or len(mesh.faces) == 0:
        raise StlLoadError("STL contains no triangles")
    return mesh, fmt
