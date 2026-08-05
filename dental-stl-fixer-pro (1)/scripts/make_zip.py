"""Package the whole project into a clean zip archive.

Excludes dependencies, build output, runtime data, VCS and secrets so the
archive is a portable source snapshot.

Usage: .venv/bin/python scripts/make_zip.py [output.zip]
"""
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EXCLUDE_DIRS = {
    ".git",
    ".idea",
    ".vscode",
    ".openvscode-server",
    ".pytest_cache",
    "__pycache__",
    "data",              # api/data: runtime uploads + SQLite DB
    "dist",              # regenerable build output
    "node_modules",
    ".venv",
}
EXCLUDE_EXT = {".pyc", ".pyo"}
EXCLUDE_FILES = {".env", ".env.local", ".env.production", ".env.development"}


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1
               else ROOT / "dental-stl-fixer-pro.zip").resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    total = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for dirpath, dirnames, filenames in os.walk(ROOT):
            dirnames[:] = sorted(
                d for d in dirnames
                if d not in EXCLUDE_DIRS and not d.startswith(".git")
            )
            for fname in sorted(filenames):
                p = Path(dirpath) / fname
                rel = p.relative_to(ROOT)
                if p.resolve() == out:
                    continue
                if any(part in EXCLUDE_DIRS or part.startswith(".git")
                       for part in rel.parts):
                    continue
                if p.suffix in EXCLUDE_EXT or rel.name in EXCLUDE_FILES:
                    continue
                zf.write(p, arcname=rel)
                count += 1
                total += p.stat().st_size

    size = out.stat().st_size
    print(f"Wrote {out}")
    print(f"  files:        {count}")
    print(f"  uncompressed: {total / 1e6:.1f} MB")
    print(f"  compressed:   {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
