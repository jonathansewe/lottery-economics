"""Archive audit tests; no network is required."""
import json
from io import BytesIO
from pathlib import Path
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

import pytest

from scripts import audit_archive as audit


def test_bundled_coverage_reconciles_every_game():
    rows = audit.summarize(audit.DRAW_ROOT)
    assert set(rows) == {
        "powerball", "mega_millions", "ny_numbers", "win4", "ny_lotto", "take5",
        "pick10", "quick_draw", "cash4life", "millionaire_for_life",
    }
    assert all(row["bundled_rows"] > 0 for row in rows.values())
    assert rows["quick_draw"]["first_draw"] >= "2024-01-01"


def test_mismatched_index_fails(monkeypatch):
    original = Path.read_bytes

    def read(path):
        raw = original(path)
        if path == audit.DRAW_ROOT / "index.json":
            obj = json.loads(raw)
            obj["games"]["powerball"]["files"][0]["rows"] += 1
            return json.dumps(obj).encode()
        return raw

    monkeypatch.setattr(Path, "read_bytes", read)
    with pytest.raises(ValueError, match="index does not match bundled file"):
        audit.summarize(audit.DRAW_ROOT)


def test_upstream_no_records_and_unavailable_are_different(monkeypatch):
    field = "midday_win_4 is not null or evening_win_4 is not null"

    def empty(url, *, timeout):
        parsed = urlsplit(url)
        assert parsed.netloc == "data.ny.gov"
        assert parsed.path == "/resource/hsys-3def.json"
        assert parse_qs(parsed.query)["$where"] == [field]
        assert timeout == 12
        return BytesIO(b'[{"source_rows": "0"}]')

    monkeypatch.setattr(audit, "urlopen", empty)
    assert audit.official_extent("hsys-3def", field) == {
        "status": "reported", "earliest": None, "latest": None, "source_rows": 0,
    }

    def error(url, *, timeout):
        raise URLError("fixture outage")

    monkeypatch.setattr(audit, "urlopen", error)
    assert audit.official_extent("hsys-3def", field)["status"] == "unavailable"


@pytest.mark.parametrize("payload", [
    b'[null]', b'["bad row"]', b'[{"source_rows": null}]',
    b'[{"source_rows": "1", "earliest": "not a date", "latest": "2026-12-19"}]',
    b'[{"source_rows": "1", "earliest": "2026-12-19", "latest": "2026-12-18"}]',
])
def test_malformed_upstream_returns_unavailable(monkeypatch, payload):
    monkeypatch.setattr(audit, "urlopen", lambda *args, **kwargs: BytesIO(payload))
    assert audit.official_extent("hsys-3def")["status"] == "unavailable"
