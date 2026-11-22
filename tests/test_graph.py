"""Unit tests for flyin.graph and flyin.pathfinder (Day 4)."""

from pathlib import Path

import pytest

from flyin.errors import NoPathError
from flyin.graph import Network
from flyin.parser import MapParser
from flyin.pathfinder import distances_to_end, shortest_path


HUBS = "nb_drones: 2\nstart_hub: s 0 0\nend_hub: e 9 9\n"


def network(tmp_path: Path, text: str) -> Network:
    """Parse ``HUBS + text`` and build a Network from it."""
    file = tmp_path / "map.txt"
    file.write_text(HUBS + text, encoding="utf-8")
    return Network(MapParser(str(file)).parse())


def test_example_graph() -> None:
    """Adjacency lists and link lookup on the subject's example."""
    net = Network(MapParser("maps/example.txt").parse())
    assert net.neighbours("hub") == ["roof1", "corridorA"]
    assert net.neighbours("obstacleX") == []
    assert net.link("tunnelB", "corridorA").max_link_capacity == 2
    assert net.move_cost("roof1") == 2
    with pytest.raises(KeyError):
        net.link("hub", "goal")


def test_example_distances() -> None:
    """corridorA route takes 3 turns, roof1 route takes 4."""
    net = Network(MapParser("maps/example.txt").parse())
    dist = distances_to_end(net)
    assert dist["goal"] == 0
    assert dist["tunnelB"] == 1
    assert dist["roof1"] == 2
    assert dist["hub"] == 3
    assert "obstacleX" not in dist
    assert shortest_path(net, dist) == ["hub", "corridorA", "tunnelB", "goal"]


def test_restricted_costs_two(tmp_path: Path) -> None:
    """Entering r costs 2, so s-r-e takes 3 turns, like s-a-b-e."""
    net = network(tmp_path, "hub: r 1 0 [zone=restricted]\nhub: a 1 1\n"
                  "hub: b 2 1\nconnection: s-r\nconnection: r-e\n"
                  "connection: s-a\nconnection: a-b\n"
                  "connection: b-e\n")
    dist = distances_to_end(net)
    assert dist["r"] == 1
    assert dist["s"] == 3
    assert shortest_path(net, dist) == ["s", "r", "e"]


def test_priority_breaks_ties(tmp_path: Path) -> None:
    """Two routes of equal length: the priority one is chosen."""
    net = network(tmp_path, "hub: a 1 0\nhub: p 1 1 [zone=priority]\n"
                  "connection: s-a\nconnection: a-e\n"
                  "connection: s-p\nconnection: p-e\n")
    assert shortest_path(net, distances_to_end(net)) == ["s", "p", "e"]


@pytest.mark.parametrize("text", [
    "",                                                    # no links
    "hub: w 1 0 [zone=blocked]\nconnection: s-w\nconnection: w-e\n",
    "hub: a 1 0\nhub: b 2 0\nconnection: s-a\nconnection: b-e\n",
])
def test_no_path(tmp_path: Path, text: str) -> None:
    """Disconnected maps raise NoPathError."""
    with pytest.raises(NoPathError):
        distances_to_end(network(tmp_path, text))


@pytest.mark.parametrize("hubs", [
    HUBS.replace("s 0 0", "s 0 0 [zone=blocked]"),
    HUBS.replace("e 9 9", "e 9 9 [zone=blocked]"),
])
def test_blocked_hub(tmp_path: Path, hubs: str) -> None:
    """A blocked start or end hub makes the map unsolvable."""
    file = tmp_path / "map.txt"
    file.write_text(hubs + "connection: s-e\n", encoding="utf-8")
    with pytest.raises(NoPathError):
        Network(MapParser(str(file)).parse())
