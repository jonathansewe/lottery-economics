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
    # The New York deep dive uses a state hash managed by app.js.
    assert page.targets - {"state=NY"} <= page.ids.keys()
    assert "state=NY" in page.targets
    assert {"odds", "games", "money", "won", "calculator"} <= page.targets
    assert {"hero", "split-bar", "split-note", "panel", "map", "nyc-map", "calc-out", "won-result"} <= page.ids.keys()


def test_tax_scenarios_disclose_assumptions_and_link_primary_guidance():
    root = Path(__file__).resolve().parents[1]
    html = (root / "docs/index.html").read_text()
    script = (root / "docs/js/app.js").read_text()
    assert "Illustrative top rates (default)" in html
    assert "Estimated withholding at claim" in html
    assert "gross prize for fixed payouts" in html
    assert "https://www.irs.gov/instructions/iw2g" in html
    assert "https://www.tax.ny.gov/pdf/publications/income/pub140w.pdf" in html
    assert "Modeled loss:" in script and "Modeled gain:" in script
    assert "Tax owed on every prize" not in html


def test_nyc_map_disclosure_has_an_alternative_to_pointer_selection():
    root = Path(__file__).resolve().parents[1]
    page = (root / "docs/index.html").read_text()
    assert '<details class="map-disclosure" id="nyc-map-disclosure">' in page
    assert 'id="nyc-borough"' in page and 'id="nyc-tract"' in page
    assert 'id="nyc-map-status"' in page and 'role="status"' in page
    assert 'not school assignment zones or allocations of state aid' in page
    assert 'not where buyers live' in page
