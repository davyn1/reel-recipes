"""The hosted app (Fly.io): the API and the built frontend on one port, behind a password.

    uvicorn app.hosted:app --host 0.0.0.0 --port 8080

The API in app.main has no login, so this wraps it instead of changing it. Every request needs
HTTP Basic auth with the password in REEL_RECIPES_PASSWORD (any username). The browser asks
once and remembers it. Only /api/health (for Fly's health checks) and the app icon and manifest stay open, plus Muse's
upload to /api/import, which brings its own token (app/api/imports.py). Without a password
of at least MIN_PASSWORD_LENGTH characters the server refuses to start, so it never runs open.

The one exception is the public demo (REEL_RECIPES_DEMO=true, see app/demo.py): made-up recipes
in a throwaway database, reset on start and every day, open to anyone with no password.
"""

import base64
import binascii
import os
import secrets
from pathlib import Path

from starlette.responses import PlainTextResponse
from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Receive, Scope, Send

from app import demo
from app.api.deps import get_engine
from app.config import DB_PATH, PROJECT_DIR
from app.main import app as api_app

MIN_PASSWORD_LENGTH = 12
# Open without the password: Fly's health check, and the app icon and manifest, which phones fetch
# for the home screen without sending the login. None of them holds any recipe data.
UPLOAD_PATH = "/api/import"
OPEN_PATHS = {
    "/api/health",
    "/icon.svg",
    "/icon-192.png",
    "/icon-512.png",
    "/apple-touch-icon.png",
    "/manifest.webmanifest",
}


def _token_upload(path: str, scope: Scope) -> bool:
    """Muse's upload: /api/import with a Bearer token. It passes the password gate because the
    endpoint checks that token itself (app/api/imports.py), and the token works nowhere else."""
    if path != UPLOAD_PATH or scope.get("method") != "POST":
        return False
    return any(
        name.lower() == b"authorization" and value.decode("latin-1").lower().startswith("bearer ")
        for name, value in scope.get("headers", [])
    )


def _password_from(headers: list[tuple[bytes, bytes]]) -> str | None:
    for name, value in headers:
        if name.lower() == b"authorization":
            scheme, _, encoded = value.decode("latin-1").partition(" ")
            if scheme.lower() != "basic":
                return None
            try:
                decoded = base64.b64decode(encoded.strip(), validate=True).decode("utf-8")
            except (binascii.Error, UnicodeDecodeError):
                return None
            return decoded.partition(":")[2]
    return None


def create_app(password: str | None, dist_dir: Path, *, public_demo: bool = False) -> ASGIApp:
    """The hosted app. With `public_demo`, there is no password: only ever pass it for the demo's
    own throwaway database, which it resets to the made-up sample here."""
    if public_demo:
        if "demo" not in DB_PATH.name:
            raise RuntimeError(
                f"The demo empties its database on start; {DB_PATH} doesn't look like a demo "
                "database. Point REEL_RECIPES_DB at a file with 'demo' in its name."
            )
        engine = get_engine()
        demo.reset(engine)
        demo.reset_periodically(engine)
    elif not password or len(password) < MIN_PASSWORD_LENGTH:
        raise RuntimeError(
            f"Set REEL_RECIPES_PASSWORD to at least {MIN_PASSWORD_LENGTH} characters: "
            "the hosted app has no other protection."
        )
    if not (dist_dir / "index.html").is_file():
        raise RuntimeError(f"No built frontend in {dist_dir}: run `npm run build` in frontend/.")

    expected = (password or "").encode("utf-8")
    frontend = StaticFiles(directory=dist_dir, html=True)
    refused = PlainTextResponse(
        "Password needed.",
        status_code=401,
        headers={"WWW-Authenticate": 'Basic realm="reel-recipes", charset="UTF-8"'},
    )

    async def hosted(scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await api_app(scope, receive, send)
            return
        path = scope.get("path", "")
        if not public_demo and path not in OPEN_PATHS and not _token_upload(path, scope):
            given = _password_from(scope.get("headers", []))
            if given is None or not secrets.compare_digest(given.encode("utf-8"), expected):
                await refused(scope, receive, send)
                return
        if path == "/api" or path.startswith("/api/"):
            await api_app(scope, receive, send)
        else:
            await frontend(scope, receive, send)

    return hosted


def _app_from_env() -> ASGIApp:
    dist = Path(os.getenv("REEL_RECIPES_FRONTEND_DIST", PROJECT_DIR / "frontend" / "dist"))
    return create_app(os.getenv("REEL_RECIPES_PASSWORD"), dist, public_demo=demo.DEMO)


def __getattr__(name: str) -> ASGIApp:
    # Built on first use (by uvicorn), so importing this module in tests needs no environment.
    if name == "app":
        return _app_from_env()
    raise AttributeError(name)
