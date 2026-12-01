import pytest

from app.importer.urls import normalize_reel_url

CANONICAL = "https://www.instagram.com/reel/ABC_12-x/"


@pytest.mark.parametrize("url", [
    "https://www.instagram.com/reel/ABC_12-x/",
    "https://www.instagram.com/reel/ABC_12-x",
    "https://instagram.com/reel/ABC_12-x/",
    "http://www.instagram.com/reels/ABC_12-x/",
    "https://www.instagram.com/p/ABC_12-x/?igsh=abc123",
    "https://www.instagram.com/tv/ABC_12-x/",
    "https://www.instagram.com/some.cook/reel/ABC_12-x/?utm_source=ig_web",
    "  https://www.INSTAGRAM.com/reel/ABC_12-x/  ",
])
def test_instagram_variants_normalize_to_one_form(url):
    assert normalize_reel_url(url) == CANONICAL


def test_reel_ids_keep_their_case():
    assert normalize_reel_url("https://www.instagram.com/reel/AbC/") != normalize_reel_url("https://www.instagram.com/reel/abc/")


def test_non_instagram_urls_are_only_stripped():
    assert normalize_reel_url("  https://www.tiktok.com/@cook/video/123  ") == "https://www.tiktok.com/@cook/video/123"


def test_reel_and_p_links_to_one_post_are_the_same():
    """Muse links some posts as /p/<id>/ and others as /reel/<id>/; the post ID is what counts."""
    assert normalize_reel_url("https://www.instagram.com/p/ChGaylBOg1-/") == normalize_reel_url(
        "https://www.instagram.com/reel/ChGaylBOg1-/"
    )
