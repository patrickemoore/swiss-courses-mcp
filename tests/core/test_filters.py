from swiss_courses_mcp.core.filters import matches, relevance
from swiss_courses_mcp.core.query import SearchQuery
from tests.fakes import course

ML = course("x", "1", "Machine Learning", code="ML-101", ects=6.0, languages=["en"], level="master")


def query(**kwargs: object) -> SearchQuery:
    return SearchQuery.model_validate({"text": "machine", "semester": "2026-fall", **kwargs})


def test_filters() -> None:
    assert matches(ML, query())
    assert not matches(ML, query(language="de"))
    assert not matches(ML, query(level="bachelor"))
    assert matches(ML, query(level="master", ects_min=6, ects_max=6))
    assert not matches(ML, query(ects_min=7))
    assert not matches(ML, query(ects_max=5))


def test_relevance_prefers_title_phrase() -> None:
    assert relevance(ML, "machine learning") > relevance(ML, "learning theory")
    assert relevance(ML, "ml-101") == 1
