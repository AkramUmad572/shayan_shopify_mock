"""
Booking: pick a showtime, pick seats, pay.
  - Edge case #1: two people must never book the same seat for the same showtime.
  - Multiple tickets per booking are allowed, but not beyond capacity -> error.
  - A full showtime cannot be booked.
"""
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from conftest import FakePaymentGateway, make_screen
from theater import (
    BookingSystem,
    CapacityExceededError,
    Movie,
    PaymentFailedError,
    SeatUnavailableError,
    Showtime,
    Theater,
    UnknownSeatError,
)


# ---- happy path ---------------------------------------------------------

def test_book_single_seat(system, gateway):
    booking = system.book("alice", "sh1", ["R1"])
    assert booking.customer_id == "alice"
    assert booking.showtime_id == "sh1"
    assert list(booking.seat_ids) == ["R1"]
    assert booking.total == Decimal("20")
    assert gateway.charges == [("alice", Decimal("20"))]


def test_book_multiple_seats_of_mixed_types(system):
    booking = system.book("alice", "sh1", ["R1", "P1", "A1"])
    assert booking.total == Decimal("90")  # 20 + 30 + 40


def test_each_booking_has_unique_id(system):
    b1 = system.book("alice", "sh1", ["R1"])
    b2 = system.book("bob", "sh1", ["R2"])
    assert b1.booking_id != b2.booking_id


def test_christmas_showtime_booking_is_discounted(clock, gateway, movies):
    screen = make_screen("SX")
    sys_ = BookingSystem(clock=clock, payment_gateway=gateway)
    sys_.add_theater(Theater("TX", "Holiday", [screen]))
    sys_.add_showtime(Showtime("xmas", movies["dune"], screen, datetime(2026, 12, 25, 19, 0)))

    booking = sys_.book("alice", "xmas", ["R1", "P1", "A1"])
    assert booking.total == Decimal("36")  # (20 + 30 + 40) * 0.4


# ---- double booking (edge case #1) --------------------------------------

def test_two_customers_cannot_book_same_seat(system):
    system.book("alice", "sh1", ["R1"])
    with pytest.raises(SeatUnavailableError):
        system.book("bob", "sh1", ["R1"])


def test_same_customer_cannot_book_same_seat_twice(system):
    system.book("alice", "sh1", ["R1"])
    with pytest.raises(SeatUnavailableError):
        system.book("alice", "sh1", ["R1"])


def test_duplicate_seat_in_single_request_is_rejected(system):
    with pytest.raises((SeatUnavailableError, ValueError)):
        system.book("alice", "sh1", ["R1", "R1"])
    assert "R1" in system.available_seats("sh1")


def test_same_seat_id_can_be_booked_for_different_showtimes(system):
    # sh1 and sh4 are both on screen S1 but at different times
    system.book("alice", "sh1", ["R1"])
    system.book("bob", "sh4", ["R1"])


def test_same_seat_id_on_different_screens_is_independent(system):
    # sh1 (S1) and sh2 (S2) are the same movie at the same time on different screens
    system.book("alice", "sh1", ["R1"])
    system.book("bob", "sh2", ["R1"])


def test_partial_conflict_books_nothing(system, gateway):
    """If any requested seat is taken, the whole request fails atomically."""
    system.book("alice", "sh1", ["R2"])
    with pytest.raises(SeatUnavailableError):
        system.book("bob", "sh1", ["R1", "R2", "R3"])
    assert {"R1", "R3"} <= system.available_seats("sh1")
    assert [c for c in gateway.charges if c[0] == "bob"] == []


# ---- capacity -----------------------------------------------------------

def test_can_book_every_seat_in_one_request(system):
    all_seats = ["R1", "R2", "R3", "R4", "P1", "P2", "A1"]
    booking = system.book("alice", "sh1", all_seats)
    assert booking.total == Decimal("180")  # 4*20 + 2*30 + 40
    assert system.available_seats("sh1") == set()


def test_cannot_book_when_showtime_is_full(system):
    system.book("alice", "sh3", ["R1", "P1"])  # S3 has 2 seats
    with pytest.raises(CapacityExceededError):
        system.book("bob", "sh3", ["R1"])


def test_request_more_seats_than_screen_has_errors(system):
    # S3 only has 2 seats (R1, P1); asking for 3 must fail and book nothing
    with pytest.raises((CapacityExceededError, UnknownSeatError)):
        system.book("alice", "sh3", ["R1", "P1", "R2"])
    assert system.available_seats("sh3") == {"R1", "P1"}


def test_request_larger_than_remaining_seats_errors(system):
    system.book("alice", "sh1", ["R1", "R2", "R3", "R4", "P1"])  # 2 left: P2, A1
    with pytest.raises((CapacityExceededError, SeatUnavailableError)) as exc:
        system.book("bob", "sh1", ["P2", "A1", "R1"])
    assert str(exc.value)  # an error message is returned to the user
    assert system.available_seats("sh1") == {"P2", "A1"}


def test_capacity_error_has_message(system):
    system.book("alice", "sh3", ["R1", "P1"])
    with pytest.raises(CapacityExceededError) as exc:
        system.book("bob", "sh3", ["R1"])
    assert str(exc.value)


def test_full_showtime_does_not_block_other_showtimes(system):
    system.book("alice", "sh3", ["R1", "P1"])
    system.book("bob", "sh1", ["R1"])  # different showtime still bookable


# ---- validation ---------------------------------------------------------

def test_unknown_seat_is_rejected(system):
    with pytest.raises(UnknownSeatError):
        system.book("alice", "sh1", ["Z99"])


def test_empty_seat_list_is_rejected(system):
    with pytest.raises(ValueError):
        system.book("alice", "sh1", [])


def test_unknown_showtime_is_rejected(system):
    with pytest.raises((KeyError, ValueError)):
        system.book("alice", "does-not-exist", ["R1"])


# ---- payment ------------------------------------------------------------

def test_failed_payment_does_not_reserve_seats(clock, movies):
    gateway = FakePaymentGateway(approve=False)
    screen = make_screen("SP")
    sys_ = BookingSystem(clock=clock, payment_gateway=gateway)
    sys_.add_theater(Theater("TP", "Pay", [screen]))
    sys_.add_showtime(Showtime("shp", movies["dune"], screen, clock() + timedelta(days=1)))

    with pytest.raises(PaymentFailedError):
        sys_.book("alice", "shp", ["R1"])
    assert "R1" in sys_.available_seats("shp")


def test_customer_is_charged_once_per_booking(system, gateway):
    system.book("alice", "sh1", ["R1", "R2"])
    assert gateway.charges == [("alice", Decimal("40"))]
