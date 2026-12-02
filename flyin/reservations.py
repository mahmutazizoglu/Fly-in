"""Remember which zones and links are already taken at which turn."""

from flyin.graph import Network
from flyin.models import Connection, Step


class ReservationTable:
    """Space-time bookings of the drones that are already planned.

    A zone is booked at turn ``t`` by every drone standing in it at the
    END of turn ``t``. A link is booked at turn ``t`` by every drone that
    STARTS crossing it during turn ``t``. These are exactly the counts
    the Simulator checks, so a plan that only uses free slots is legal.

    Attributes:
        net: The zone network.
        last_turn: The turn at which the last booked drone arrives.
    """

    def __init__(self, net: Network) -> None:
        """Start with an empty table: nothing is booked yet."""
        self.net: Network = net
        self.last_turn: int = 0
        self._zones: dict[tuple[str, int], int] = {}
        self._links: dict[tuple[Connection, int], int] = {}

    def zone_free(self, name: str, turn: int) -> bool:
        """Can one more drone stand in zone ``name`` at end of ``turn``?"""
        zone = self.net.zones[name]
        if zone.unlimited:
            return True
        return self._zones.get((name, turn), 0) < zone.max_drones

    def link_free(self, link: Connection, turn: int) -> bool:
        """can one more drone start crossing ``link`` during ``turn``?"""
        return self._links.get((link, turn), 0) < link.max_link_capacity

    def reserve(self, plan: list[Step]) -> None:
        """Book every zone and link that ``plan`` uses."""
        for turn, step in enumerate(plan):
            if not step.flying:
                key = (step.zone, turn)
                self._zones[key] = self._zones.get(key, 0) + 1
            if turn == 0:
                continue
            before = plan[turn - 1]
            if before != step and not before.flying:
                link = (self.net.link(before.zone, step.zone), turn)
                self._links[link] = self._links.get(link, 0) + 1
        self.last_turn = max(self.last_turn, len(plan) - 1)
