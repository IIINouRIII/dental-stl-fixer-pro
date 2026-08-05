"""Targeted integration tests for the HTTP API.

Uses an isolated DENTAL_FIXER_DATA directory so the developer database and
the running preview server are never touched.
"""
import os
import tempfile

os.environ["DENTAL_FIXER_DATA"] = tempfile.mkdtemp(prefix="dental_fixer_test_")

import pytest  # noqa: E402
import trimesh  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402


def _box(center, size):
    return trimesh.creation.box(extents=[size] * 3).apply_translation(center)


def _grid(n: int = 8, size: float = 1.0, gap: float = 0.44):
    """n x n grid of blocks with ``gap`` mm gaps between neighbours."""
    parts = []
    step = size + gap
    for ix in range(n):
        for iy in range(n):
            x = (ix - (n - 1) / 2.0) * step
            y = (iy - (n - 1) / 2.0) * step
            parts.append(_box([x, y, 0], size))
    return trimesh.util.concatenate(parts)


def _write_stl(tmp_path, name, mesh):
    p = tmp_path / name
    mesh.export(p)
    return p


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def stls(tmp_path_factory):
    d = tmp_path_factory.mktemp("stl")
    overlap = _write_stl(d, "overlap.stl",
                         trimesh.util.concatenate(
                             [_box([-1, 0, 0], 2.4), _box([1, 0, 0], 2.4)]))
    separated = _write_stl(d, "separated.stl",
                           trimesh.util.concatenate(
                               [_box([-3, 0, 0], 2), _box([1, 0, 0], 2)]))
    small_gap = _write_stl(d, "small_gap.stl",
                           trimesh.util.concatenate(
                               [_box([-1.025, 0, 0], 2),
                                _box([1.025, 0, 0], 2)]))
    crown_path = d / "crown_gap.stl"
    trimesh.load("samples/dental_crown_abutment_gap.stl").export(crown_path)
    return {"overlap": overlap, "separated": separated,
            "small_gap": small_gap, "crown": crown_path}


def _upload(client, path, name="case.stl"):
    with open(path, "rb") as fh:
        return client.post("/api/files",
                           files={"file": (name, fh, "model/stl")})


# ------------------------------------------------------------- health / files

def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_upload_and_analyze(client, stls):
    r = _upload(client, stls["separated"], "separated.stl")
    assert r.status_code == 200
    data = r.json()
    assert data["filename"] == "separated.stl"
    assert data["component_count"] == 2
    assert data["mesh_status"] == "Disconnected"
    assert data["min_gap"] == pytest.approx(2.0, abs=0.05)
    assert data["components"][0]["triangle_count"] > 0
    assert data["components"][0]["triangle_start"] == 0


def test_upload_rejects_invalid(client):
    r = client.post("/api/files",
                    files={"file": ("bad.stl", b"not a real stl", "model/stl")})
    assert r.status_code == 400


def test_get_unknown_file_404(client):
    assert client.get("/api/files/deadbeef").status_code == 404


# ---------------------------------------------------------------- merge

def test_merge_fuses_overlapping(client, stls):
    fid = _upload(client, stls["overlap"], "overlap.stl").json()["file_id"]
    r = client.post(f"/api/files/{fid}/merge",
                    json={"component_indices": [0, 1], "max_gap": 0.1,
                          "repair_level": "Medium", "voxel_resolution": 0.02})
    assert r.status_code == 200
    rep = r.json()
    assert rep["fused"] is True
    assert rep["component_count"] == 1
    assert rep["watertight"] is True
    assert rep["result_file_id"]
    assert rep["warnings"] == []


def test_merge_separated_warns_but_returns_result(client, stls):
    fid = _upload(client, stls["separated"], "separated.stl").json()["file_id"]
    r = client.post(f"/api/files/{fid}/merge",
                    json={"component_indices": [0, 1]})
    assert r.status_code == 200
    rep = r.json()
    assert rep["fused"] is False
    assert rep["result_file_id"]
    assert any("disconnected" in w for w in rep["warnings"])
    assert any("fusion gap" in w for w in rep["warnings"])
    # The warning is actionable: it names the measured gap and the minimum
    # setting to use on the next attempt.
    assert any("at least 2.05 mm" in w for w in rep["warnings"])


