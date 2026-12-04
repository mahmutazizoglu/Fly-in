"""The subject's benchmark maps stay at their optimum (Day 7)."""

import pytest

from bench import OPTIMUM, count_turns


@pytest.mark.parametrize("name, best", OPTIMUM.items())
def test_subject_map_is_optimal(name: str, best: int) -> None:
    """Every subject map is solved, checked, and reaches its optimum."""
    assert count_turns(f"maps/subject/{name}") == best
