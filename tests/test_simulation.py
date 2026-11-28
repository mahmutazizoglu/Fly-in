"""Unit tests for flyin.simulation (Day 5)."""

from pathlib import Path

import pytest

from flyin.errors import SimulationError
from flyin.graph import Network
from flyin.models import Step
from flyin.parser import MapParser
from flyin.pathfinder import convoy_plans, distances_to_end, shortest_path
from flyin.simulation import Simulator


HUBS = "nb_drones: 2\nstart_hub: s 0 0\nend_hub: e 9 9\n"
LINE = HUBS + ("hub: a 1 0\nhub: b 2 0\n"
               "connection: s-a\nconnection: a-b\nconnection: b-e\n")


def network(tmp_path: Path, text: str) -> Network:
    """Write ``text`` to a map file and build a Network from it."""
    file = tmp_path / "map.txt"
    file.write_text(text, encoding="utf-8")
    return Network(MapParser(str(file)).parse())


def steps(*names: str) -> list[Step]:
    """Build a plan from zone names; ``~r`` means "flying towards r"."""
    return [Step(n[1:], flying=True) if n.startswith("~") else Step(n)
            for n in names]


def test_example_two_drones() -> None:
    """One drone through the restricted roof, one through the corridor."""
    net = Network(MapParser("maps/example.txt").parse())
    plans = {1: steps("hub", "~roof1", "roof1", "roof2", "goal"),
             2: steps("hub", "corridorA", "tunnelB", "goal")}
    sim = Simulator(net, plans)
    assert sim.turns == 4
    assert sim.run() == ["D1-hub-roof1 D2-corridorA",
                         "D1-roof1 D2-tunnelB",
                         "D1-roof2 D2-goal",
                         "D1-goal"]


def test_restricted_queue(tmp_path: Path) -> None:
    """The subject's example: the link is free again on landing turn."""
    net = network(tmp_path, HUBS + "hub: r 1 0 [zone=restricted]\n"
                  "connection: s-r\nconnection: r-e\n")
    plans = {1: steps("s", "~r", "r", "e"),
             2: steps("s", "s", "~r", "r", "e")}
    assert Simulator(net, plans).run() == ["D1-s-r",
                                           "D1-r D2-s-r",
                                           "D1-e D2-r",
                                           "D2-e"]


def test_single_file_column(tmp_path: Path) -> None:
    """A zone left this turn can be entered by another drone this turn."""
    net = network(tmp_path, LINE)
    plans = {1: steps("s", "a", "b", "e"),
             2: steps("s", "s", "a", "b", "e")}
    assert Simulator(net, plans).run() == ["D1-a", "D1-b D2-a",
                                           "D1-e D2-b", "D2-e"]


def test_waiting_drone_is_omitted(tmp_path: Path) -> None:
    """A drone that stays in place does not appear in the line."""
    net = network(tmp_path, LINE)
    plans = {1: steps("s", "a", "a", "b", "e")}
    assert Simulator(net, plans).run() == ["D1-a", "", "D1-b", "D1-e"]


@pytest.mark.parametrize("plans, message", [
    ({1: steps("s", "a", "b", "e"), 2: steps("s", "a", "b", "e")},
     "zone 'a' holds 2 drones"),
    ({1: steps("s", "b", "e")}, "not connected"),
    ({1: steps("a", "b", "e")}, "does not start"),
    ({1: steps("s", "a", "b")}, "never reaches"),
    ({1: steps("s", "~a", "a", "b", "e")}, "must take 1 turn"),
])
def test_rule_violations(tmp_path: Path, plans: dict[int, list[Step]],
                         message: str) -> None:
    """Each broken rule raises SimulationError with a clear message."""
    net = network(tmp_path, LINE)
    with pytest.raises(SimulationError, match=message):
        Simulator(net, plans).run()


def test_link_capacity(tmp_path: Path) -> None:
    """Two drones on a capacity-1 link, even if the zone has room."""
    net = network(tmp_path, HUBS + "hub: a 1 0 [max_drones=2]\n"
                  "connection: s-a\nconnection: a-e\n")
    plans = {1: steps("s", "a", "e"), 2: steps("s", "a", "e")}
    with pytest.raises(SimulationError, match="'s-a' used by 2"):
        Simulator(net, plans).run()


def test_swap_uses_link_twice(tmp_path: Path) -> None:
    """Two drones swapping zones both use the same link in one turn."""
    net = network(tmp_path, LINE)
    plans = {1: steps("s", "s", "a", "b", "e"),
             2: steps("s", "a", "b", "a", "b", "e")}
    with pytest.raises(SimulationError, match="'a-b' used by 2"):
        Simulator(net, plans).run()


def test_restricted_rules(tmp_path: Path) -> None:
    """A restricted zone needs 2 turns and no waiting on the link."""
    net = network(tmp_path, HUBS + "hub: r 1 0 [zone=restricted]\n"
                  "hub: w 2 0 [zone=blocked]\n"
                  "connection: s-r\nconnection: r-e\nconnection: s-w\n")
    bad = [({1: steps("s", "r", "e")}, "must take 2 turn"),
           ({1: steps("s", "~r", "~r", "r", "e")}, "must land in 'r'"),
           ({1: steps("s", "~r", "s", "~r", "r", "e")}, "must land"),
           ({1: steps("s", "w", "s", "~r", "r", "e")}, "blocked 'w'")]
    for plans, message in bad:
        with pytest.raises(SimulationError, match=message):
            Simulator(net, plans).run()


def test_no_drones(tmp_path: Path) -> None:
    """With no plans there is nothing to simulate."""
    assert Simulator(network(tmp_path, LINE), {}).run() == []


def test_convoy_plans(tmp_path: Path) -> None:
    """Drone n waits n turns at the start, then flies the whole path."""
    net = network(tmp_path, HUBS + "hub: r 1 0 [zone=restricted]\n"
                  "connection: s-r\nconnection: r-e\n")
    plans = convoy_plans(net, ["s", "r", "e"])
    assert plans == {1: steps("s", "~r", "r", "e"),
                     2: steps("s", "s", "~r", "r", "e")}


def test_convoy_on_example_is_valid() -> None:
    """The convoy passes the referee on the subject's example."""
    net = Network(MapParser("maps/example.txt").parse())
    plans = convoy_plans(net, shortest_path(net, distances_to_end(net)))
    lines = Simulator(net, plans).run()
    assert len(lines) == 7
    assert lines[0] == "D1-corridorA"
    assert lines[-1] == "D5-goal"