def test_merge_8x8_grid_user_scenario(client, tmp_path):
    """The user's reported case: 64 shells ~0.44 mm apart.

    At the default 0.10 mm limit the merge must warn and stay disconnected;
    at 0.50 mm it must produce a single connected, watertight shell whose
    export reports one component.
    """
    path = _write_stl(tmp_path, "grid8x8.stl", _grid(n=8, gap=0.44))
    r = _upload(client, path, "grid8x8.stl")
    assert r.status_code == 200
    data = r.json()
    assert data["component_count"] == 64
    assert data["min_gap"] == pytest.approx(0.44, abs=0.02)
    fid = data["file_id"]
    indices = list(range(64))

    r = client.post(f"/api/files/{fid}/merge",
                    json={"component_indices": indices, "max_gap": 0.1})
    assert r.status_code == 200
    rep = r.json()
    assert rep["fused"] is False
    assert rep["component_count"] == 64
    assert any("at least" in w for w in rep["warnings"])

    r = client.post(f"/api/files/{fid}/merge",
                    json={"component_indices": indices, "max_gap": 0.5})
    assert r.status_code == 200
    rep = r.json()
    assert rep["fused"] is True, rep
    assert rep["component_count"] == 1
    assert rep["watertight"] is True
    assert any("bridge" in n for n in rep["notes"])
    exported = client.get(
        f"/api/files/{rep['result_file_id']}/export?format=binary")
    assert exported.status_code == 200
    assert exported.headers["x-validation-component-count"] == "1"


def test_merge_bridges_small_gap(client, stls):
    fid = _upload(client, stls["small_gap"], "small_gap.stl").json()["file_id"]
    r = client.post(f"/api/files/{fid}/merge",
                    json={"component_indices": [0, 1], "max_gap": 0.1,
                          "repair_level": "Medium"})
    assert r.status_code == 200
    rep = r.json()
    assert rep["fused"] is True
    assert rep["component_count"] == 1
    assert rep["watertight"] is True
    assert any("bridge" in n for n in rep["notes"])
    assert rep["warnings"] == []

    # The exported result is a single connected shell.
    exported = client.get(f"/api/files/{rep['result_file_id']}/export?format=binary")
    assert exported.status_code == 200
    assert exported.headers["x-validation-component-count"] == "1"


def test_merge_fuses_defective_crown_sample(client, stls):
    """The defective crown+abutment gap sample fuses after repair+bridge."""
    path = str(stls["crown"])
    r = _upload(client, path, "crown.stl")
    assert r.status_code == 200
    data = r.json()
    assert data["component_count"] >= 2
    fid = data["file_id"]
    indices = list(range(data["component_count"]))
    r = client.post(f"/api/files/{fid}/merge",
                    json={"component_indices": indices, "max_gap": 0.5,
                          "repair_level": "High"})
    assert r.status_code == 200
    rep = r.json()
    assert rep["fused"] is True, rep
    assert rep["component_count"] == 1
    assert rep["watertight"] is True


def test_merge_bad_component_index_422(client, stls):
    fid = _upload(client, stls["overlap"], "overlap.stl").json()["file_id"]
    r = client.post(f"/api/files/{fid}/merge",
                    json={"component_indices": [99]})
    assert r.status_code == 422


# ---------------------------------------------------------------- export

def test_export_binary_and_ascii(client, stls):
    fid = _upload(client, stls["overlap"], "overlap.stl").json()["file_id"]
    rep = client.post(f"/api/files/{fid}/merge",
                      json={"component_indices": [0, 1]}).json()
    rid = rep["result_file_id"]

    b = client.get(f"/api/files/{rid}/export?format=binary")
    assert b.status_code == 200
    assert b.headers["content-type"] == "model/stl"
    assert b.headers["content-disposition"].startswith('attachment; filename="')
    assert len(b.content) == 84 + rep["triangle_count"] * 50

    a = client.get(f"/api/files/{rid}/export?format=ascii")
    assert a.status_code == 200
    assert a.content.lstrip().startswith(b"solid")


def test_export_bad_format_422(client, stls):
    fid = _upload(client, stls["overlap"], "overlap.stl").json()["file_id"]
    assert client.get(f"/api/files/{fid}/export?format=dxf").status_code == 422


# ---------------------------------------------------------------- repair

def test_repair_endpoint(client, stls):
    fid = _upload(client, stls["overlap"], "overlap.stl").json()["file_id"]
    r = client.post(f"/api/files/{fid}/repair", json={"repair_level": "Medium"})
    assert r.status_code == 200
    rep = r.json()
    assert rep["result_file_id"]
    assert rep["triangle_count"] > 0


# ------------------------------------------------------------ settings / dashboard

def test_settings_roundtrip(client):
    r = client.get("/api/settings")
    assert r.status_code == 200
    default = r.json()
    assert default["max_gap"] == pytest.approx(0.1)
    assert default["repair_level"] == "Medium"

    r = client.put("/api/settings", json={"max_gap": 0.15, "repair_level": "High"})
    assert r.status_code == 200
    assert r.json()["max_gap"] == pytest.approx(0.15)
    assert r.json()["repair_level"] == "High"

    r = client.put("/api/settings", json={"repair_level": "Turbo"})
    assert r.status_code == 422


def test_history_stats_logs(client, stls):
    _upload(client, stls["separated"], "sep.stl")
    hist = client.get("/api/history")
    assert hist.status_code == 200
    assert len(hist.json()) >= 1

    stats = client.get("/api/stats").json()
    assert stats["processed"] >= 1
    assert stats["total_bytes"] > 0

    logs = client.get("/api/logs")
    assert logs.status_code == 200
    assert any(l["operation"] == "upload" for l in logs.json())
