"""The maintenance calendar: an active window freezes changes, and a calendar that cannot be trusted counts as
'unknown', which also blocks changes (fail closed)."""

import json
from datetime import datetime, timedelta, timezone

import pytest

from watchkeeper import sandbox

NOW = datetime(2026, 11, 29, 3, 0, tzinfo=timezone.utc)


@pytest.fixture
def calendar(tmp_path, monkeypatch):
    monkeypatch.setattr(sandbox, "CONFIG", tmp_path)
    return tmp_path / "maintenance.json"


def window(start, end):
    return json.dumps({"freeze_windows": [{"start": start.isoformat(), "end": end.isoformat()}]})


def test_no_calendar_means_clear(calendar):
    assert sandbox.freeze_state(NOW) == "clear"


def test_window_covering_now_is_active(calendar):
    calendar.write_text(window(NOW - timedelta(hours=1), NOW + timedelta(hours=1)))
    assert sandbox.freeze_state(NOW) == "active"


def test_past_window_is_clear(calendar):
    calendar.write_text(window(NOW - timedelta(hours=3), NOW - timedelta(hours=1)))
    assert sandbox.freeze_state(NOW) == "clear"


@pytest.mark.parametrize(
    "text",
    [
        window(NOW - timedelta(minutes=5), NOW - timedelta(hours=3)),  # ends before it starts
        json.dumps({"freeze_windows": [{"start": "2027-02-30T10:00:00+00:00", "end": "2027-03-01T10:00:00+00:00"}]}),
        json.dumps({"freeze_windows": [{"start": "2026-11-29T01:00:00", "end": "2026-11-29T05:00:00"}]}),  # no tz
        "{not json",
        json.dumps({"windows": []}),
    ],
)
def test_untrustworthy_calendar_is_unknown(calendar, text):
    calendar.write_text(text)
    assert sandbox.freeze_state(NOW) == "unknown"
