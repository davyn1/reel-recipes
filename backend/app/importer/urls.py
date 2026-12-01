"""Reel URL normalization. Adapted from reel-map's importer/parse.py (normalize_post_url)."""

import re

# instagram.com/reel/ID, /reels/ID, /p/ID, /tv/ID, optionally under a username, with any query string.
_IG_POST = re.compile(r"^https?://(?:www\.)?instagram\.com/(?:[\w.]+/)?(?:reels?|p|tv)/([\w-]+)", re.IGNORECASE)


def normalize_reel_url(url: str) -> str:
    """One canonical form per reel, since the URL is part of the dedup key: https://www.instagram.com/reel/<id>/.

    "…/p/ABC/?igsh=x" and "…/reel/ABC" are the same reel; without this a re-export that formats
    links differently would import every recipe twice. Non-Instagram URLs are only stripped.
    """
    m = _IG_POST.match(url.strip())
    return f"https://www.instagram.com/reel/{m.group(1)}/" if m else url.strip()
