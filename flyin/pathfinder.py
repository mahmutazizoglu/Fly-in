"""Shortest paths on the Network, ignoring the other drones."""

import heapq

from flyin.errors import NoPathError
from flyin.graph import Network
from flyin.models import Step, ZoneType


def distances_to_end(net: Network) -> dict[str, int]:
    """Dijkstra from the end hub: minimum turns from each zone to the end.

    Zones that cannot reach the end (or are blocked) are left out.

    Raises:
        NoPathError: if the start hub cannot reach the end hub.
    """
    dist: dict[str, int] = {net.end: 0}
    heap: list[tuple[int, str]] = [(0, net.end)]
    while heap:
        turns, name = heapq.heappop(heap)
        if turns > dist[name]:
            continue
        step: int = net.move_cost(name)
        for prev in net.neighbours(name):
            if not net.zones[prev].enterable:
                continue
            new_turns: int = turns + step
            if prev not in dist or new_turns < dist[prev]:
                dist[prev] = new_turns
                heapq.heappush(heap, (new_turns, prev))
    if net.start not in dist:
        raise NoPathError(
            f"no path from '{net.start}' to '{net.end}'")
    return dist


def shortest_path(net: Network, dist: dict[str, int]) -> list[str]:
    """Follow ``dist`` downhill from the start to the end hub.

    When two next zones are equally good, a priority zone wins.
    """
    path: list[str] = [net.start]
    here: str = net.start
    while here != net.end:
        options: list[str] = [
            nxt for nxt in net.neighbours(here)
            if nxt in dist
            and dist[nxt] + net.move_cost(nxt) == dist[here]]
        options.sort(key=lambda name: (
            net.zones[name].zone_type is not ZoneType.PRIORITY))
        here = options[0]
        path.append(here)
    return path


def convoy_plans(net: Network, path: list[str]) -> dict[int, list[Step]]:
    """Send every drone along ''path'', one drone leaving per turn.

    Simple and always valid: each drone is exactly one turn behind the
    previous one, so no zone or link is ever shared. Slow, because only
    one path is used (a smarter scheduler replaces this soon)
    """
    route: list[Step] = []
    for zone in path[1:]:
        if net.move_cost(zone) == 2:
            route.append(Step(zone, flying=True))
        route.append(Step(zone))
    plans: dict[int, list[Step]] = {}
    for drone in range(1, net.nb_drones + 1):
        plans[drone] = [Step(net.start)] * drone + route
    return plans
