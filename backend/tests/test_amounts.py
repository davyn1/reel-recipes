import pytest

from app.importer.amounts import minutes_range, number_range, servings_range


@pytest.mark.parametrize("text, expected", [
    ("2", (2, 2)),
    ("1.5", (1.5, 1.5)),
    (".5", (0.5, 0.5)),
    ("1/2", (0.5, 0.5)),
    ("1 1/2", (1.5, 1.5)),
    ("1-1/2", (1.5, 1.5)),
    ("½", (0.5, 0.5)),
    ("1½", (1.5, 1.5)),
    ("1 ½", (1.5, 1.5)),
    ("2-3", (2, 3)),
    ("2 – 3", (2, 3)),
    ("2 to 3", (2, 3)),
    ("1/2-1", (0.5, 1)),
    ("  3  ", (3, 3)),
    ("0", (0, 0)),
])
def test_numbers_and_ranges(text, expected):
    assert number_range(text) == pytest.approx(expected)


@pytest.mark.parametrize("text", [
    "a pinch", "to taste", "2 cups", "some", "", "1/0", "3-2", "-1", "1 - 1/2", "2 or 3", "1.2.3",
])
def test_unreadable_quantities_give_none(text):
    assert number_range(text) is None


@pytest.mark.parametrize("text, expected", [
    ("4", (4, 4)),
    ("4-6", (4, 6)),
    ("4 to 6", (4, 6)),
    ("serves 4", (4, 4)),
    ("Serves 4-6", (4, 6)),
    ("makes 4 servings", (4, 4)),
    ("4 people", (4, 4)),
    ("2 portions", (2, 2)),
])
def test_servings(text, expected):
    assert servings_range(text) == expected


@pytest.mark.parametrize("text", ["12 cookies", "a crowd", "family size", "4ish"])
def test_unreadable_servings_give_none(text):
    assert servings_range(text) is None


@pytest.mark.parametrize("text, expected", [
    ("30", (30, 30)),
    ("30 min", (30, 30)),
    ("30 mins", (30, 30)),
    ("30 minutes", (30, 30)),
    ("1 hr", (60, 60)),
    ("1h", (60, 60)),
    ("1h 30m", (90, 90)),
    ("1h30m", (90, 90)),
    ("1 hr 30 min", (90, 90)),
    ("1 hour and 30 minutes", (90, 90)),
    ("1 hour, 30 minutes", (90, 90)),
    ("1.5 hours", (90, 90)),
    ("1 1/2 hours", (90, 90)),
    ("½ hour", (30, 30)),
    ("10-15 min", (10, 15)),
    ("10 to 15 minutes", (10, 15)),
    ("1-2 hours", (60, 120)),
    ("2 Hrs.", (120, 120)),
])
def test_durations_in_minutes(text, expected):
    assert minutes_range(text) == pytest.approx(expected)


@pytest.mark.parametrize("text", ["about 30 min", "overnight", "1:30", "", "quick", "30 secs", "15-10 min"])
def test_unreadable_durations_give_none(text):
    assert minutes_range(text) is None
