import pytest

from swiss_courses_mcp.catalogue import Catalogue, UnknownUniversityError
from swiss_courses_mcp.core.query import SearchQuery


def query(**kwargs: object) -> SearchQuery:
    return SearchQuery.model_validate(
        {"text": "machine learning", "semester": "2026-fall", **kwargs}
    )


async def test_search_merges_and_reports_errors(catalogue: Catalogue) -> None:
    result = await catalogue.search(query(), None)
    assert [c.id for c in result.courses] == ["alpha:1", "beta:9"]
    assert [e.uni for e in result.errors] == ["gamma"]
    assert "site down" in result.errors[0].error


async def test_search_selected_unis_with_filters(catalogue: Catalogue) -> None:
    result = await catalogue.search(query(language="de"), ["BETA", "alpha"])
    assert [c.id for c in result.courses] == ["beta:9"]
    assert result.errors == []


async def test_limit_keeps_total(catalogue: Catalogue) -> None:
    result = await catalogue.search(query(limit=1), None)
    assert (result.total, len(result.courses)) == (2, 1)


def test_unknown_university(catalogue: Catalogue) -> None:
    with pytest.raises(UnknownUniversityError, match="known: alpha, beta, gamma"):
        catalogue.get("hsg")
