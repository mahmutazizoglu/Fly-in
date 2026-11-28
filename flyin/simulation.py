"""Replay drone plans turn by turn, check every rule, build the output."""

from typing import Optional

from flyin.errors import SimulationError
from flyin.graph import Network
from flyin.models import Connection, Step


class Simulator:
    """Referee of simulation: it checks plans, it does not make them.

    A plan is the list of Steps of one drone: "plan[t]" is where the
    drone is at the end of turn "t" ("plan[0]" is the start hub).
    A drone whose plan is over has been delivered and is not tracked.

    Attributes:
        net: The zone network.
        plans: Drone id -> plan.
    """

    def __init__(self, net: Network, plans: dict[int, list[Step]]) -> None:
        """Store the plans and check that each one starts and ends right.

        Raises:
            SimulationError: if a plan is empty, does not start at the
                start hub or does not end in the end hub.
        """
        self.net: Network = net
        self.plans: dict[int, list[Step]] = plans
        for drone, plan in plans.items():
            if not plan or plan[0] != Step(net.start):
                raise SimulationError(f"D{drone} does not start at the "
                                      f"start hub")
            if plan[-1] != Step(net.end):
                raise SimulationError(f"D{drone} never reaches the end hub")

    @property
    def turns(self) -> int:
        """Number of turns until the last drone is delivered."""
        return max((len(plan) - 1 for plan in self.plans.values()),
                   default=0)

    def run(self) -> list[str]:
        """Check every turn and return one output line per turn."""
        return [self._play_turn(turn) for turn in range(1, self.turns + 1)]

    def _play_turn(self, turn: int) -> str:
        """check all moves of one turn and return its output line."""
        in_zone: dict[str, int] = {}
        on_link: dict[Connection, int] = {}
        moves: list[str] = []
        for drone in sorted(self.plans):
            plan = self.plans[drone]
            if turn >= len(plan):
                continue
            before, after = plan[turn - 1], plan[turn]
            link = self._check_move(drone, turn, before, after)
            if link is not None:
                on_link[link] = on_link.get(link, 0) + 1
            if not after.flying:
                in_zone[after.zone] = in_zone.get(after.zone, 0) + 1
            if after == before:
                continue
            if after.flying and link is not None:
                moves.append(f"D{drone}-{link.name}")
            else:
                moves.append(f"D{drone}-{after.zone}")
        self._check_capacities(turn, in_zone, on_link)
        return " ".join(moves)

    def _check_move(self, drone: int, turn: int,
                    before: Step, after: Step) -> Optional[Connection]:
        """Check one drone's move and return the connection it uses.

        Returns None when the drone uses no connection this turn: it
        waits, or it lands in a restricted zone (the link is already
        free on the landing turn).

        Raises:
            SimulationError: if the move breaks a movement rule.
        """
        where = f"turn {turn}: D{drone}"
        if before.flying:
            if after != Step(before.zone):
                raise SimulationError(
                    f"{where} must land in '{before.zone}'")
            return None
        if after == before:
            return None
        try:
            link = self.net.link(before.zone, after.zone)
        except KeyError:
            raise SimulationError(
                f"{where} '{before.zone}' and '{after.zone}' "
                f"are not connected") from None
        if not self.net.zones[after.zone].enterable:
            raise SimulationError(f"{where} enters blocked '{after.zone}'")
        two_turns: bool = self.net.move_cost(after.zone) == 2
        if after.flying != two_turns:
            raise SimulationError(
                f"{where} entering '{after.zone}' must take "
                f"{2 if two_turns else 1} turn(s)")
        return link

    def _check_capacities(self, turn: int, in_zone: dict[str, int],
                          on_link: dict[Connection, int]) -> None:
        """Check max_drones and max_link_capacity at the end of a turn.

        Raises:
            SimulationError: if a zone or a connection is overful
        """
        for name, count in in_zone.items():
            zone = self.net.zones[name]
            if not zone.unlimited and count > zone.max_drones:
                raise SimulationError(
                    f"turn {turn}: zone '{name}' holds {count} drones "
                    f"(max {zone.max_drones})")
        for link, count in on_link.items():
            if count > link.max_link_capacity:
                raise SimulationError(
                    f"turn {turn}: connectin '{link.name}' used by "
                    f"{count} drones (max {link.max_link_capacity})")
