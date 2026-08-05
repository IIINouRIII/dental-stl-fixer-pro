"""Targeted unit tests for the STL processing engine."""
import numpy as np
import pytest
import trimesh

from api.stl_engine.analyzer import analyze_mesh
from api.stl_engine.components import get_components, min_vertex_distance
from api.stl_engine.exporter import export_stl_bytes, validate_mesh
from api.stl_engine.fusion import fuse_meshes
from api.stl_engine.loader import StlLoadError, detect_format, load_stl_bytes
from api.stl_engine.repair import repair_mesh


def _box(center, size):
    return trimesh.creation.box(extents=[size] * 3).apply_translation(center)


def _separated():
    """Two shells with a 2 mm gap along X."""
    return trimesh.util.concatenate([_box([-3, 0, 0], 2), _box([1, 0, 0], 2)])


def _overlap():
    """Two overlapping shells."""
    return trimesh.util.concatenate([_box([-1, 0, 0], 2.4), _box([1, 0, 0], 2.4)])


def _small_gap():
    """Two shells with a 0.05 mm gap along X (bridgeable)."""
    return trimesh.util.concatenate(
        [_box([-1.025, 0, 0], 2), _box([1.025, 0, 0], 2)])


def _grid(n: int = 4, size: float = 1.0, gap: float = 0.05):
    """n x n grid of blocks with tiny gaps between neighbours."""
    parts = []
    step = size + gap
    for ix in range(n):
        for iy in range(n):
            x = (ix - (n - 1) / 2.0) * step
            y = (iy - (n - 1) / 2.0) * step
            parts.append(_box([x, y, 0], size))
    return trimesh.util.concatenate(parts)


def _subs(mesh):
    return [
        mesh.submesh([c.faces], append=False, only_watertight=False)[0]
        for c in get_components(mesh)
    ]


# ---------------------------------------------------------------- loader

def test_load_binary_and_ascii(tmp_path):
    m = _box([0, 0, 0], 2)
    bin_path = tmp_path / "b.stl"
    ascii_path = tmp_path / "a.stl"
    m.export(bin_path)
    m.export(ascii_path, file_type="stl_ascii")

    bmesh, bfmt = load_stl_bytes(bin_path.read_bytes())
    amesh, afmt = load_stl_bytes(ascii_path.read_bytes())
    assert bfmt == "binary"
    assert afmt == "ascii"
    assert len(bmesh.faces) == len(amesh.faces) == 12


def test_detect_format():
    assert detect_format(b"solid foo\nfacet normal 0 0 1\nouter loop\n") == "ascii"
    assert detect_format(b"\x00" * 100) == "binary"


def test_invalid_stl_rejected():
    with pytest.raises(StlLoadError):
        load_stl_bytes(b"this is not an stl file at all")
    with pytest.raises(StlLoadError):
        load_stl_bytes(b"")


# ------------------------------------------------- components / analyzer

def test_component_detection_and_ranges():
    mesh = _separated()
    comps = get_components(mesh)
    assert len(comps) == 2
    assert comps[0].triangle_count + comps[1].triangle_count == len(mesh.faces)
    assert min(c.faces.min() for c in comps) == 0


def test_analyzer_gap_and_status():
    analysis = analyze_mesh(_separated(), "x.stl", 1, "binary")
    assert analysis["component_count"] == 2
    assert analysis["mesh_status"] == "Disconnected"
    assert analysis["min_gap"] is not None
    assert abs(analysis["min_gap"] - 2.0) < 0.05
    assert analysis["distances"][0]["distance"] == pytest.approx(2.0, abs=0.05)


def test_analyzer_connected_mesh():
    analysis = analyze_mesh(_box([0, 0, 0], 2), "b.stl", 1, "binary")
    assert analysis["component_count"] == 1
    assert analysis["mesh_status"] == "Connected"
    assert analysis["watertight"] is True


def test_min_vertex_distance():
    a = np.array([[0.0, 0, 0]])
    b = np.array([[1.0, 0, 0]])
    assert min_vertex_distance(a, b) == pytest.approx(1.0)


# ----------------------------------------------------------------- fusion

def test_union_fuses_overlapping_shells():
    mesh = _overlap()
    result, fused, warns, notes = fuse_meshes(_subs(mesh))
    assert fused is True
    assert len(get_components(result)) == 1
    assert warns == []


def test_union_of_separated_shells_warns():
    mesh = _separated()
    result, fused, warns, notes = fuse_meshes(_subs(mesh))
    assert fused is False
    assert len(get_components(result)) == 2
    assert any("disconnected" in w for w in warns)


def test_gap_fusion_bridges_small_gap():
    mesh = _small_gap()
    result, fused, warns, notes = fuse_meshes(_subs(mesh), max_gap=0.1)
    assert fused is True
    assert len(get_components(result)) == 1
    assert result.is_watertight
    assert warns == []
    assert any("bridge" in n for n in notes)


