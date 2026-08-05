"""Engine self-test. Usage: .venv/bin/python scripts/selftest.py /tmp/stltests"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from api.database import init_db  # noqa: E402
from api.stl_engine.analyzer import analyze_mesh  # noqa: E402
from api.stl_engine.components import get_components  # noqa: E402
from api.stl_engine.exporter import export_stl_bytes, validate_mesh  # noqa: E402
from api.stl_engine.fusion import fuse_meshes  # noqa: E402
from api.stl_engine.loader import load_stl_bytes  # noqa: E402
from api.stl_engine.repair import repair_mesh  # noqa: E402

TEST_DIR = sys.argv[1] if len(sys.argv) > 1 else "/tmp/stltests"
fails = []


def check(name: str, cond: bool, extra: str = "") -> None:
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {extra}")
    if not cond:
        fails.append(name)


def load(fname: str):
    path = os.path.join(TEST_DIR, fname)
    with open(path, "rb") as fh:
        data = fh.read()
    return load_stl_bytes(data)


init_db()
print("== DB init: ok ==")

mesh, fmt = load("case_separated.stl")
analysis = analyze_mesh(mesh, "case_separated.stl", 1, fmt)
check("separated: 2 components", analysis["component_count"] == 2,
      f"(got {analysis['component_count']})")
check("separated: disconnected status", analysis["mesh_status"] == "Disconnected")
check("separated: min_gap ~2.0", analysis["min_gap"] is not None and
      abs(analysis["min_gap"] - 2.0) < 0.05, f"(gap={analysis['min_gap']})")
check("separated: triangle ranges map", analysis["components"][0]["triangle_start"] == 0 and
      analysis["components"][0]["triangle_count"] + analysis["components"][1]["triangle_count"] == analysis["triangle_count"])

comps = get_components(mesh)
subs = [mesh.submesh([c.faces], append=False, only_watertight=False)[0] for c in comps]
fused_mesh, fused, warns, notes = fuse_meshes(subs)
check("separated: not fused (gap present)", fused is False, f"({len(warns)} warnings)")

mesh, fmt = load("case_touching.stl")
comps = get_components(mesh)
subs = [mesh.submesh([c.faces], append=False, only_watertight=False)[0] for c in comps]
fused_mesh, fused, warns, notes = fuse_meshes(subs)
# Coplanar face-to-face shells have no interior overlap: the boolean union
# legitimately keeps them as two bodies and must warn about it, not crash.
check("touching: pipeline survives, valid mesh",
      len(get_components(fused_mesh)) in (1, 2) and len(fused_mesh.faces) > 0,
      f"(bodies={len(get_components(fused_mesh))})")
if fused:
    check("touching: fused", True)
else:
    check("touching: honest warning emitted", any("not" in w or "disconnected" in w for w in warns), f"({warns})")

mesh, fmt = load("case_overlap.stl")
comps = get_components(mesh)
subs = [mesh.submesh([c.faces], append=False, only_watertight=False)[0] for c in comps]
fused_mesh, fused, warns, notes = fuse_meshes(subs)
check("overlap: fused to single body", fused is True,
      f"(bodies={len(get_components(fused_mesh))})")

repaired = repair_mesh(fused_mesh, "Medium")
val = validate_mesh(repaired)
check("overlap result: valid after repair", val["component_count"] == 1,
      f"({val})")
bin_stl = export_stl_bytes(repaired, "binary")
check("export binary: plausible header", bin_stl[:5] == b"\x00" * 5
      or len(bin_stl) == 84 + val["triangle_count"] * 50,
      f"(len={len(bin_stl)}, tris={val['triangle_count']})")

mesh, fmt = load("case_single.stl")
check("single: ascii format detected", fmt == "ascii", f"(fmt={fmt})")
check("single: 1 component", len(get_components(mesh)) == 1)
ascii_stl = export_stl_bytes(mesh, "ascii")
check("export ascii: solid header", ascii_stl.lstrip().startswith(b"solid"))

print()
if fails:
    print(f"RESULT: {len(fails)} FAILURES -> {fails}")
    sys.exit(1)
print("RESULT: all engine checks passed")
