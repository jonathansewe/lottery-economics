"""Maintenance smoke uses matching immutable fixtures, without network calls."""
import json

import pytest

from scripts.verify_refresh import CheckError, verify

SHA = "d" * 40
SAMPLE = ["2026-12-16", None, [5, 10, 20, 41, 45, 48], 36, None, None]


def fixture(url):
    in_file = {"game": "ny_lotto", "period": "2026", "rows": [SAMPLE]}
    partial = json.dumps(in_file).encode()
    index = {"games": {"ny_lotto": {"files": [
        {"period": "2026", "file": "ny_lotto/2026.json", "rows": 1, "bytes": len(partial)},
    ]}}}
    return json.dumps(index).encode() if url.endswith("/index.json") else partial


def test_match_proves_visitor_bytes_and_date_but_not_checker_ui():
    out = verify(SHA, "ny_lotto", SAMPLE[0], reader=fixture)
    assert out["transport"] == "https"
    assert out["first_matched_row"] == SAMPLE
    assert out["matching_rows"] == 1 and out["checker_ui_verified"] is False
    diagnostic = verify(SHA, "ny_lotto", SAMPLE[0], http=True, reader=fixture)
    assert diagnostic["transport"] == "http"


def test_equal_archive_does_not_imply_new_date_is_present():
    with pytest.raises(CheckError, match="did not contain the requested draw date"):
        verify(SHA, "ny_lotto", "2026-12-17", reader=fixture)


def test_stale_public_asset_and_invalid_game_fail_before_claiming_delivery():
    def mismatched(url):
        return b"cached" if "lottery.jonathansewe.com" in url else fixture(url)
    with pytest.raises(CheckError, match="does not match commit"):
        verify(SHA, "ny_lotto", SAMPLE[0], reader=mismatched)
    with pytest.raises(CheckError, match="Invalid game"):
        verify(SHA, "../draws", SAMPLE[0], reader=fixture)