def test_gap_fusion_respects_max_gap():
    mesh = _separated()  # 2 mm gap, limit 0.1 mm
    result, fused, warns, notes = fuse_meshes(_subs(mesh), max_gap=0.1)
    assert fused is False
    assert len(get_components(result)) == 2
    assert any("disconnected" in w for w in warns)
    assert any("fusion gap" in w for w in warns)
    # The warning suggests a concrete minimum setting for the next attempt.
    assert any("at least 2.05 mm" in w for w in warns)


def test_gap_fusion_disabled_when_max_gap_zero():
    mesh = _small_gap()
    result, fused, warns, notes = fuse_meshes(_subs(mesh), max_gap=0.0)
    assert fused is False
    assert len(get_components(result)) == 2


def test_gap_fusion_connects_grid():
    mesh = _grid(n=4)  # 16 blocks, 0.05 mm gaps
    result, fused, warns, notes = fuse_meshes(_subs(mesh), max_gap=0.1)
    assert fused is True
    assert len(get_components(result)) == 1
    assert result.is_watertight
    assert any("bridge" in n for n in notes)


def test_gap_fusion_8x8_grid_larger_gap_needs_bigger_limit():
    """The user's 8x8 case: 64 shells with ~0.44 mm gaps.

    With the default 0.10 mm limit the shells must stay disconnected and the
    warning must name the required setting; at 0.5 mm they must fuse into one
    watertight body (112 bridges in the real file).
    """
    mesh = _grid(n=8, gap=0.44)  # 64 blocks, 0.44 mm gaps
    subs = _subs(mesh)
    assert len(subs) == 64

    result, fused, warns, notes = fuse_meshes(subs, max_gap=0.1)
    assert fused is False
    assert len(get_components(result)) == 64
    assert any("disconnected" in w for w in warns)
    # The warning must be actionable: it names the measured gap and the
    # required setting instead of saying fusion is "unavailable".
    assert any("at least" in w and "0.44" in w for w in warns)

    result, fused, warns, notes = fuse_meshes(subs, max_gap=0.5)
    assert fused is True
    assert len(get_components(result)) == 1
    assert result.is_watertight
    # The result must never claim shells remain disconnected.
    assert not any("disconnected" in w for w in warns)
    assert any("bridge" in n for n in notes)

    # The user's exact complaint: the exported file must be ONE connected
    # shell too (boolean slivers hidden by duplicated seam vertices would
    # otherwise split the export into many pieces).
    from io import BytesIO
    from api.stl_engine.loader import load_stl_bytes
    data = export_stl_bytes(result, "binary")
    reloaded, _fmt = load_stl_bytes(data)
    assert len(get_components(reloaded)) == 1
    assert reloaded.is_watertight


def test_gap_fusion_drops_degenerate_shells():
    mesh = _small_gap()
    junk = trimesh.Trimesh(vertices=[[0.0, 0, 0], [0.1, 0, 0], [0, 0.1, 0]],
                           faces=[[0, 1, 2]])
    result, fused, warns, notes = fuse_meshes([*_subs(mesh), junk], max_gap=0.1)
    assert fused is True
    assert any("degenerate" in w for w in warns)


def test_fuse_single_mesh_is_noop():
    mesh = _box([0, 0, 0], 2)
    result, fused, warns, notes = fuse_meshes(_subs(mesh))
    assert fused is True
    assert len(result.faces) == 12


# ----------------------------------------------------------------- repair

def test_repair_removes_duplicates_and_fixes_winding():
    mesh = _box([0, 0, 0], 2)
    duplicated = trimesh.util.concatenate([mesh, mesh])  # every face twice
    faces = duplicated.faces.copy()
    half = len(faces) // 2
    faces[:half] = faces[:half][:, ::-1]  # flip winding on half
    broken = trimesh.Trimesh(vertices=duplicated.vertices.copy(), faces=faces)
    repaired = repair_mesh(broken, "High")
    assert len(repaired.faces) > 0
    assert repaired.is_winding_consistent
    assert len(repaired.faces) <= len(broken.faces)


def test_repair_smoke_all_levels():
    mesh = _box([0, 0, 0], 2)
    for level in ("Low", "Medium", "High"):
        repaired = repair_mesh(mesh, level)
        assert len(repaired.faces) > 0
        export_stl_bytes(repaired, "binary")
        export_stl_bytes(repaired, "ascii")


# ------------------------------------------------------- exporter / validation

def test_export_binary_length():
    mesh = _box([0, 0, 0], 2)
    b = export_stl_bytes(mesh, "binary")
    assert len(b) == 84 + 12 * 50  # 84-byte header + 50 bytes per triangle


def test_export_ascii_header():
    mesh = _box([0, 0, 0], 2)
    a = export_stl_bytes(mesh, "ascii")
    assert a.lstrip().startswith(b"solid")


def test_validate_mesh_report():
    rep = validate_mesh(_box([0, 0, 0], 2))
    assert rep["component_count"] == 1
    assert rep["watertight"] is True
    assert rep["triangle_count"] == 12
