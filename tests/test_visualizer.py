"""Unit tests for flyin.visualizer (Day 8)."""

from flyin.graph import Network
from flyin.parser import MapParser
from flyin.scheduler import schedule
from flyin.simulation import Simulator
from flyin.visualizer import RESET, Visualizer, paint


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
