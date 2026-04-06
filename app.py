import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "replace_with_a_random_secret"  # for flash messages
DB = "movie_booking.db"

def get_db_connection():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS movies (
            movie_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            genre TEXT,
            duration INTEGER,
            price REAL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id INTEGER,
            customer_name TEXT,
            tickets INTEGER,
            total_cost REAL,
            date TEXT,
            FOREIGN KEY(movie_id) REFERENCES movies(movie_id)
        )
    ''')
    # Optional: insert sample movies if table is empty
    c.execute("SELECT COUNT(*) FROM movies")
    if c.fetchone()[0] == 0:
        sample = [
            ("The Time Traveler", "Sci-Fi", 120, 200.0),
            ("Romance in Rain", "Romance", 105, 150.0),
            ("Action Heroes", "Action", 130, 220.0)
        ]
        c.executemany("INSERT INTO movies (title, genre, duration, price) VALUES (?, ?, ?, ?)", sample)
    conn.commit()
    conn.close()

@app.route('/')
def home():
    conn = get_db_connection()
    movies = conn.execute("SELECT * FROM movies").fetchall()
    conn.close()
    return render_template('index.html', movies=movies)

@app.route('/movie/<int:movie_id>')
def movie_detail(movie_id):
    conn = get_db_connection()
    movie = conn.execute("SELECT * FROM movies WHERE movie_id=?", (movie_id,)).fetchone()
    conn.close()
    if movie is None:
        flash("Movie not found.", "error")
        return redirect(url_for('home'))
    return render_template('movie_detail.html', movie=movie)

@app.route('/add_movie', methods=['GET', 'POST'])
def add_movie():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        genre = request.form.get('genre', '').strip()
        duration = request.form.get('duration', '').strip()
        price = request.form.get('price', '').strip()

        if not title or not duration.isdigit() or not price.replace('.','',1).isdigit():
            flash("Please fill fields correctly (duration must be integer, price numeric).", "error")
            return redirect(url_for('add_movie'))

        conn = get_db_connection()
        conn.execute(
            "INSERT INTO movies (title, genre, duration, price) VALUES (?, ?, ?, ?)",
            (title, genre, int(duration), float(price))
        )
        conn.commit()
        conn.close()
        flash("Movie added successfully.", "success")
        return redirect(url_for('home'))
    return render_template('add_movie.html')

@app.route('/book/<int:movie_id>', methods=['POST'])
def book(movie_id):
    name = request.form.get('name', '').strip()
    tickets = request.form.get('tickets', '0').strip()
    if not name or not tickets.isdigit() or int(tickets) <= 0:
        flash("Enter valid name and ticket count.", "error")
        return redirect(url_for('home'))

    tickets = int(tickets)
    conn = get_db_connection()
    mv = conn.execute("SELECT * FROM movies WHERE movie_id=?", (movie_id,)).fetchone()
    if mv is None:
        conn.close()
        flash("Movie not found.", "error")
        return redirect(url_for('home'))

    total_cost = tickets * mv["price"]
    date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "INSERT INTO bookings (movie_id, customer_name, tickets, total_cost, date) VALUES (?, ?, ?, ?, ?)",
        (movie_id, name, tickets, total_cost, date)
    )
    conn.commit()
    conn.close()
    flash(f"Booking successful! Total cost: ₹{total_cost:.2f}", "success")
    return redirect(url_for('show_bookings'))

@app.route('/bookings')
def show_bookings():
    conn = get_db_connection()
    bookings = conn.execute('''
        SELECT b.booking_id, m.title, b.customer_name, b.tickets, b.total_cost, b.date
        FROM bookings b JOIN movies m ON b.movie_id = m.movie_id
        ORDER BY b.date DESC
    ''').fetchall()
    conn.close()
    return render_template('bookings.html', bookings=bookings)

@app.route('/cancel/<int:booking_id>', methods=['POST'])
def cancel_booking(booking_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM bookings WHERE booking_id=?", (booking_id,))
    if cur.fetchone() is None:
        flash("Booking not found.", "error")
    else:
        cur.execute("DELETE FROM bookings WHERE booking_id=?", (booking_id,))
        conn.commit()
        flash("Booking cancelled.", "success")
    conn.close()
    return redirect(url_for('show_bookings'))

@app.route('/delete_movie/<int:movie_id>', methods=['POST'])
def delete_movie(movie_id):
    conn = get_db_connection()
    cur = conn.cursor()
    # Remove bookings for this movie, then delete the movie
    cur.execute("DELETE FROM bookings WHERE movie_id=?", (movie_id,))
    cur.execute("DELETE FROM movies WHERE movie_id=?", (movie_id,))
    conn.commit()
    conn.close()
    flash("Movie and its bookings (if any) deleted.", "success")
    return redirect(url_for('home'))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
