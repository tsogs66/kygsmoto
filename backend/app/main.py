from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine, ensure_sqlite_columns
from app.services.seed import seed_if_empty

Base.metadata.create_all(bind=engine)
ensure_sqlite_columns()


@asynccontextmanager
async def lifespan(_: FastAPI):
    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()
    yield


app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.app_name, "version": settings.app_version}


STATIC_DIR = Path(__file__).resolve().parents[1] / "static"

# How long the front door may hold on to each kind of file.
#
# The shop runs behind Cloudflare, which caches at its edge. With no
# Cache-Control from here it guesses, and it guessed four hours — long enough
# that a deploy kept serving the previous favicon, icons and, worst of all,
# the previous service worker, which hands the old app to anyone who has it
# installed. A hard refresh cannot clear that, because it is not on the
# user's machine.
#
# Two classes, and the split is the filename:
#
#   Vite fingerprints everything under /assets (index-B07A6192.js), so those
#   names change whenever the bytes do and may be kept forever.
#
#   Everything else — index.html, sw.js, the manifest, the icons, the fonts —
#   keeps one name across every build, so it must be revalidated. "no-cache"
#   does not mean "do not store": the file is still cached, the cache just
#   asks before reusing it and usually gets a cheap 304. For a shop-sized app
#   that is the right trade, and it ends a whole class of stale-deploy bug.
IMMUTABLE = "public, max-age=31536000, immutable"
REVALIDATE = "no-cache"


class FingerprintedAssets(StaticFiles):
    """Static files whose names already carry their version."""

    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = IMMUTABLE
        return response


class AppFiles(StaticFiles):
    """The built frontend, with index.html behind every unmatched route.

    Served through StaticFiles rather than by building a path and handing it
    to FileResponse, for two reasons that both bit the hand-rolled version:

    It confines every lookup to this directory. The old fallback joined the
    request path onto the static root and served whatever existed, so
    `/../data/kygsmoto.db` handed over the shop's entire database, and
    `/../app/main.py` the source. StaticFiles resolves and checks containment
    before opening anything, and a traversal attempt falls through to
    index.html like any other unknown route.

    And it answers conditional requests. These files keep one name across
    every build so they must be revalidated, but revalidating is only cheap
    if an unchanged file comes back as a 304 rather than in full — which
    FileResponse alone does not do, and which matters for the 115 KB of fonts
    on a counter phone.
    """

    async def get_response(self, path: str, scope):
        try:
            response = await super().get_response(path, scope)
            if response.status_code == 404:
                response = await super().get_response("index.html", scope)
        except StarletteHTTPException as exc:
            # Missing file, or a path that tried to climb out: both are just
            # routes the SPA has not been asked about yet.
            if exc.status_code != 404:
                raise
            response = await super().get_response("index.html", scope)
        response.headers["Cache-Control"] = REVALIDATE
        return response


if STATIC_DIR.exists():
    app.mount("/assets", FingerprintedAssets(directory=STATIC_DIR / "assets"),
              name="assets")
    # Mounted last so /api and /assets win; everything else is the frontend.
    app.mount("/", AppFiles(directory=STATIC_DIR), name="frontend")
