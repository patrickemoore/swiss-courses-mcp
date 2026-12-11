"""Shared fixtures."""

import pytest

from swiss_courses_mcp.catalogue import Catalogue
from tests.fakes import FakeAdapter, course


@pytest.fixture
def catalogue() -> Catalogue:
    """Two working fake universities and one broken one."""
    alpha = FakeAdapter(
        "alpha",
        [
            course("alpha", "1", "Machine Learning", ects=6.0, languages=["en"], level="master"),
            course("alpha", "2", "Statistics", ects=3.0),
        ],
    )
    beta = FakeAdapter(
        "beta", [course("beta", "9", "Intro to Machine Learning", languages=["de"], ects=4.0)]
    )
    return Catalogue([alpha, beta, FakeAdapter("gamma", [], broken=True)])
