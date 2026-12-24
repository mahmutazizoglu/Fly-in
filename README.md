*This project has been created as part of the 42 curriculum by maazizog.*

# Fly-in

## Description

Fly-in moves a fleet of drones from a start hub to an end hub through a network
of zones, in as few turns as possible.

The network is read from a map file. Zones can be **normal** (1 turn to enter),
**restricted** (2 turns to enter), **priority** (1 turn, preferred when routes
are equally fast) or **blocked** (never entered). Zones can hold a limited
number of drones (`max_drones`), and connections let a limited number of drones
cross at the same time (`max_link_capacity`). The start and end hubs have no
limit.

The program:

1. **parses** the map and reports any error with its line number,
2. **plans** a route for every drone, turn by turn, so that no zone or
   connection is ever over capacity,
3. **checks** every planned move again with an independent simulator,
4. **prints** one line per turn in the subject's format, with optional colors
   and a turn-by-turn view of where every drone is.

On all ten maps given with the subject, the result is the **optimal** number of
turns (see [Benchmarks](#benchmarks)).

## Instructions

Requirements: Python 3.10 or newer. Only the standard library is used to run
the program; `flake8`, `mypy` and `pytest` are needed for the checks.

```
python3 -m venv .venv            # optional, recommended
source .venv/bin/activate
make install                     # pip install -r requirements.txt
```

Run:

```
python3 fly_in.py <map_file> [--no-color] [--visual]
make run MAP=maps/example.txt    # MAP defaults to maps/example.txt
make visual MAP=maps/example.txt # same, with the board view
```

| Option | Effect |
|---|---|
| `--visual` | print where every drone is before turn 1 and after every turn |
| `--no-color` | never print colors (colors are also off when the output is not a terminal) |

The move lines go to standard output. The turn count (`# N turns`) and error
messages go to standard error, so `python3 fly_in.py map > out.txt` writes only
the moves. On an invalid map the program prints one line `Error: ...` and exits
with code 1.

Other Makefile rules:

| Rule | What it does |
|---|---|
| `make lint` | `flake8 .` and `mypy` with the flags required by the subject |
| `make lint-strict` | `flake8 .` and `mypy . --strict` |
| `make test` | run the unit tests (pytest) |
| `make bench` | run the subject's 10 maps and compare with the optimum |
| `make errors` | run every map in `maps/errors/` and show its error message |
| `make valid` | run every map in `maps/valid/` |
| `make debug` | run under the Python debugger `pdb` |
| `make clean` | remove `__pycache__`, `.mypy_cache` and `.pytest_cache` |

## Example

Input (`maps/example.txt`, the subject's example):

```
nb_drones: 5
start_hub: hub 0 0 [color=green]
end_hub: goal 10 10 [color=yellow]
hub: roof1 3 4 [zone=restricted color=red]
hub: roof2 6 2 [zone=normal color=blue]
hub: corridorA 4 3 [zone=priority color=green max_drones=2]
hub: tunnelB 7 4 [zone=normal color=red]
hub: obstacleX 5 5 [zone=blocked color=gray]
connection: hub-roof1
connection: hub-corridorA
connection: roof1-roof2
connection: roof2-goal
connection: corridorA-tunnelB [max_link_capacity=2]
connection: tunnelB-goal
```

Output of `python3 fly_in.py maps/example.txt`:

```
D1-corridorA D2-hub-roof1
D1-tunnelB D2-roof1 D3-corridorA D4-hub-roof1
D1-goal D2-roof2 D3-tunnelB D4-roof1 D5-corridorA
D2-goal D3-goal D4-roof2 D5-tunnelB
D4-goal D5-goal
# 5 turns
```

`D2-hub-roof1` means D2 is still on the connection towards the restricted zone
`roof1` (the first of its two turns). 5 turns is optimal here. `goal` can only
be entered from `tunnelB` or `roof2`, and each holds one drone, so each lets at
most one drone into `goal` per turn. Through `tunnelB` the first arrival is on
turn 3, through `roof2` on turn 4. By turn 4 at most 2 + 1 = 3 drones can be
delivered, so 5 drones need at least 5 turns.

An invalid map:

```
$ python3 fly_in.py maps/errors/unknown_zone.txt
Error: line 4: unknown zone 'x'
```

## Algorithm

### 1. Shortest distances (Dijkstra)

`flyin/pathfinder.py` runs **Dijkstra's algorithm backwards from the end hub**.
The result is, for every zone, the minimum number of turns needed to reach the
end if the drone were alone (entering a restricted zone costs 2, any other zone
1, blocked zones are skipped). One run gives the distance for every zone at
once. If the start hub gets no distance, the end cannot be reached, and the
program stops with `Error: no path ...`.

### 2. Planning in space and time (prioritized A-star)

Drones get in each other's way, so a route on the map alone is not enough: we
also need to know **when** each drone is where. `flyin/scheduler.py` plans in a
**time-expanded graph**: a state is a pair *(zone, turn)*. From *(z, t)* a drone
can wait (*(z, t+1)*), move to a neighbour (*(n, t+1)*), or start a 2-turn move
into a restricted zone (*(r, t+2)*).

The drones are planned **one after another** ("prioritized planning"):

1. Drone 1 gets the fastest route on an empty map.
2. Its route is written into a **reservation table**
   (`flyin/reservations.py`): which zone holds how many drones at the end of
   each turn, and which connection is used by how many drones during each turn.
3. Drone 2 gets the fastest route that only uses slots that are still free, and
   so on.

Each search is an **A-star search**. The cost of a state is its turn, and the
Dijkstra distance from step 1 is the heuristic: it never overestimates the turns
still needed, so the first time the end hub comes out of the priority queue is
the earliest possible arrival for that drone. A drone can always wait at the
start (no limit there), so every drone gets a route.

When two states are equally good, the one in a **priority zone** is taken first
(an extra value in the heap tuple). This never makes a drone slower; it only
decides ties.

### 3. Independent check (simulation)

`flyin/simulation.py` does not plan anything. It replays all the plans turn by
turn and checks every rule again: moves only along connections, never into a
blocked zone, 2 turns into restricted zones, zone and connection capacities.
It also builds the output lines. A planning bug would raise an error here
instead of printing a wrong solution.

### Why it is optimal on the subject maps, and its limit

The subject maps are limited by **bottlenecks** (zones with `max_drones=1`,
connections with `max_link_capacity=1`). Each drone takes the earliest free
slot through each bottleneck, so no slot is ever left empty while a drone could
use it, and the drones come out as fast as the bottlenecks allow. On the
challenger map, for example, the first drone needs 19 turns and then exactly one
drone arrives per turn: 19 + 24 = 43, the optimum given in the subject.

Prioritized planning is a **heuristic**, not an exact solver: on a map built so
that an early drone's best route blocks a later drone's only route, it can be
slower than optimal. An exact solver (all drones searched together) grows
exponentially with the number of drones; ours grows roughly linearly.

### Complexity

With V zones, E connections, D drones and T the number of turns:

- Dijkstra: O((V + E) log V), once.
- One drone's A-star: at most V × T states, each with up to (degree + 1)
  successors: O((V + E) · T · log(V · T)).
- Whole schedule: D searches, so O(D · (V + E) · T · log(V · T)). In practice
  the heuristic keeps the searches small: every subject map takes under 10 ms,
  500 drones on a small map about 0.4 s.

### Code structure

| File | Role |
|---|---|
| `fly_in.py` | command line, options, error handling |
| `flyin/errors.py` | `FlyInError` and its subclasses `ParseError`, `NoPathError`, `SimulationError` |
| `flyin/models.py` | data classes: `ZoneType`, `Zone`, `Connection`, `MapData`, `Step` |
| `flyin/parser.py` | `MapParser`: map file → `MapData`, with line-numbered errors |
| `flyin/graph.py` | `Network`: neighbours, connections, move costs |
| `flyin/pathfinder.py` | Dijkstra distances to the end hub |
| `flyin/reservations.py` | `ReservationTable`: booked zones and connections per turn |
| `flyin/scheduler.py` | prioritized A-star planning of every drone |
| `flyin/simulation.py` | `Simulator`: checks the plans and builds the output |
| `flyin/visualizer.py` | colors and the board view |
| `bench.py` | compares our turns with the subject's optimum |

The project is fully typed (`mypy --strict` passes) and every module is built
around classes or small pure functions.

## Visual representation

- **Colors.** Each move is printed in the color of the zone the drone goes to,
  using the `color=` value from the map (ANSI terminal colors, 20 color names
  known; an unknown color such as `rainbow` is printed without color instead of
  failing). You can follow one drone down the screen by its color, and see at a
  glance which moves go into restricted (red) or priority (green) zones in the
  example map.
- **Board view (`--visual`).** Before turn 1 and after every turn, a block lists
  every zone that holds drones, how full it is (`corridorA (1/2): D3`), the
  drones still flying towards a restricted zone (`flying to roof1: D4`), and how
  many drones are delivered. Waiting drones do not appear in the move lines at
  all; the board shows them, which makes the capacity rules visible.
- **Safe for files and scripts.** Colors are only printed when the output goes
  to a terminal, and `--no-color` turns them off. The move lines keep exactly
  the subject's format either way.

Part of `make visual`:

```
== turn 1: 0/5 delivered
   hub: D3 D4 D5
   flying to roof1: D2
   corridorA (1/2): D1
D1-tunnelB D2-roof1 D3-corridorA D4-hub-roof1
== turn 2: 0/5 delivered
   hub: D5
   roof1 (1/1): D2
   flying to roof1: D4
   corridorA (1/2): D3
   tunnelB (1/1): D1
```

## Benchmarks

`make bench` on the subject's maps (each takes under 10 ms):

| Map | Drones | Our turns | Optimum |
|---|---|---|---|
| easy/01 linear path | 2 | 4 | 4 |
| easy/02 simple fork | 4 | 4 | 4 |
| easy/03 basic capacity | 4 | 4 | 4 |
| medium/01 dead end trap | 5 | 8 | 8 |
| medium/02 circular loop | 6 | 10 | 10 |
| medium/03 priority puzzle | 5 | 6 | 6 |
| hard/01 maze nightmare | 8 | 13 | 13 |
| hard/02 capacity hell | 12 | 16 | 16 |
| hard/03 ultimate challenge | 15 | 26 | 26 |
| challenger: the impossible dream | 25 | 43 | 43 |

## Tests

`make test` runs 307 tests: the parser (every error case reports the right
line), the graph and Dijkstra, the simulator's rules, the reservation table and
the planner, the visual output, the command line, the 10 benchmark maps (each
must stay at its optimum), edge cases (one drone, a restricted end hub, 500
drones), and 200 random maps whose schedules must all pass the simulator.

## Resources

- Dijkstra's algorithm: E. W. Dijkstra, "A note on two problems in connexion
  with graphs", *Numerische Mathematik* 1, 1959;
  [Wikipedia](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm).
- A-star search: Hart, Nilsson and Raphael, "A Formal Basis for the Heuristic
  Determination of Minimum Cost Paths", 1968;
  [Red Blob Games, Introduction to A\*](https://www.redblobgames.com/pathfinding/a-star/introduction.html).
- Multi-agent pathfinding and cooperative (prioritized) planning: D. Silver,
  "Cooperative Pathfinding", AIIDE 2005.
- Python documentation: [`heapq`](https://docs.python.org/3/library/heapq.html),
  [`dataclasses`](https://docs.python.org/3/library/dataclasses.html),
  [`enum`](https://docs.python.org/3/library/enum.html),
  [`re`](https://docs.python.org/3/library/re.html),
  [`typing`](https://docs.python.org/3/library/typing.html),
  [signal: note on SIGPIPE](https://docs.python.org/3/library/signal.html#note-on-sigpipe).
- [mypy documentation](https://mypy.readthedocs.io/),
  [flake8](https://flake8.pycqa.org/), [pytest](https://docs.pytest.org/).
- ANSI escape codes: [Wikipedia](https://en.wikipedia.org/wiki/ANSI_escape_code).

### How AI was used

I used Claude (Anthropic) as a tutor for the whole project:

- **Planning:** splitting the project into ten daily steps and choosing the
  architecture (parser, graph, planner, simulator, visualizer as separate
  modules) and the algorithm (Dijkstra + prioritized A-star with a reservation
  table).
- **Learning:** explanations of Python concepts I did not know (type hints,
  `Optional`, dataclasses, `heapq`, generators, `assert` versus
  `try`/`except`, regular expressions, pipes), and practice questions for the
  evaluation.
- **Checking:** Claude ran the benchmarks and an independent checker on the
  subject maps, and tried unusual inputs that led to the Day 9 robustness
  fixes.

I can explain every file and every design choice of this repository.