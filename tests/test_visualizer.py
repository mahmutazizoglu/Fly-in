"""Unit tests for flyin.visualizer (Day 8)."""
from pathlib import Path

from flyin.graph import Network
from flyin.parser import MapParser
from flyin.scheduler import schedule
from flyin.simulation import Simulator
from flyin.visualizer import RESET, Visualizer, paint


def network(tmp_path: Path, text: str) -> Network:
    """Write ''text'' to a map file and build a network from it."""
    file = tmp_path / "map.txt"
    file.write_text(text, encoding="utf-8")
    return Network(MapParser(str(file)).parse())


def example() -> Visualizer:
    """A Visualizer for maps/example.txt, colors on."""
    net = Network(MapParser("maps/example.txt").parse())
    return Visualizer(net, schedule(net))


def test_paint_known_color() -> None:
    """A known color wraps the text in its code and a reset."""
    assert paint("hi", "red") == "\033[31mhi" + RESET


def test_paint_ignores_case() -> None:
    """Color names are not case sensitive."""
    assert paint("hi", "RED") == paint("hi", "red")


def test_paint_unknown_or_missing_color_is_plain() -> None:
    """Any word is a valid color: unknown ones are printed plain."""
    assert paint("hi", "rainbow") == "hi"
    assert paint("hi", None) == "hi"


def test_color_line_paints_each_move() -> None:
    """Each move gets the color of the zone it goes to."""
    view = example()
    line = Simulator(view.net, view.plans).run()[0]
    colored = view.color_line(1, line)
    assert colored != line
    assert colored.count(RESET) == len(line.split())


def test_no_color_keeps_the_line() -> None:
    """With colors off, the line is not changed at all."""
    view = example()
    view.color = False
    for turn, line in enumerate(Simulator(view.net, view.plans).run(), 1):
        assert view.color_line(turn, line) == line


QUEUE = ("nb_drones: 2\nstart_hub: s 0 0\nend_hub: e 2 0\n"
         "hub: r 1 0 [zone=restricted color=red]\n"
         "connection: s-r\nconnection: r-e\n")


def test_board_at_start_shows_every_drone_in_start(tmp_path: Path) -> None:
    """Turn 0: nobody has moves yet."""
    net = network(tmp_path, QUEUE)
    view = Visualizer(net, schedule(net), color=False)
    assert view.board(0) == ["== turn 0: 0/2 delivered", "   s: D1 D2"]


def test_board_shows_flying_and_capacity(tmp_path: Path) -> None:
    """On its way to a restricted zone a drone is 'flying'.

    D2 can leave on turn 2: D1 is landing then, so the link is free.
    """
    net = network(tmp_path, QUEUE)
    view = Visualizer(net, schedule(net), color=False)
    assert view.board(1) == ["== turn 1: 0/2 delivered",
                             "   s: D2", "   flying to r: D1"]
    assert view.board(2) == ["== turn 2: 0/2 delivered",
                             "   r (1/1): D1", "   flying to r: D2"]


def test_board_after_the_end_counts_counts_everyone(tmp_path: Path) -> None:
    """After the last turn every drone is delivered."""
    net = network(tmp_path, QUEUE)
    view = Visualizer(net, schedule(net), color=False)
    last = Simulator(net, view.plans).turns
    assert view.board(last) == [f"== turn {last}: 2/2 delivered"]
