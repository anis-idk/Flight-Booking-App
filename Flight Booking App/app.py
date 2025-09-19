from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
import hashlib
from datetime import datetime, timedelta
import random
import string
import json

# Initialize Flask app
app = Flask(__name__)
app.secret_key = 'your_secret_key'  # Change this to a random secret key

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Database setup
def get_db_connection():
    conn = sqlite3.connect('flight_booking.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    print("hash_password function is available:", hash_password)  # Debug line
    conn = get_db_connection()
    
    # Create users table
    conn.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        is_admin INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Create flights table
    conn.execute('''
    CREATE TABLE IF NOT EXISTS flights (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        flight_number TEXT NOT NULL,
        airline TEXT NOT NULL,
        origin TEXT NOT NULL,
        destination TEXT NOT NULL,
        departure_date DATE NOT NULL,
        departure_time TIME NOT NULL,
        arrival_date DATE NOT NULL,
        arrival_time TIME NOT NULL,
        price REAL NOT NULL,
        available_seats INTEGER NOT NULL
    )
    ''')
    
    # Create bookings table
    conn.execute('''
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        booking_reference TEXT UNIQUE NOT NULL,
        user_id INTEGER NOT NULL,
        flight_id INTEGER NOT NULL,
        passenger_count INTEGER NOT NULL,
        total_price REAL NOT NULL,
        booking_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'confirmed',
        FOREIGN KEY (user_id) REFERENCES users (id),
        FOREIGN KEY (flight_id) REFERENCES flights (id)
    )
    ''')
    
    # Create passengers table
    conn.execute('''
    CREATE TABLE IF NOT EXISTS passengers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        booking_id INTEGER NOT NULL,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        passport_number TEXT NOT NULL,
        FOREIGN KEY (booking_id) REFERENCES bookings (id)
    )
    ''')
    
    # Add admin user if not exists
    try:
        admin_password = hash_password('admin123')
        conn.execute('''
        INSERT INTO users (username, password, email, first_name, last_name, is_admin)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', ('admin', admin_password, 'admin@flightbooking.com', 'Admin', 'User', 1))
    except sqlite3.IntegrityError:
        # Admin already exists
        pass
    
    # Add sample flights if none exist
    flight_count = conn.execute('SELECT COUNT(*) FROM flights').fetchone()[0]
    if flight_count == 0:
        # Generate sample flights for the next 30 days
        airlines = ['SkyJet Airways', 'Global Air', 'Oceanic Airlines', 'Mountain Express', 'Sunset Airways']
        cities = ['New York', 'London', 'Tokyo', 'Paris', 'Sydney', 'Dubai', 'Singapore', 'Los Angeles', 'Berlin', 'Toronto']
        
        today = datetime.now()
        
        for i in range(100):  # Add 100 sample flights
            airline = random.choice(airlines)
            origin = random.choice(cities)
            # Make sure destination is different from origin
            destination = random.choice([city for city in cities if city != origin])
            
            # Random date in the next 30 days
            days_ahead = random.randint(1, 30)
            flight_date = today + timedelta(days=days_ahead)
            
            # Random departure time
            departure_hour = random.randint(0, 23)
            departure_minute = random.choice([0, 15, 30, 45])
            departure_time = f"{departure_hour:02d}:{departure_minute:02d}"
            
            # Flight duration between 1-12 hours
            duration_hours = random.randint(1, 12)
            duration_minutes = random.choice([0, 15, 30, 45])
            
            # Calculate arrival time and date
            departure_datetime = datetime.strptime(f"{flight_date.strftime('%Y-%m-%d')} {departure_time}", "%Y-%m-%d %H:%M")
            arrival_datetime = departure_datetime + timedelta(hours=duration_hours, minutes=duration_minutes)
            
            # Generate flight number
            airline_code = ''.join([word[0] for word in airline.split()]).upper()
            flight_number = f"{airline_code}{random.randint(100, 999)}"
            
            # Random price between $100 and $1500
            price = round(random.uniform(100, 1500), 2)
            
            # Random available seats between 10 and 200
            available_seats = random.randint(10, 200)
            
            conn.execute('''
            INSERT INTO flights (
                flight_number, airline, origin, destination, 
                departure_date, departure_time, arrival_date, arrival_time,
                price, available_seats
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                flight_number, airline, origin, destination,
                flight_date.strftime('%Y-%m-%d'), departure_time,
                arrival_datetime.strftime('%Y-%m-%d'), arrival_datetime.strftime('%H:%M'),
                price, available_seats
            ))
    
    conn.commit()
    conn.close()

# Initialize database
init_db()

# Helper functions


def generate_booking_reference():
    """Generate a unique booking reference code"""
    letters = string.ascii_uppercase
    digits = string.digits
    return ''.join(random.choice(letters + digits) for _ in range(6))

def get_flight_by_id(flight_id):
    conn = get_db_connection()
    flight = conn.execute('SELECT * FROM flights WHERE id = ?', (flight_id,)).fetchone()
    conn.close()
    return flight

def get_user_bookings(user_id):
    conn = get_db_connection()
    bookings = conn.execute('''
        SELECT b.*, f.flight_number, f.airline, f.origin, f.destination, 
               f.departure_date, f.departure_time, f.arrival_date, f.arrival_time
        FROM bookings b
        JOIN flights f ON b.flight_id = f.id
        WHERE b.user_id = ?
        ORDER BY b.booking_date DESC
    ''', (user_id,)).fetchall()
    conn.close()
    return bookings

def search_flights(origin, destination, departure_date):
    conn = get_db_connection()
    flights = conn.execute('''
        SELECT * FROM flights 
        WHERE origin = ? AND destination = ? AND departure_date = ?
        AND available_seats > 0
        ORDER BY departure_time
    ''', (origin, destination, departure_date)).fetchall()
    conn.close()
    return flights

def get_all_cities():
    conn = get_db_connection()
    origins = conn.execute('SELECT DISTINCT origin FROM flights').fetchall()
    destinations = conn.execute('SELECT DISTINCT destination FROM flights').fetchall()
    conn.close()
    
    cities = set()
    for row in origins:
        cities.add(row['origin'])
    for row in destinations:
        cities.add(row['destination'])
    
    return sorted(list(cities))

# Routes
@app.route('/')
def index():
    cities = get_all_cities()
    return render_template('index.html', cities=cities)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = hash_password(request.form['password'])
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?',
                          (username, password)).fetchone()
        conn.close()
        
        if user:
            session['username'] = username
            session['user_id'] = user['id']
            session['is_admin'] = user['is_admin']
            session['first_name'] = user['first_name']
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = hash_password(request.form['password'])
        email = request.form['email']
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        
        conn = get_db_connection()
        try:
            conn.execute('''
            INSERT INTO users (username, password, email, first_name, last_name)
            VALUES (?, ?, ?, ?, ?)
            ''', (username, password, email, first_name, last_name))
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username or email already exists', 'danger')
        finally:
            conn.close()
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('user_id', None)
    session.pop('is_admin', None)
    session.pop('first_name', None)
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('login'))
    
    user_bookings = get_user_bookings(session['user_id'])
    
    return render_template('dashboard.html', bookings=user_bookings)

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    
    if request.method == 'POST':
        email = request.form['email']
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        
        # Update password if provided
        if request.form['password'] and request.form['password'] == request.form['confirm_password']:
            new_password = hash_password(request.form['password'])
            conn.execute('''
            UPDATE users SET email = ?, first_name = ?, last_name = ?, password = ? 
            WHERE id = ?
            ''', (email, first_name, last_name, new_password, session['user_id']))
            flash('Profile updated successfully', 'success')
        else:
            conn.execute('''
            UPDATE users SET email = ?, first_name = ?, last_name = ? 
            WHERE id = ?
            ''', (email, first_name, last_name, session['user_id']))
            flash('Profile updated successfully', 'success')
        
        conn.commit()
        session['first_name'] = first_name
        
    conn.close()
    
    return render_template('profile.html', user=user)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/search', methods=['GET', 'POST'])
