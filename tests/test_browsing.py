"""
Browsing: customers can browse movies and showtimes, but only for the future.
Past showtimes are automatically removed (DesignDoc.md).
Edge case #2: a movie can play on multiple screens.
"""
from datetime import timedelta

import pytest

from theater import ShowtimeInPastError


def ids(items, attr):
    return {getattr(i, attr) for i in items}


def test_browse_lists_movies_with_future_showtimes(system):
    assert ids(system.browse_movies(), "title") == {"Dune", "Up"}


def test_browse_excludes_movies_with_only_past_showtimes(system):
    assert "Old Movie" not in ids(system.browse_movies(), "title")


def test_movie_lists_showtimes_on_multiple_screens(system):
    showtimes = system.list_showtimes("m1")
    assert ids(showtimes, "showtime_id") == {"sh1", "sh2", "sh3"}
    assert {s.screen.screen_id for s in showtimes} == {"S1", "S2", "S3"}


def test_movie_can_play_at_multiple_theaters(system):
    screens = {s.screen.screen_id for s in system.list_showtimes("m1")}
    assert "S3" in screens and {"S1", "S2"} & screens


def test_same_screen_can_host_different_movies_at_different_times(system):
    assert any(s.screen.screen_id == "S1" for s in system.list_showtimes("m1"))
    assert any(s.screen.screen_id == "S1" for s in system.list_showtimes("m2"))


def test_past_showtimes_are_not_listed(system):
    assert system.list_showtimes("m3") == []


def test_showtime_disappears_once_it_starts(system, clock):
    clock.advance(timedelta(days=1, seconds=1))  # sh1 and sh2 have now started
    assert ids(system.list_showtimes("m1"), "showtime_id") == {"sh3"}


def test_movie_disappears_once_all_showtimes_pass(system, clock):
    clock.advance(timedelta(days=3))
    assert system.browse_movies() == []


def test_new_showtime_has_all_seats_available(system):
    assert system.available_seats("sh1") == {"R1", "R2", "R3", "R4", "P1", "P2", "A1"}


def test_booked_seats_are_not_shown_as_available(system):
    system.book("alice", "sh1", ["R1", "P1"])
    assert system.available_seats("sh1") == {"R2", "R3", "R4", "P2", "A1"}


def test_cannot_book_past_showtime(system):
    with pytest.raises(ShowtimeInPastError):
        system.book("alice", "sh5", ["R1"])


def test_cannot_book_showtime_that_started_after_browsing(system, clock):
    assert system.available_seats("sh1")
    clock.advance(timedelta(days=1, minutes=1))
    with pytest.raises(ShowtimeInPastError):
        system.book("alice", "sh1", ["R1"])
