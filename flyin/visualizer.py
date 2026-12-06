"""Colored terminal view of the drones, using each zone's color."""

from typing import Optional

from flyin.graph import Network
from flyin.models import Step

RESET: str = "\033[0m"
"""ANSI escape code switches the color back to normal."""

COLORS: dict[str, str] = {
    "black": "30", "red": "31", "green": "32", "yellow": "33",
    "blue": "34", "magenta": "35", "purple": "35", "cyan": "36",
    "white": "37", "gray": "90", "grey": "90",
    "orange": "38;5;208", "brown": "38;5;130", "crimson": "38;5;161",
    "darkred": "38;5;88", "maroon": "38;5;52", "gold": "38;5;220",
    "lime": "38;5;118", "violet": "38;5;177", "pink": "38;5;213",
}
"""Color name -> ANSI code. Names that are not here are printed plain."""


def paint(text: str, color: Optional[str]) -> str:
    """Return ``text`` wrapped in the ANSI code of ``color``.

    Any single word is a valid color in a map, so an unknown color is
    not an error: the text is just returned without a color.
    """
    if color is None:
        return text
    code = COLORS.get(color.lower())
    if code is None:
        return text
    return f"\033[{code}m{text}{RESET}"


class Visualizer:
    """Adds colors to the output lines of finished simulation.

    Attributes:
        net: The zone network (zone colors come from here).
        plans: Drone id -> plan, the same plans the simulator checked.
        color: False turns every color off (``--no-color``).
    """

    def __init__(self, net: Network, plans: dict[int, list[Step]],
                 color: bool = True) -> None:
        """Store what we need to draw."""
        self.net: Network = net
        self.plans: dict[int, list[Step]] = plans
        self.color: bool = color

    def _paint(self, text: str, zone_name: str) -> str:
        """Paint ``text`` in the color of one zone (if colors are on)."""
        if not self.color:
            return text
        return paint(text, self.net.zones[zone_name].color)

    def color_line(self, turn: int, line: str) -> str:
        """Color each move of one output line like the zone it goes to.

        The words of the line stay exactly the same, only colors are
        added. ``D3-roof1`` is painted in roof1's color; a drone still
        flying (``D3-hub-roof1``) in the color of the zone it flies to.
        """
        words: list[str] = []
        for word in line.split():
            drone = int(word[1:word.index("-")])
            target = self.plans[drone][turn].zone
            words.append(self._paint(word, target))
        return " ".join(words)
