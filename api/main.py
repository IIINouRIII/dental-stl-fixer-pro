"""Dental STL Fixer Pro — FastAPI backend.

Serves the JSON API under /api and the built React frontend from dist/.
Local-first: files are kept only for the active session.
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .database import init_db
from .routes import files, history, settings


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Dental STL Fixer Pro",
    version="1.0.0",
    description="STL repair and fusion tool for dental laboratories.",
    lifespan=lifespan,
)

# Same-origin deployment; permissive CORS only helps local dev setups.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(files.router)
app.include_router(history.router)
app.include_router(settings.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "dental-stl-fixer-pro"}


@app.get("/download/project.zip", include_in_schema=False)
def download_project_zip():
    """Convenience: download the project source archive.

    Builds the zip on demand if it isn't there yet (and writes it next to
    the app so subsequent calls are instant).
    """
    from fastapi import HTTPException

    import scripts.make_zip as make_zip_module  # type: ignore

    archive = config.ROOT_DIR / "dental-stl-fixer-pro.zip"
    if not archive.exists():
        make_zip_module.main()  # builds in place
    if not archive.exists():
        raise HTTPException(status_code=500, detail="could not build archive")
    return FileResponse(
        str(archive),
        media_type="application/zip",
        headers={
            "Content-Disposition":
                'attachment; filename="dental-stl-fixer-pro.zip"'
        },
    )


# ---- Static frontend (built with Vite) ----
_DIST = config.DIST_DIR
if _DIST.exists():
    _assets = _DIST / "assets"
    if _assets.exists():
        app.mount("/assets", StaticFiles(directory=str(_assets)),
                  name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        candidate = _DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(
            str(_DIST / "index.html"),
            media_type="text/html",
        )


@app.exception_handler(ValueError)
async def value_error_handler(_request, exc: ValueError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})
