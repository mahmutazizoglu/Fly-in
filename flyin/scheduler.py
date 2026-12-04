"""Plan every drone through space-time with A-star and reservations."""

import heapq
from typing import Iterator, Optional

from flyin.errors import SimulationError
from flyin.graph import Network
from flyin.models import Step, ZoneType
from flyin.pathfinder import distances_to_end
from flyin.reservations import ReservationTable

Node = tuple[str, int]
"""A point in space-time: (zone name, turn number)."""


def schedule(net: Network) -> dict[int, list[Step]]:
    """Plan the drones one after another, each around the earlier ones.

    Drone 1 gets the fastest route on an empty map. its route  is booked
    in the reservation table, then drone 2 gets the fastest route that
    only uses free slots , and so on ("prioritized planning").
    """
    dist = distances_to_end(net)
    table = ReservationTable(net)
    plans: dict[int, list[Step]] = {}
    for drone in range(1, net.nb_drones + 1):
        plan = plan_drone(net, dist, table)
        table.reserve(plan)
        plans[drone] = plan
    return plans


def plan_drone(net: Network, dist: dict[str, int],
               table: ReservationTable) -> list[Step]:
    """A-star from (start, 0) to the end hub at the earliest free turn.
    out of the heap is the earliest possible arrival. When two nodes are
    equally good, the one in a priority zone is taken first

    The cost of a node (zone, turn) is its turn, and ``dist[zone]`` is a
    lower bound of turns still needed, so the first end node taken
    out of the heap is the earliest possieble arrival.

    Raises:
        SimulationError: if no route exists (cannot happen: waiting at
            the start until every other drone is delivered always works).
    """
    limit = table.last_turn + dist[net.start]
    start: Node = (net.start, 0)
    parent: dict[Node, Optional[Node]] = {start: None}
    heap: list[tuple[int, int, bool, str]] = [
        (dist[net.start], 0, False, net.start)]
    while heap:
        _, turn, _, zone = heapq.heappop(heap)
        if zone == net.end:
            return _build_plan(parent, (zone, turn))
        for node in _moves(net, table, zone, turn):
            nxt, arrive = node
            if node in parent or nxt not in dist:
                continue
            if arrive + dist[nxt] > limit:
                continue
            parent[node] = (zone, turn)
            not_priority = net.zones[nxt].zone_type is not ZoneType.PRIORITY
            heapq.heappush(heap,
                           (arrive + dist[nxt], arrive, not_priority, nxt))
    raise SimulationError("no free route found for a drone")


def _moves(net: Network, table: ReservationTable,
           zone: str, turn: int) -> Iterator[Node]:
    """Yield every node reachable from (zone, turn) with one action."""
    if table.zone_free(zone, turn + 1):
        yield zone, turn + 1
    for nxt in net.neighbours(zone):
        if not net.zones[nxt].enterable:
            continue
        if not table.link_free(net.link(zone, nxt), turn + 1):
            continue
        arrive = turn + net.move_cost(nxt)
        if table.zone_free(nxt, arrive):
            yield nxt, arrive


def _build_plan(parent: dict[Node, Optional[Node]], last: Node) -> list[Step]:
    """Walk the parent links back from ``last`` and return the plan."""
    plan: list[Step] = []
    node: Optional[Node] = last
    while node is not None:
        zone, turn = node
        before = parent[node]
        plan.append(Step(zone))
        if before is not None and turn - before[1] == 2:
            plan.append(Step(zone, flying=True))
        node = before
    plan.reverse()
    return plan
