"""Compare our turn counts with the optimum given by the subject."""

import sys
import time

from flyin.errors import FlyInError
from flyin.graph import Network
from flyin.parser import MapParser
from flyin.scheduler import schedule
from flyin.simulation import Simulator

OPTIMUM: dict[str, int] = {
    "easy/01_linear_path.txt": 4,
    "easy/02_simple_fork.txt": 4,
    "easy/03_basic_capacity.txt": 4,
    "medium/01_dead_end_trap.txt": 8,
    "medium/02_circular_loop.txt": 10,
    "medium/03_priority_puzzle.txt": 6,
    "hard/01_maze_nightmare.txt": 13,
    "hard/02_capacity_hell.txt": 16,
    "hard/03_ultimate_challenge.txt": 26,
    "challenger/01_the_impossible_dream.txt": 43,
}
"""Map file (under maps/subject/) -> optimal number of turns."""

LIMIT: float = 1.25
"""The subject requires at most 1.25 x the optimum on every map."""


def count_turns(path: str) -> int:
    """Plan and check every drone on one map, return the number of turns."""
    net = Network(MapParser(path).parse())
    return len(Simulator(net, schedule(net)).run())


def main() -> int:
    """Print one line per map and return 1 if a map is over the limit."""
    failed = False
    print(f"{'map':<40} {'turns':>5} {'best':>5} {'ratio':>6} {'time':>8}")
    for name, best in OPTIMUM.items():
        start = time.perf_counter()
        try:
            turns = count_turns(f"maps/subject/{name}")
        except FlyInError as err:
            print(f"{name:<40} Error: {err}")
            failed = True
            continue
        ms = (time.perf_counter() - start) * 1000
        ratio = turns / best
        mark = "optimal" if turns <= best else ""
        if ratio > LIMIT:
            mark = "TOO SLOW"
            failed = True
        print(f"{name:<40} {turns:>5} {best:>5} {ratio:>6.2f} "
              f"{ms:>6.0f}ms  {mark}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
