"""Entry point: ''python3 fly_in.py <map_file>''."""

import sys

from flyin.errors import FlyInError
from flyin.graph import Network
from flyin.parser import MapParser
from flyin.pathfinder import convoy_plans, distances_to_end, shortest_path
from flyin.simulation import Simulator


def main(argv: list[str]) -> int:
    """Run the program and return the process exit code."""
    if len(argv) != 2:
        print(f"usage: {argv[0]} <map_file>", file=sys.stderr)
        return 1
    try:
        net = Network(MapParser(argv[1]).parse())
        path = shortest_path(net, distances_to_end(net))
        lines = Simulator(net, convoy_plans(net, path)).run()
    except FlyInError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    print(f"# {len(lines)} turns", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
