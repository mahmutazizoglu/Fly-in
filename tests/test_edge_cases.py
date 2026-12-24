"""Unusual but valid maps, and many random maps (Day 9)."""

import random
from pathlib import Path

import pytest

from flyin.errors import NoPathError
from flyin.graph import Network
from flyin.parser import MapParser
from flyin.pathfinder import distances_to_end
from flyin.scheduler import schedule
from flyin.simulation import Simulator


def network(tmp_path: Path, text: str) -> Network:
    """Write ``text`` to a map file and build a Network from it."""
    file = tmp_path / "map.txt"
    file.write_text(text, encoding="utf-8")
    return Network(MapParser(str(file)).parse())


def turns(path: str) -> int:
    """Plan and check every drone on one map file, return the turns."""
    net = Network(MapParser(path).parse())
    return len(Simulator(net, schedule(net)).run())


@pytest.mark.parametrize("path, expected", [
    ("maps/valid/one_drone.txt", 1),
    ("maps/valid/direct_link.txt", 1),
    ("maps/valid/restricted_end.txt", 3),
    ("maps/stress/many_drones.txt", 502),
])
def test_edge_case_map(path: str, expected: int) -> None:
    """Each edge-case map is solved, checked, in the expected turns."""
    assert turns(path) == expected


def random_map(rng: random.Random) -> str:
    """Build the text of a small random map (it may have no path)."""
    size = rng.randint(2, 8)
    end_type = rng.choice(["normal", "restricted"])
    lines = [f"nb_drones: {rng.randint(1, 6)}",
             "start_hub: z0 0 0",
             f"end_hub: z{size - 1} {size} 0 [zone={end_type}]"]
    types = ["normal", "normal", "restricted", "priority", "blocked"]
    for i in range(1, size - 1):
        lines.append(f"hub: z{i} {i} {rng.randint(-3, 3)} "
                     f"[zone={rng.choice(types)} "
                     f"max_drones={rng.randint(1, 3)}]")
    pairs = [(a, b) for a in range(size) for b in range(a + 1, size)]
    for a, b in rng.sample(pairs, rng.randint(1, len(pairs))):
        lines.append(f"connection: z{a}-z{b} "
                     f"[max_link_capacity={rng.randint(1, 2)}]")
    return "\n".join(lines) + "\n"


@pytest.mark.parametrize("seed", range(200))
def test_random_map(tmp_path: Path, seed: int) -> None:
    """The Simulator accepts the schedule of any solvable random map."""
    try:
        net = network(tmp_path, random_map(random.Random(seed)))
        plans = schedule(net)
    except NoPathError:
        return
    lines = Simulator(net, plans).run()
    assert len(plans) == net.nb_drones
    assert len(lines) >= distances_to_end(net)[net.start]
