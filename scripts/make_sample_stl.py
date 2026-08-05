"""Generate dental-like sample STLs for testing the app.

- samples/dental_crown_abutment_gap.stl      : the "problem" case — a crown and
  an abutment separated by a ~0.3 mm gap, with flipped normals, duplicate
  faces and small holes (watertight: No, winding: inconsistent).
- samples/dental_crown_abutment_touching.stl : overlapping crown + abutment,
  clean shells — the fusion (boolean union) demo case.

Usage: .venv/bin/python scripts/make_sample_stl.py [output_dir]
"""
import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "samples"


def crown_mesh() -> trimesh.Trimesh:
    """Tooth-crown-like body: an icosphere stretched along Z."""
    crown = trimesh.creation.icosphere(subdivisions=3, radius=3.0)
    crown.apply_scale([1.0, 1.0, 1.25])
    crown.apply_translation([0, 0, 0.2])
    return crown


def abutment_mesh(z_center: float) -> trimesh.Trimesh:
    """Implant-abutment-like stump (closed cylinder)."""
    ab = trimesh.creation.cylinder(radius=1.1, height=2.6, sections=48)
    ab.apply_translation([0, 0, z_center])
    return ab


def add_defects(mesh: trimesh.Trimesh, rng: np.random.Generator,
                flips: int = 48, dups: int = 5, holes: int = 6) -> trimesh.Trimesh:
    """Inject realistic defects: flipped winding, duplicate faces, small holes."""
    faces = mesh.faces.copy()
    n = len(faces)

    # 1. Flipped winding on a chunk of faces.
    flip = rng.choice(n, size=min(flips, n), replace=False)
    faces[flip] = faces[flip][:, ::-1]

    # 2. Small holes: remove a few faces.
    remove = rng.choice(n, size=min(holes, n), replace=False)
    faces = faces[np.setdiff1d(np.arange(n), remove)]

    # 3. Duplicate faces sharing vertices (stay in the same component).
    dup = rng.choice(len(faces), size=min(dups, len(faces)), replace=False)
    faces = np.vstack([faces, faces[dup]])

    return trimesh.Trimesh(vertices=mesh.vertices.copy(), faces=faces,
                           process=False)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)

    # ---- Case 1: crown + abutment with a 0.3 mm gap and defects ----
    crown = crown_mesh()
    abutment = abutment_mesh(z_center=-4.55)  # top at z=-3.25 -> ~0.3 mm below crown bottom
    crown_broken = add_defects(crown, rng)
    gap_case = trimesh.util.concatenate([crown_broken, abutment])
    gap_case.export(OUT / "dental_crown_abutment_gap.stl")

    # ---- Case 2: overlapping crown + abutment, clean (fusion demo) ----
    crown2 = crown_mesh()
    abutment2 = abutment_mesh(z_center=-2.2)  # penetrates the crown interior
    touch_case = trimesh.util.concatenate([crown2, abutment2])
    touch_case.export(OUT / "dental_crown_abutment_touching.stl")

    print(f"Sample STLs written to {OUT}")
    for name in ("dental_crown_abutment_gap.stl", "dental_crown_abutment_touching.stl"):
        print(" ", name, (OUT / name).stat().st_size, "bytes")


if __name__ == "__main__":
    main()
