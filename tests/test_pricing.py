"""
Pricing rules (DesignDoc.md):
  - regular = $20, premium = $30, accessible = $40
  - Christmas is the only seasonal discount: 60% off (customer pays 40%)

ASSUMPTION: "around Christmas" = Dec 20 through Dec 31 inclusive, based on the
showtime's date (not the booking date). Adjust CHRISTMAS_* below if the
business defines the window differently.
"""
from datetime import datetime
from decimal import Decimal

import pytest

from theater import SeatType, price_for

CHRISTMAS_START = datetime(2026, 12, 20, 0, 0)
CHRISTMAS_END = datetime(2026, 12, 31, 23, 59)
NORMAL_DAY = datetime(2026, 6, 15, 19, 0)


@pytest.mark.parametrize(
    "seat_type, expected",
    [
        (SeatType.REGULAR, Decimal("20")),
        (SeatType.PREMIUM, Decimal("30")),
        (SeatType.ACCESSIBLE, Decimal("40")),
    ],
)
def test_base_price_by_seat_type(seat_type, expected):
    assert price_for(seat_type, NORMAL_DAY) == expected


@pytest.mark.parametrize(
    "seat_type, expected",
    [
        (SeatType.REGULAR, Decimal("8")),
        (SeatType.PREMIUM, Decimal("12")),
        (SeatType.ACCESSIBLE, Decimal("16")),
    ],
)
def test_christmas_discount_is_60_percent_off(seat_type, expected):
    assert price_for(seat_type, datetime(2026, 12, 25, 19, 0)) == expected


@pytest.mark.parametrize("when", [CHRISTMAS_START, CHRISTMAS_END])
def test_christmas_window_boundaries_are_discounted(when):
    assert price_for(SeatType.REGULAR, when) == Decimal("8")


@pytest.mark.parametrize(
    "when",
    [
        datetime(2026, 12, 19, 23, 59),  # day before window
        datetime(2027, 1, 1, 0, 0),      # day after window
        datetime(2026, 11, 26, 19, 0),   # another holiday (Thanksgiving) - no discount
        datetime(2026, 7, 4, 19, 0),
    ],
)
def test_no_discount_outside_christmas(when):
    assert price_for(SeatType.REGULAR, when) == Decimal("20")


def test_christmas_discount_applies_every_year():
    assert price_for(SeatType.PREMIUM, datetime(2030, 12, 24, 19, 0)) == Decimal("12")
