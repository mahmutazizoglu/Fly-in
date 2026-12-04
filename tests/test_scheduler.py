"""Unit tests for flyin.scheduler (Day 6)."""

from pathlib import Path

import pytest

from flyin.graph import Network
from flyin.models import Step
from flyin.parser import MapParser
from flyin.pathfinder import distances_to_end
from flyin.reservations import ReservationTable
from flyin.scheduler import plan_drone, schedule
from flyin.simulation import Simulator


def network(tmp_path: Path, text: str) -> Network:
    """Write ``text`` to a map file and build a Network from it."""
    file = tmp_path / "map.txt"
    file.write_text(text, encoding="utf-8")
    return Network(MapParser(str(file)).parse())


def steps(*names: str) -> list[Step]:
    """Build a plan from zone names; ``~r`` means "flying towards r"."""
    return [Step(n[1:], flying=True) if n.startswith("~") else Step(n)
            for n in names]


FORK = ("nb_drones: 4\nstart_hub: s 0 0\nend_hub: e 2 0\n"
        "hub: a 1 1\nhub: b 1 -1\n"
        "connection: s-a\nconnection: s-b\n"
        "connection: a-e\nconnection: b-e\n")


def test_first_drone_takes_shortest_path() -> None:
    """On an empty table the plan is the Day 4 shortest path."""
    net = Network(MapParser("maps/example.txt").parse())
    table = ReservationTable(net)
    plan = plan_drone(net, distances_to_end(net), table)
    assert plan == steps("hub", "corridorA", "tunnelB", "goal")


def test_restricted_move_takes_two_steps(tmp_path: Path) -> None:
    """Entering a restricted zone gives a flying step then a landing."""
    net = network(tmp_path, "nb_drones: 2\nstart_hub: s 0 0\n"
                  "end_hub: e 2 0\nhub: r 1 0 [zone=restricted]\n"
                  "connection: s-r\nconnection: r-e\n")
    assert schedule(net) == {1: steps("s", "~r", "r", "e"),
                             2: steps("s", "s", "~r", "r", "e")}


def test_fork_uses_both_branches(tmp_path: Path) -> None:
    """Two branches: two drones arrive per turn (convoy needed 5)."""
    net = network(tmp_path, FORK)
    plans = schedule(net)
    assert plans[1] == steps("s", "a", "e")
    assert plans[2] == steps("s", "b", "e")
    assert Simulator(net, plans).turns == 3


def test_drone_waits_inside_a_zone(tmp_path: Path) -> None:
    """When the next zone is full, the drone waits where it is."""
    net = network(tmp_path, "nb_drones: 2\nstart_hub: s 0 0\n"
                  "end_hub: e 3 0\nhub: a 1 0 [max_drones=2]\n"
                  "hub: b 2 0\nconnection: s-a [max_link_capacity=2]\n"
                  "connection: a-b\nconnection: b-e\n")
    plans = schedule(net)
    assert plans[2] == steps("s", "a", "a", "b", "e")
    assert Simulator(net, plans).turns == 4


def test_priority_zone_wins_a_tie(tmp_path: Path) -> None:
    """Two equally short routes: the one through the priority zone wins."""
    net = network(tmp_path, "nb_drones: 1\nstart_hub: s 0 0\n"
                  "end_hub: e 2 0\nhub: a 1 1\n"
                  "hub: b 1 -1 [zone=priority]\n"
                  "connection: s-a\nconnection: s-b\n"
                  "connection: a-e\nconnection: b-e\n")
    assert schedule(net) == {1: steps("s", "b", "e")}


@pytest.mark.parametrize("path, turns", [
    ("maps/example.txt", 5),
    ("maps/valid/restricted_queue.txt", 4),
    ("maps/valid/single_file.txt", 5),
])
def test_schedule_passes_the_referee(path: str, turns: int) -> None:
    """Every plan made by the scheduler is accepted by the Simulator."""
    net = Network(MapParser(path).parse())
    assert len(Simulator(net, schedule(net)).run()) == turns
