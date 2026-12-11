"""How the built frontend is served: containment, routing and cache headers.

Two bugs lived in the hand-rolled version of this, and both were invisible
from the UI:

  - the fallback joined the request path onto the static root and served
    whatever existed, so `/../data/kygsmoto.db` handed over the shop's whole
    database to anyone who asked;

  - every file carried no Cache-Control, so Cloudflare picked its own TTL and
    kept serving the previous icons and service worker after a deploy.

Neither shows up in a page that looks fine, so both get tests.
"""
from pathlib import Path
import sys

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app.main as main_module


@pytest.fixture()
def served(tmp_path):
    """A miniature dist/, plus a secret next door for the traversal tests."""
    root = tmp_path
    static = root / "static"
    (static / "assets").mkdir(parents=True)
    (static / "fonts").mkdir()
    (static / "index.html").write_text("<!doctype html><title>KYGSMOTO</title>")
    (static / "assets" / "index-DEADBEEF.js").write_text("console.log(1)")
    (static / "sw.js").write_text("self.addEventListener('install', () => {})")
    (static / "favicon.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>")
    (static / "fonts" / "oswald-latin.woff2").write_bytes(b"wOF2" + b"\0" * 64)

    # What an attacker would be reaching for: a sibling of the static dir.
    (root / "data").mkdir()
    (root / "data" / "kygsmoto.db").write_bytes(b"SQLite format 3\0" + b"\0" * 64)
    (root / "secret.txt").write_text("DATABASE_URL=postgres://user:pw@host/db")

    probe = FastAPI()

    @probe.get("/api/health")
    def health():
        return {"status": "ok"}

    probe.mount("/assets", main_module.FingerprintedAssets(directory=static / "assets"))
    probe.mount("/", main_module.AppFiles(directory=static))
    with TestClient(probe) as client:
        yield client


class TestContainment:
    @pytest.mark.parametrize("path", [
        "/../secret.txt",
        "/../data/kygsmoto.db",
        "/..%2Fsecret.txt",
        "/%2e%2e/secret.txt",
        "/fonts/../../secret.txt",
        "/a/b/../../../data/kygsmoto.db",
    ])
    def test_nothing_outside_the_build_is_reachable(self, served, path):
        """A climb out of the directory is just an unknown route to the SPA."""
        r = served.get(path)
        assert "DATABASE_URL" not in r.text, f"{path} leaked a file outside static/"
        assert "SQLite format" not in r.text, f"{path} leaked the database"
        assert r.status_code in (200, 404)
        if r.status_code == 200:
            assert "KYGSMOTO" in r.text, "a climb-out must land on index.html"


class TestRouting:
    def test_the_app_loads(self, served):
        assert "KYGSMOTO" in served.get("/").text

    @pytest.mark.parametrize("route", ["/job-queue", "/sales", "/stock-intelligence"])
    def test_deep_links_render_the_app(self, served, route):
        """Refreshing on a client-side route must not 404."""
        r = served.get(route)
        assert r.status_code == 200 and "KYGSMOTO" in r.text

    def test_the_api_is_not_shadowed(self, served):
        """The catch-all mount sits at /, so this is worth pinning down."""
        assert served.get("/api/health").json() == {"status": "ok"}

    def test_real_files_are_served_not_the_fallback(self, served):
        assert "addEventListener" in served.get("/sw.js").text


class TestCaching:
    def test_fingerprinted_assets_are_kept_forever(self, served):
        cc = served.get("/assets/index-DEADBEEF.js").headers["cache-control"]
        assert "immutable" in cc and "max-age=31536000" in cc

    @pytest.mark.parametrize("path", ["/", "/sw.js", "/favicon.svg", "/job-queue"])
    def test_fixed_names_are_revalidated(self, served, path):
        """These keep one name across builds, so a cache must ask first."""
        assert served.get(path).headers["cache-control"] == "no-cache"

    def test_revalidating_is_cheap(self, served):
        """no-cache is only affordable if an unchanged file comes back 304."""
        first = served.get("/fonts/oswald-latin.woff2")
        again = served.get("/fonts/oswald-latin.woff2",
                           headers={"If-None-Match": first.headers["etag"]})
        assert again.status_code == 304
        assert again.content == b""
