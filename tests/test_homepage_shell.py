"""Check the editorial homepage's anchors and DOM hooks without network access."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path


class Homepage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = Counter()
        self.targets = set()
        self.tags = Counter()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags[tag] += 1
        if "id" in attrs:
            self.ids[attrs["id"]] += 1
        if tag == "a" and attrs.get("href", "").startswith("#"):
            self.targets.add(attrs["href"][1:])


def test_home_has_one_main_heading_and_unique_working_anchors():
    page = Homepage()
    page.feed((Path(__file__).resolve().parents[1] / "docs/index.html").read_text())
    assert page.tags["h1"] == 1
    assert all(count == 1 for count in page.ids.values())
    assert page.targets <= page.ids.keys()
    assert {"odds", "games", "money", "won", "calculator"} <= page.targets
    assert {"hero", "split-bar", "split-note", "panel", "map", "nyc-map", "calc-out", "won-result"} <= page.ids.keys()
