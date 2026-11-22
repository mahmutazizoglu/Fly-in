"""Entry point: ''python3 fly_in.py <map_file>''."""

import sys

from flyin.errors import FlyInError
from flyin.graph import Network
from flyin.parser import MapParser
from flyin.pathfinder import distances_to_end, shortest_path


def main(argv: list[str]) -> int:
    """Run the program and return the process exit code."""
    if len(argv) != 2:
        print(f"usage: {argv[0]} <map_file>", file=sys.stderr)
        return 1
    try:
        data = MapParser(argv[1]).parse()
        net = Network(data)
        dist = distances_to_end(net)
        path = shortest_path(net, dist)
        print(f"{data.nb_drones} drones, {len(data.zones)} zones, "
              f"start={data.start}, end={data.end}")
        for zone in data.zones.values():
            print(f" {zone.name:<12} {zone.zone_type.value:<10} "
                  f"max={zone.max_drones} color={zone.color}")
        print(f"{len(data.connections)} connections")
        for link in data.connections:
            print(f" {link.name:<22} capacity={link.max_link_capacity}")
        print(f"shortest path ({dist[net.start]} turns): "
              + " -> ".join(path))
    except FlyInError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
