"""
Edge case #1 under concurrency: two people booking the same seat at the same
moment must not both succeed.
"""
import threading

from theater import CapacityExceededError, SeatUnavailableError

ATTEMPTS = 50


def _race(system, showtime_id, seat_requests):
    """Fire all requests simultaneously; return (successes, failures)."""
    barrier = threading.Barrier(len(seat_requests))
    successes, failures = [], []
    lock = threading.Lock()

    def worker(i, seats):
        barrier.wait()
        try:
            b = system.book(f"user{i}", showtime_id, seats)
            with lock:
                successes.append(b)
        except (SeatUnavailableError, CapacityExceededError) as e:
            with lock:
                failures.append(e)

    threads = [threading.Thread(target=worker, args=(i, s)) for i, s in enumerate(seat_requests)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return successes, failures


def test_concurrent_requests_for_same_seat_only_one_wins(system):
    successes, failures = _race(system, "sh1", [["R1"]] * ATTEMPTS)
    assert len(successes) == 1
    assert len(failures) == ATTEMPTS - 1


def test_concurrent_overlapping_multi_seat_requests_never_double_book(system):
    requests = [["R1", "R2"], ["R2", "R3"], ["R3", "R4"], ["R4", "R1"]] * 10
    successes, _ = _race(system, "sh1", requests)
    booked = [seat for b in successes for seat in b.seat_ids]
    assert len(booked) == len(set(booked))


def test_concurrent_bookings_never_exceed_capacity(system):
    # S3 has 2 seats; many people try to grab one each
    successes, _ = _race(system, "sh3", [["R1"], ["P1"]] * 25)
    assert len(successes) == 2
    assert system.available_seats("sh3") == set()


def test_concurrent_bookings_of_different_seats_all_succeed(system):
    seats = ["R1", "R2", "R3", "R4", "P1", "P2", "A1"]
    successes, failures = _race(system, "sh1", [[s] for s in seats])
    assert len(successes) == len(seats)
    assert failures == []
