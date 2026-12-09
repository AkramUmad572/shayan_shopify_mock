we are creating system for a movie theatre chain, read through the readme for context. Here are some edge cases:
1. two people must not be able to book the same seat
2. movies are able to play in multiple screens
Extra info:
- regular seats are worth 20 dollars
- premium worth 30, acessible worht 40
- around christmas is the only time there is a season influenced discount, which is 60% off price
- jit can only book a movie ticket / browse for them for movies in the future, and this will be accounted for by movies beign auto removed once they are in the past
- A screen can not be booked once capacity is full aka all seats are booked. 
- Users can book multiple tickets at once, as long as they dont book over capacity, if so then send error message