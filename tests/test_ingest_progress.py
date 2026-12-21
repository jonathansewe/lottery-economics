"""Exercise refresh logging without contacting Socrata or writing archives."""
import requests

from lottery import ingest


class Response:
    def __init__(self, rows):
        self.rows = rows

    def raise_for_status(self):
        pass

    def json(self):
        return self.rows


def test_draw_fetch_reports_progress_and_retry_without_printing_credentials(monkeypatch, capsys):
    monkeypatch.setattr(ingest, "PAGE", 2)
    monkeypatch.setattr(ingest.time, "sleep", lambda _: None)
    monkeypatch.setenv("SOCRATA_APP_TOKEN", "fixture-not-for-logs")
    calls = []

    class Session:
        def get(self, _url, *, params, headers, timeout):
            calls.append(params["$offset"])
            assert headers["X-App-Token"] == "fixture-not-for-logs"
            assert timeout == 60
            if len(calls) == 1:
                raise requests.Timeout("private request details")
            return Response([{"n": 1}, {"n": 2}] if params["$offset"] == 0 else [{"n": 3}])

    assert ingest.fetch_soda("7sqk-ycpk", Session()) == [{"n": 1}, {"n": 2}, {"n": 3}]
    assert calls == [0, 0, 2]
    log = capsys.readouterr().out
    assert "request 7sqk-ycpk offset 0" in log
    assert "retry 7sqk-ycpk offset 0: Timeout" in log
    assert "request 7sqk-ycpk offset 2" in log
    assert "received 1 rows; total 3" in log
    assert "fixture-not-for-logs" not in log
    assert "private request details" not in log
