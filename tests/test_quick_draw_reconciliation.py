"""Offline fixtures for the candidate Quick Draw reconciliation helper."""
from datetime import date
from dataclasses import replace

import pytest

from lottery.quick_draw_reconciliation import Draw, reconcile


def row(n, day=12):
    return Draw(n, date(2026, 12, day), "27:24", tuple(range(1, 21)))


def test_bootstrap_overlap_and_idempotence():
    first = reconcile([], [row(2), row(1), row(1)])
    assert first.draws == (row(1), row(2))
    assert first.new_ids == (1, 2)
    again = reconcile(first.draws, first.draws)
    assert again.draws == first.draws
    assert again.new_ids == again.corrected_ids == ()


def test_late_arrival_and_historical_correction_preserve_unmodified_rows():
    old = [row(1, 1), row(2, 8), row(4, 13)]
    change = replace(row(2, 9), numbers=tuple(range(2, 22)))
    result = reconcile(old, [row(3, 10), change])
    assert result.draws == (old[0], change, row(3, 10), old[-1])
    assert result.new_ids == (3,)
    assert result.corrected_ids == (2,)
    assert result.missing_in_full_scope == ()
    assert old[1] == row(2, 8)


def test_conflicting_duplicates_and_bad_rows_fail_without_mutation():
    old = [row(1)]
    incoming = [row(2), row(2, 13)]
    with pytest.raises(ValueError, match="Conflicting"):
        reconcile(old, incoming)
    with pytest.raises(ValueError, match="Invalid normalized"):
        reconcile(old, [replace(row(3), numbers=(1,) * 20)])
    assert old == [row(1)]
    assert incoming == [row(2), row(2, 13)]


def test_complete_scope_flags_missing_ids_without_removing_them():
    keep = [row(1, 10), row(2, 11), row(3, 12)]
    first, last = date(2026, 12, 11), date(2026, 12, 12)
    assert reconcile(keep, [keep[-1]]).missing_in_full_scope == ()
    checked = reconcile(keep, [keep[-1]], complete_scope=(first, last))
    assert checked.missing_in_full_scope == (2,)
    assert checked.draws == tuple(keep)
    with pytest.raises(ValueError, match="outside"):
        reconcile(keep, [keep[0]], complete_scope=(first, last))


def test_failed_source_cannot_become_a_partial_reconciliation():
    old = [row(1)]
    def unavailable():
        yield row(2)
        raise TimeoutError("fixture timeout")
    with pytest.raises(TimeoutError):
        reconcile(old, unavailable())
    assert old == [row(1)]
