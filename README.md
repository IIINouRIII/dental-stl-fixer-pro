# Dental STL Fixer Pro

Professional STL analysis, repair and fusion tool for dental laboratories.
A single STL can hide multiple disconnected bodies — a crown and its abutment
in one file. This tool detects every shell, lets you fuse and repair them
safely (dental-safe: topology repair only, anatomy is never smoothed), and
exports one clean, CAD-ready mesh.

**Pipeline:** Upload STL → Analyze → 3D inspect → Fuse (boolean union) →
Repair → Validate → Export (binary or ASCII STL).

## Tech stack

- **Frontend:** React + Vite + TypeScript + Tailwind CSS + Three.js
- **Backend:** Python + FastAPI + SQLAlchemy + Pydantic
- **Mesh engine:** trimesh (load/analyze/export), manifold3d (boolean union),
  pymeshfix (small-hole repair), numpy/scipy
- **Database:** SQLite (history, stats, settings, logs)
- **Deployment:** single container — FastAPI serves the built frontend
  (`Dockerfile` / `render.yaml` for Render; Freebuff-managed hosting installs
  `api/requirements.txt` itself)

## Project layout

```
api/                 FastAPI backend
  stl_engine/        loader, analyzer, components, fusion, repair, exporter
  routes/            files (upload/merge/repair/export), history, settings
  main.py            app entrypoint (API + static frontend)
src/                 React frontend (Three.js viewer, panels, views)
scripts/             preview launcher, test-STL generator, self-test, zip packager
tests/               pytest suite (engine unit + API integration)
```

## Run locally

```bash
npm install
npm run build

python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```

Open http://localhost:8000.

## Tests

```bash
npm test                  # pytest suite (engine + API, isolated data dir)
npm run typecheck         # TypeScript
npm run build             # production frontend build
.venv/bin/python scripts/selftest.py /tmp/stltests
```

## Privacy

Local-first by design: uploaded STLs are processed in the workspace, kept only
for the session and never sent to any external service. History and settings
live in a local SQLite database.
