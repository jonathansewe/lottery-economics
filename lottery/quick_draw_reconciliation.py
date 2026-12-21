"""Offline Quick Draw archive reconciliation; no fetch, disk write or ingestion entry point."""
from dataclasses import dataclass
from datetime import date
import re


@dataclass(frozen=True)
class Draw:
    draw_id: int
    business_date: date
    business_time: str
    numbers: tuple[int, ...]


@dataclass(frozen=True)
class Reconciliation:
    draws: tuple[Draw, ...]
    new_ids: tuple[int, ...]
    corrected_ids: tuple[int, ...]
    missing_in_full_scope: tuple[int, ...]


def _index(rows) -> dict[int, Draw]:
    out = {}
    for row in rows:
        if (
            not isinstance(row, Draw)
            or type(row.draw_id) is not int
            or row.draw_id < 1
            or type(row.business_date) is not date
            or not isinstance(row.business_time, str)
            or re.fullmatch(r"[0-9]{1,2}:[0-5][0-9](?::[0-5][0-9])?", row.business_time) is None
            or type(row.numbers) is not tuple
            or len(row.numbers) != 20
            or any(type(n) is not int or not 1 <= n <= 80 for n in row.numbers)
            or len(set(row.numbers)) != 20
        ):
            raise ValueError("Invalid normalized Quick Draw row")
        if row.draw_id in out and row != out[row.draw_id]:
            raise ValueError(f"Conflicting copies of draw {row.draw_id}")
        out[row.draw_id] = row
    return out


def reconcile(existing, incoming, *, complete_scope: tuple[date, date] | None = None) -> Reconciliation:
    """Validate both inputs before staging. Never remove old rows.

    Supply complete_scope only after independently proving a complete source
    snapshot for those inclusive business dates. Missing IDs are report-only.
    A missing data source must raise upstream, not become an empty full scope.
    """
    old = _index(existing)
    delta = _index(incoming)
    missing = ()
    if complete_scope is not None:
        first, last = complete_scope
        if type(first) is not date or type(last) is not date or first > last:
            raise ValueError("Invalid complete reconciliation scope")
        if any(not first <= r.business_date <= last for r in delta.values()):
            raise ValueError("Incoming draw outside complete reconciliation scope")
        missing = tuple(sorted(i for i, r in old.items() if first <= r.business_date <= last and i not in delta))
    merged = old | delta
    return Reconciliation(
        draws=tuple(sorted(merged.values(), key=lambda r: (r.business_date, r.draw_id))),
        new_ids=tuple(sorted(delta.keys() - old.keys())),
        corrected_ids=tuple(sorted(i for i in delta.keys() & old.keys() if delta[i] != old[i])),
        missing_in_full_scope=missing,
    )
