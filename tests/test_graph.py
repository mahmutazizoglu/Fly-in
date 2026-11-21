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
