"""Muse sends its export here, and the app imports it as it arrives.

    curl -X POST https://yums-recipes.fly.dev/api/import \\
         -H "Authorization: Bearer $REEL_RECIPES_IMPORT_TOKEN" \\
         -H "Content-Type: application/json" \\
         --data-binary @recipes.json

Only a sender with the secret token in REEL_RECIPES_IMPORT_TOKEN may upload. Without it set,
uploads are off; the public demo refuses them. The token can only add recipes: nothing else in
the API accepts it, and the hosted app's password gate lets it through for this one path only.

Each upload is saved first, as uploads/upload-<UTC time>-<random>.json beside the database (the
server's own history of what Muse sent). Then the database is backed up (the last 5 kept, as for
`app.publish`) and the file is imported exactly like `python -m app.importer.run`, in one
transaction: recipes already stored are skipped, flagged ones wait in the review queue. A file
that isn't valid JSON is kept as .invalid, nothing is imported, and the reply says where it broke.
"""

import hmac
import os
import secrets
import threading
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app import demo
from app.api.deps import get_session
from app.importer.parse import ExportParseError, load_file
from app.importer.run import database_totals, import_files
from app.server_import import backup_database

router = APIRouter(prefix="/api", tags=["imports"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # an export of hundreds of recipes is well under 1 MB
_one_at_a_time = threading.Lock()


class ImportResult(BaseModel):
    file: str  # the saved upload's name, also stored with each recipe it brought
    imported: int  # added, ready to use
    flagged: int  # added, waiting in the review queue
    rejected: int  # not recipes; kept as sent
    duplicates: int  # already stored; skipped
    recipes_total: int
    pending_total: int


def import_token() -> str:
    return os.getenv("REEL_RECIPES_IMPORT_TOKEN", "")


def require_token(request: Request) -> None:
    if demo.DEMO:
        raise HTTPException(403, "Uploads are off in the demo.")
    expected = import_token()
    if not expected:
        raise HTTPException(503, "Uploads aren't set up on this server (REEL_RECIPES_IMPORT_TOKEN).")
    header = request.headers.get("authorization", "")
    given = header[7:].strip() if header.lower().startswith("bearer ") else ""
    if not given or not hmac.compare_digest(given.encode(), expected.encode()):
        raise HTTPException(401, "Wrong or missing upload token.", headers={"WWW-Authenticate": "Bearer"})


@router.post("/import", response_model=ImportResult, dependencies=[Depends(require_token)])
async def upload(request: Request, session: Session = Depends(get_session)) -> ImportResult:
    """Import one Muse export (a JSON list of recipes, or {"recipes": [...]})."""
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Uploads are limited to {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    body = await request.body()
    if len(body) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Uploads are limited to {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    if not body.strip():
        raise HTTPException(400, "The upload is empty.")
    return await run_in_threadpool(_save_and_import, body, session)


def _save_and_import(body: bytes, session: Session) -> ImportResult:
    db_file = Path(session.get_bind().url.database or "")
    with _one_at_a_time:
        uploads = db_file.parent / "uploads"
        uploads.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        path = uploads / f"upload-{stamp}-{secrets.token_hex(3)}.json"
        path.write_bytes(body)
        try:
            load_file(path)
        except ExportParseError as e:
            path.rename(path.with_suffix(".invalid"))
            raise HTTPException(422, f"{e}. Nothing was imported.") from None
        backup_database(db_file, db_file.parent / "backups")
        with session.begin():
            summary = import_files(session, [path])
        totals = database_totals(session)
    return ImportResult(
        file=path.name,
        imported=len(summary.imported),
        flagged=len(summary.flagged),
        rejected=len(summary.rejected),
        duplicates=len(summary.duplicates),
        recipes_total=totals["recipes"],
        pending_total=totals["pending"],
    )
