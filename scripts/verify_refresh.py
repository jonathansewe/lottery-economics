"""Compare visitor archive bytes with one exact GitHub release/ingest commit.

This check is read-only. It does not run ingestion, request a deployment, or
infer a cause from an unreachable secure endpoint.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import date
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener


HOST = "lottery.jonathansewe.com"
REPO = "jonathansewe/lottery-economics"
LIMIT = 20 * 1024 * 1024


class CheckError(RuntimeError):
    """Release output is missing, unsafe, inconsistent or unreachable."""


class SameOriginRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        source, target = urlsplit(req.full_url), urlsplit(newurl)
        if (source.scheme, source.netloc) != (target.scheme, target.netloc):
            raise CheckError("Unexpected redirect; checked neither another host nor a downgrade")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def read(url: str) -> bytes:
    try:
        with build_opener(SameOriginRedirects()).open(url, timeout=20) as response:
            data = response.read(LIMIT + 1)
    except (URLError, OSError) as exc:
        raise CheckError(f"Could not read {url}: {exc}") from exc
    if len(data) > LIMIT:
        raise CheckError(f"Archive exceeded the {LIMIT} byte limit")
    return data


def verify(commit: str, game: str, day: str, http: bool = False, reader=read) -> dict:
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise CheckError("Provide the exact 40-character commit SHA")
    if not re.fullmatch(r"[a-z0-9_]+", game):
        raise CheckError("Invalid game identifier")
    try:
        if date.fromisoformat(day).isoformat() != day:
            raise ValueError
    except ValueError as exc:
        raise CheckError("Date must be a valid YYYY-MM-DD") from exc
    scheme = "http" if http else "https"
    public = f"{scheme}://{HOST}/data/draws/"
    pinned = f"https://raw.githubusercontent.com/{REPO}/{commit}/docs/data/draws/"

    def match(filename):
        visitor = reader(public + filename)
        expected = reader(pinned + filename)
        if visitor != expected:
            raise CheckError(f"Public {filename} does not match commit {commit[:12]}")
        return visitor

    try:
        index_raw = match("index.json")
        index = json.loads(index_raw)
        period = day[:7] if game == "quick_draw" else day[:4]
        path = f"{game}/{period}.json"
        entry = index["games"][game]
        files = [f for f in entry["files"] if f["period"] == period and f["file"] == path]
        if len(files) != 1:
            raise CheckError("Index does not provide a unique bundled file for that game and date")
        raw = match(path)
        bundled = json.loads(raw)
        rows = bundled["rows"]
        if (len(raw) != files[0]["bytes"] or len(rows) != files[0]["rows"]
                or bundled["game"] != game or bundled["period"] != period):
            raise CheckError("Indexed file metadata does not match its content")
        sample = [row for row in rows if row[0] == day]
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        raise CheckError("Archive index or file is missing required data") from exc
    if not sample:
        raise CheckError("Bundled file matched the commit but did not contain the requested draw date")
    return {"transport": scheme, "commit": commit, "index_sha256": hashlib.sha256(index_raw).hexdigest(),
            "file_sha256": hashlib.sha256(raw).hexdigest(), "game": game, "date": day,
            "matching_rows": len(sample), "first_matched_row": sample[0], "checker_ui_verified": False}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit")
    parser.add_argument("game")
    parser.add_argument("date")
    parser.add_argument("--http-diagnostic-only", action="store_true",
                        help="use HTTP for diagnosis; a successful match is not secure release evidence")
    args = parser.parse_args()
    try:
        result = verify(args.commit, args.game, args.date, args.http_diagnostic_only)
    except CheckError as exc:
        parser.exit(1, f"Not verified: {exc}\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
