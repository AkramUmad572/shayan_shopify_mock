Design a system for a movie theater chain where customers can browse movies, pick a showtime, choose seats, and book tickets.

Core requirements:

The chain has multiple theaters, and each theater has multiple screens
Each screen has a seat layout made up of regular, premium, and accessible seats
A movie can run at different showtimes on different screens
A customer picks a showtime, picks seats, and pays
Two people must never be able to book the same seat for the same showtime
Prices depend on seat type, and possibly on time of day too

Follow-ups (ask these once they have a base design):

Two users click the same seat at the same moment. What happens?
A seat is "held" for 10 min while the user pays. How do you add that?
Add discounts like student, senior, or Tuesday deals without editing existing classes.
How would you support cancellations and refunds?
Now add food/combo orders to a booking.
Which design patterns did you use, and why?

What a strong answer covers (interviewer cheat sheet, don't show them):

Entities: Theater, Screen, Seat, Movie, Show, Booking, Customer, Payment
The key insight: seat availability lives on the Show, not on the Seat, because the same physical seat gets booked separately for each showtime (e.g. a ShowSeat class)
Enums for SeatType, BookingStatus, SeatStatus (AVAILABLE / HELD / BOOKED)
Strategy pattern for pricing and discounts, so new deals plug in without editing existing code (open/closed principle)
Concurrency: lock per show or per seat, or optimistic locking, plus hold expiry
Clear separation, so a BookingService handles the flow and the entity classes don't
