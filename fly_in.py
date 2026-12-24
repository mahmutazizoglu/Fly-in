"""Entry point: ''python3 fly_in.py <map_file>[--no-color] [--visual]''."""

import os
import sys

from flyin.errors import FlyInError
from flyin.graph import Network
from flyin.parser import MapParser
from flyin.scheduler import schedule
from flyin.simulation import Simulator
from flyin.visualizer import Visualizer

OPTIONS: frozenset[str] = frozenset({"--no-color", "--visual"})
"""Every option the program understands."""


def main(argv: list[str]) -> int:
    """Run the program and return the process exit code."""
    flags = {arg for arg in argv[1:] if arg.startswith("--")}
    files = [arg for arg in argv[1:] if not arg.startswith("--")]
    if len(files) != 1 or not flags <= OPTIONS:
        print(f"usage: {argv[0]} <map_file> [--no-color] [--visual]",
              file=sys.stderr)
        return 1
    try:
        net = Network(MapParser(files[0]).parse())
        plans = schedule(net)
        lines = Simulator(net, plans).run()
    except FlyInError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1
    color = "--no-color" not in flags and sys.stdout.isatty()
    view = Visualizer(net, plans, color)
    visual = "--visual" in flags
    if visual:
        print("\n".join(view.board(0)))
    for turn, line in enumerate(lines, start=1):
        print(view.color_line(turn, line))
        if visual:
            print("\n".join(view.board(turn)))
    print(f"# {len(lines)} turns", file=sys.stderr)
    return 0


def run() -> int:
    """Call main() and turn the last two kind of crash into exit codes.

    BrokenPipeError: the program reading our output stopped early
    (''python3 fly_in.py map | head -1''). KeyboardInterrupt: Ctrl+C.
    """
    try:
        code = main(sys.argv)
        sys.stdout.flush()
    except BrokenPipeError:
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        return 1
    except KeyboardInterrupt:
        print("\ninterrupted", file=sys.stderr)
        return 130
    return code


if __name__ == "__main__":
    sys.exit(run())
