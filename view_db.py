import sqlite3

conn = sqlite3.connect('movie_booking.db')
cur = conn.cursor()

print("\n=== MOVIES ===")
for row in cur.execute("SELECT * FROM movies"):
    print(row)

print("\n=== BOOKINGS ===")
for row in cur.execute("SELECT * FROM bookings"):
    print(row)

conn.close()
