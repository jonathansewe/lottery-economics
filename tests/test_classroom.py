"""Classroom route and printed-answer separation."""
from html.parser import HTMLParser
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


class LessonParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.answers = 0
        self.refs = []

    def handle_starttag(self, tag, attrs):
        items = dict(attrs)
        if "id" in items:
            assert items["id"] not in self.ids
            self.ids.add(items["id"])
        if tag == "details" and "answer-key" in items.get("class", "").split():
            assert "open" not in items
            self.answers += 1
        if tag == "a" and items.get("href", "").startswith("#"):
            self.refs.append(items["href"][1:])


def test_classroom_route_is_local_and_all_worksheet_anchors_resolve():
    lesson = (DOCS / "classroom.html").read_text()
    parse = LessonParser()
    parse.feed(lesson)
    assert parse.answers == 3 and set(parse.refs) <= parse.ids
    assert 'href="classroom.html"' in (DOCS / "index.html").read_text()
    assert "<script" not in lesson and "<form" not in lesson
    assert "No accounts, purchases, real tickets" in lesson


def test_student_printout_hides_the_answer_key_without_javascript():
    css = (DOCS / "css" / "classroom.css").read_text()
    assert "@media print" in css
    assert ".answer-key" in css.split("@media print", 1)[1]
    assert "display: none" in css.split("@media print", 1)[1]
