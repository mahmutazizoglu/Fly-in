"""Tests for the command line of fly_in.py (Day 8)."""

import pytest

from fly_in import main


def test_plain_output_is_only_moves(
        capsys: pytest.CaptureFixture[str]) -> None:
    """Without options stdout has exactly one line per turn."""
    assert main(["fly_in.py", "maps/example.txt"]) == 0
    out, err = capsys.readouterr()
    assert len(out.splitlines()) == 5
    assert "\033[" not in out
    assert err == "# 5 turns\n"


def test_visual_adds_a_board_per_turn(
        capsys: pytest.CaptureFixture[str]) -> None:
    """--visual prints the board before turn 1 and after every turn."""
    assert main(["fly_in.py", "maps/example.txt", "--visual"]) == 0
    out = capsys.readouterr().out
    assert out.count("== turn ") == 6
    assert out.splitlines()[-1] == "== turn 5: 5/5 delivered"


@pytest.mark.parametrize("argv", [
    ["fly_in.py"],
    ["fly_in.py", "a.txt", "b.txt"],
    ["fly_in.py", "maps/example.txt", "--colour"],
])
def test_bad_arguments_print_usage(
        argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    """Wrong number of files or an unknown option: usage, exit code 1."""
    assert main(argv) == 1
    assert capsys.readouterr().err.startswith("usage:")
