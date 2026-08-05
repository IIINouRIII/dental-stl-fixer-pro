"""Generate small test STLs to exercise the full pipeline.

- case_separated.stl   : two shells 2 mm apart (2 components, not fused)
- case_touching.stl    : two shells sharing a face (fuse -> single body)
- case_overlap.stl     : two overlapping boxes (fuse -> single body)
- case_single.stl      : one shell, ASCII format
"""
import os
import sys

import numpy as np
import trimesh

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/stltests"
os.makedirs(OUT, exist_ok=True)


def box(center, size):
    return trimesh.creation.box(extents=[size] * 3).apply_translation(center)


def main() -> None:
    # 1. Two boxes separated by a 2 mm gap along X.
    a = box([-3, 0, 0], 2)
    b = box([1, 0, 0], 2)
    separated = trimesh.util.concatenate([a, b])
    separated.export(os.path.join(OUT, "case_separated.stl"))
    print(f"case_separated.stl: {len(separated.faces)} faces, "
          f"components={len(trimesh.graph.connected_components(separated.face_adjacency, nodes=np.arange(len(separated.faces))))}")

    # 2. Two boxes touching face-to-face (share a plane, no gap).
    a = box([-2, 0, 0], 2)
    b = box([2, 0, 0], 2)
    touching = trimesh.util.concatenate([a, b])
    touching.export(os.path.join(OUT, "case_touching.stl"))

    # 3. Two overlapping boxes.
    a = box([-1, 0, 0], 2.4)
    b = box([1, 0, 0], 2.4)
    overlap = trimesh.util.concatenate([a, b])
    overlap.export(os.path.join(OUT, "case_overlap.stl"))

    # 4. Single box as ASCII.
    single = box([0, 0, 0], 2)
    single.export(os.path.join(OUT, "case_single.stl"), file_type="stl_ascii")
    print("test STLs written to", OUT)


if __name__ == "__main__":
    main()