def search():
    cities = get_all_cities()
    
    if request.method == 'POST':
        origin = request.form['origin']
        destination = request.form['destination']
        departure_date = request.form['departure_date']
        
        if origin == destination:
            flash('Origin and destination cannot be the same', 'danger')
            return render_template('search.html', cities=cities)
        
        flights = search_flights(origin, destination, departure_date)
        
        return render_template('search.html', 
                              cities=cities, 
                              flights=flights, 
                              search_performed=True,
                              origin=origin,
                              destination=destination,
                              departure_date=departure_date)
    
    return render_template('search.html', cities=cities)

@app.route('/booking/<int:flight_id>', methods=['GET', 'POST'])
def booking(flight_id):
    if 'user_id' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('login'))
    
    flight = get_flight_by_id(flight_id)
    
    if not flight:
        flash('Flight not found', 'danger')
        return redirect(url_for('search'))
    
    if request.method == 'POST':
        passenger_count = int(request.form['passenger_count'])
        
        if passenger_count > flight['available_seats']:
            flash(f'Not enough seats available. Only {flight["available_seats"]} seats left.', 'danger')
            return redirect(url_for('booking', flight_id=flight_id))
        
        # Calculate total price
        total_price = flight['price'] * passenger_count
        
        # Generate booking reference
        booking_reference = generate_booking_reference()
        
        conn = get_db_connection()
        
        # Create booking
        conn.execute('''
        INSERT INTO bookings (
            booking_reference, user_id, flight_id, passenger_count, total_price
        ) VALUES (?, ?, ?, ?, ?)
        ''', (booking_reference, session['user_id'], flight_id, passenger_count, total_price))
        
        # Get the booking ID
        booking_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
        
        # Add passengers
        for i in range(passenger_count):
            first_name = request.form[f'first_name_{i}']
            last_name = request.form[f'last_name_{i}']
            passport_number = request.form[f'passport_{i}']
            
            conn.execute('''
            INSERT INTO passengers (
                booking_id, first_name, last_name, passport_number
            ) VALUES (?, ?, ?, ?)
            ''', (booking_id, first_name, last_name, passport_number))
        
        # Update available seats
        conn.execute('''
        UPDATE flights SET available_seats = available_seats - ?
        WHERE id = ?
        ''', (passenger_count, flight_id))
        
        conn.commit()
        conn.close()
        
        flash('Booking successful! Your booking reference is ' + booking_reference, 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('booking.html', flight=flight)

@app.route('/booking/cancel/<string:booking_reference>', methods=['POST'])
def cancel_booking(booking_reference):
    if 'user_id' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    
    # Get booking details
    booking = conn.execute('''
    SELECT * FROM bookings WHERE booking_reference = ? AND user_id = ?
    ''', (booking_reference, session['user_id'])).fetchone()
    
    if not booking:
        flash('Booking not found', 'danger')
        conn.close()
        return redirect(url_for('dashboard'))
    
    # Update booking status
    conn.execute('''
    UPDATE bookings SET status = 'cancelled' WHERE id = ?
    ''', (booking['id'],))
    
    # Return seats to flight
    conn.execute('''
    UPDATE flights SET available_seats = available_seats + ?
    WHERE id = ?
    ''', (booking['passenger_count'], booking['flight_id']))
    
    conn.commit()
    conn.close()
    
    flash('Booking cancelled successfully', 'success')
    return redirect(url_for('dashboard'))

@app.route('/admin')
def admin():
    if 'user_id' not in session or session.get('is_admin') != 1:
        flash('Unauthorized access', 'danger')
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    
    # Get all flights
    flights = conn.execute('''
    SELECT * FROM flights ORDER BY departure_date, departure_time
    ''').fetchall()
    
    # Get all bookings
    bookings = conn.execute('''
    SELECT b.*, u.username, f.flight_number, f.origin, f.destination
    FROM bookings b
    JOIN users u ON b.user_id = u.id
    JOIN flights f ON b.flight_id = f.id
    ORDER BY b.booking_date DESC
    ''').fetchall()
    
    conn.close()
    
    return render_template('admin.html', flights=flights, bookings=bookings)

@app.route('/admin/add_flight', methods=['POST'])
def add_flight():
    if 'user_id' not in session or session.get('is_admin') != 1:
        flash('Unauthorized access', 'danger')
        return redirect(url_for('index'))
    
    flight_number = request.form['flight_number']
    airline = request.form['airline']
    origin = request.form['origin']
    destination = request.form['destination']
    departure_date = request.form['departure_date']
    departure_time = request.form['departure_time']
    arrival_date = request.form['arrival_date']
    arrival_time = request.form['arrival_time']
    price = float(request.form['price'])
    available_seats = int(request.form['available_seats'])
    
    conn = get_db_connection()
    
    conn.execute('''
    INSERT INTO flights (
        flight_number, airline, origin, destination, 
        departure_date, departure_time, arrival_date, arrival_time,
        price, available_seats
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        flight_number, airline, origin, destination,
        departure_date, departure_time, arrival_date, arrival_time,
        price, available_seats
    ))
    
    conn.commit()
    conn.close()
    
    flash('Flight added successfully', 'success')
    return redirect(url_for('admin'))

@app.route('/booking_details/<string:booking_reference>')
def booking_details(booking_reference):
    if 'user_id' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    
    # Get booking details
    booking = conn.execute('''
    SELECT b.*, f.flight_number, f.airline, f.origin, f.destination, 
           f.departure_date, f.departure_time, f.arrival_date, f.arrival_time
    FROM bookings b
    JOIN flights f ON b.flight_id = f.id
    WHERE b.booking_reference = ? AND (b.user_id = ? OR ? = 1)
    ''', (booking_reference, session['user_id'], session.get('is_admin', 0))).fetchone()
    
    if not booking:
        flash('Booking not found', 'danger')
        conn.close()
        return redirect(url_for('dashboard'))
    
    # Get passengers
    passengers = conn.execute('''
    SELECT * FROM passengers WHERE booking_id = ?
    ''', (booking['id'],)).fetchall()
    
    conn.close()
    
    return render_template('booking_details.html', booking=booking, passengers=passengers)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)

