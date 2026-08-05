"""End-to-end check of dental gap fusion on a real multi-shell STL.

Usage: .venv/bin/python scripts/e2e_gap_fusion.py [path/to/file.stl] [max_gap]

Defaults to the user's 8x8 grid upload if present. Runs upload -> merge ->
export through the real HTTP API (isolated data dir) and prints whether the
exported result is a single connected shell.
"""
import os
import sys
import tempfile
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["DENTAL_FIXER_DATA"] = tempfile.mkdtemp(prefix="e2e_gap_fusion_")

from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402

DEFAULT_SRC = ROOT / "api" / "data" / "uploads" / \
    "36d9cb8e22564058b4e08fe349bc88de.stl"


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SRC
    max_gap = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
    if not src.exists():
        print(f"input not found: {src}")
        sys.exit(2)

    with TestClient(app) as c:
        with open(src, "rb") as fh:
            t0 = time.time()
            r = c.post("/api/files",
                       files={"file": (src.name, fh, "model/stl")})
            assert r.status_code == 200, r.text
            a = r.json()
            print(f"upload/analyze: {time.time() - t0:.1f}s  "
                  f"components={a['component_count']}  "
                  f"min_gap={a['min_gap']} mm")

        indices = list(range(a["component_count"]))
        t0 = time.time()
        r = c.post(f"/api/files/{a['file_id']}/merge",
                   json={"component_indices": indices, "max_gap": max_gap})
        assert r.status_code == 200, r.text
        rep = r.json()
        print(f"merge (max_gap={max_gap}): {time.time() - t0:.1f}s  "
              f"fused={rep['fused']}  shells={rep['component_count']}  "
              f"watertight={rep['watertight']}  tris={rep['triangle_count']}")
        for n in rep["notes"]:
            print("  note:", n)
        for w in rep["warnings"]:
            print("  warning:", w)

        ex = c.get(f"/api/files/{rep['result_file_id']}/export?format=binary")
        assert ex.status_code == 200, ex.text
        print(f"export: {len(ex.content)} bytes  "
              f"exported-shells={ex.headers.get('x-validation-component-count')}")

        ok = rep["fused"] and rep["component_count"] == 1 and \
            ex.headers.get("x-validation-component-count") == "1"
        print("RESULT:", "PASS — single connected shell" if ok
              else "FAIL — still disconnected")
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
