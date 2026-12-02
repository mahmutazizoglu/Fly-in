"""Unit tests for flyin.reservations."""

from pathlib import Path

from flyin.graph import Network
from flyin.models import Step
from flyin.parser import MapParser
from flyin.reservations import ReservationTable


MAP = ("nb_drones: 2\nstart_hub: s 0 0\nend_hub: e 9 9\n"
       "hub: a 1 0 [max_drones=2]\nhub: r 2 0 [zone=restricted]\n"
       "connection: s-a\nconnection: a-r\nconnection: r-e\n")


def table(tmp_path: Path) -> ReservationTable:
    """An empty table on a small map: s - a(max 2) - r(restricted) - e."""
    file = tmp_path / "map.txt"
    file.write_text(MAP, encoding="utf-8")
    return ReservationTable(Network(MapParser(str(file)).parse()))


def test_empty_table_is_free(tmp_path: Path) -> None:
    """Before any booking, everything is free."""
    res = table(tmp_path)
    link = res.net.link("s", "a")
    assert res.zone_free("a", 1) and res.link_free(link, 1)
    assert res.last_turn == 0


def test_zone_capacity(tmp_path: Path) -> None:
    """Zone a holds 2 drones; it is full only after the second booking."""
    res = table(tmp_path)
    res.reserve([Step("s"), Step("a"), Step("a")])
    assert res.zone_free("a", 1) and res.zone_free("a", 2)
    res.reserve([Step("s"), Step("a")])
    assert not res.zone_free("a", 1)
    assert res.zone_free("a", 2)
    assert res.zone_free("a", 3)
    assert res.zone_free("s", 0)
    assert res.last_turn == 2


def test_link_booked_on_departure_only(tmp_path: Path) -> None:
    """A link is booked on the turn the move starts, not on landing."""
    res = table(tmp_path)
    res.reserve([Step("s"), Step("a"), Step("r", flying=True), Step("r"),
                 Step("e")])
    sa = res.net.link("s", "a")
    ar = res.net.link("a", "r")
    re = res.net.link("r", "e")
    assert not res.link_free(sa, 1)
    assert not res.link_free(ar, 2)
    assert res.link_free(ar, 3)
    assert not res.zone_free("r", 3)
    assert res.zone_free("r", 2)
    assert not res.link_free(re, 4)
    assert res.last_turn == 4


def test_waiting_books_no_link(tmp_path: Path) -> None:
    """A drone that waits keeps its zone but uses no link."""
    res = table(tmp_path)
    res.reserve([Step("s"), Step("s"), Step("a")])
    assert res.link_free(res.net.link("s", "a"), 1)
    assert not res.link_free(res.net.link("s", "a"), 2)
