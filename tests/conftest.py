"""
Shared fixtures for the movie theater booking system tests.

These tests are written ahead of the implementation (TDD). They assume a
`theater` package exposing the API below:

    SeatType.REGULAR / PREMIUM / ACCESSIBLE
    Screen(screen_id, seats: dict[str, SeatType])
    Theater(theater_id, name, screens: list[Screen])
    Movie(movie_id, title)
    Showtime(showtime_id, movie, screen, start: datetime)

    price_for(seat_type, when: datetime) -> Decimal

    BookingSystem(clock: Callable[[], datetime], payment_gateway)
        .add_theater(theater)
        .add_showtime(showtime)
        .browse_movies() -> list[Movie]                # only movies with future showtimes
        .list_showtimes(movie_id) -> list[Showtime]    # only future showtimes
        .available_seats(showtime_id) -> set[str]
        .book(customer_id, showtime_id, seat_ids) -> Booking
            Booking has .booking_id, .customer_id, .showtime_id, .seat_ids, .total

    Errors:
        SeatUnavailableError   - seat already booked for that showtime
        CapacityExceededError  - request is larger than the seats left / showtime full
        ShowtimeInPastError    - showtime has already started
        PaymentFailedError     - payment gateway declined
        UnknownSeatError       - seat id doesn't exist on that screen
"""
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from theater import (
    BookingSystem,
    Movie,
    Screen,
    SeatType,
    Showtime,
    Theater,
)

# A fixed "now" well outside the Christmas window so base prices apply.
NOW = datetime(2026, 6, 15, 12, 0)


class FakeClock:
    def __init__(self, now: datetime = NOW):
        self.now = now

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta


class FakePaymentGateway:
    def __init__(self, approve: bool = True):
        self.approve = approve
        self.charges: list[tuple[str, Decimal]] = []

    def charge(self, customer_id: str, amount: Decimal) -> bool:
        if self.approve:
            self.charges.append((customer_id, amount))
        return self.approve


def make_screen(screen_id: str, regular=4, premium=2, accessible=1) -> Screen:
    seats = {}
    for i in range(1, regular + 1):
        seats[f"R{i}"] = SeatType.REGULAR
    for i in range(1, premium + 1):
        seats[f"P{i}"] = SeatType.PREMIUM
    for i in range(1, accessible + 1):
        seats[f"A{i}"] = SeatType.ACCESSIBLE
    return Screen(screen_id, seats)


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def gateway():
    return FakePaymentGateway()


@pytest.fixture
def movies():
    return {
        "dune": Movie("m1", "Dune"),
        "up": Movie("m2", "Up"),
        "old": Movie("m3", "Old Movie"),
    }


@pytest.fixture
def system(clock, gateway, movies):
    """
    Chain with two theaters:
      T1 (Downtown): screens S1, S2  (7 seats each: R1-R4, P1-P2, A1)
      T2 (Uptown):   screen  S3      (2 seats: R1, P1)

    Showtimes:
      sh1: Dune on S1, tomorrow
      sh2: Dune on S2, tomorrow     (same movie, different screen)
      sh3: Dune on S3, in two days  (same movie, different theater)
      sh4: Up   on S1, in two days
      sh5: Old Movie on S2, yesterday (in the past)
    """
    s1 = make_screen("S1")
    s2 = make_screen("S2")
    s3 = make_screen("S3", regular=1, premium=1, accessible=0)

    sys_ = BookingSystem(clock=clock, payment_gateway=gateway)
    sys_.add_theater(Theater("T1", "Downtown", [s1, s2]))
    sys_.add_theater(Theater("T2", "Uptown", [s3]))

    now = clock()
    sys_.add_showtime(Showtime("sh1", movies["dune"], s1, now + timedelta(days=1)))
    sys_.add_showtime(Showtime("sh2", movies["dune"], s2, now + timedelta(days=1)))
    sys_.add_showtime(Showtime("sh3", movies["dune"], s3, now + timedelta(days=2)))
    sys_.add_showtime(Showtime("sh4", movies["up"], s1, now + timedelta(days=2)))
    sys_.add_showtime(Showtime("sh5", movies["old"], s2, now - timedelta(days=1)))
    return sys_
