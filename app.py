"""
Car Showroom Management System (CSMS)
Main Application Entry Point
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file
import sqlite3
import hashlib
import os
from datetime import datetime, date
from functools import wraps
import io

# ─── App Configuration ───────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = 'csms_secret_key_2024_secure'
DB_PATH = os.path.join(os.path.dirname(__file__), 'database.db')


# ─── Database Helper ──────────────────────────────────────────────────
def get_db():
    """Return a database connection with row_factory for dict-like access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Initialize the database with all required tables and seed data."""
    conn = get_db()
    c = conn.cursor()

    # Users Table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        full_name TEXT NOT NULL,
        email TEXT,
        phone TEXT,
        role TEXT NOT NULL DEFAULT 'staff',  -- admin / staff
        photo TEXT DEFAULT 'default.png',
        force_logout INTEGER DEFAULT 0,
        last_login TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    # Add columns if upgrading from old schema
    try:
        c.execute("ALTER TABLE users ADD COLUMN force_logout INTEGER DEFAULT 0")
    except Exception:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN last_login TIMESTAMP")
    except Exception:
        pass

    # Customers Table
    c.execute('''CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT,
        phone TEXT NOT NULL,
        address TEXT,
        id_number TEXT,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        created_by INTEGER,
        FOREIGN KEY (created_by) REFERENCES users(id)
    )''')

    # Vehicles Table
    c.execute('''CREATE TABLE IF NOT EXISTS vehicles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        make TEXT NOT NULL,
        model TEXT NOT NULL,
        year INTEGER NOT NULL,
        color TEXT,
        vin TEXT UNIQUE,
        price REAL NOT NULL,
        mileage INTEGER DEFAULT 0,
        fuel_type TEXT DEFAULT 'Petrol',
        transmission TEXT DEFAULT 'Automatic',
        status TEXT DEFAULT 'available',  -- available / sold / reserved
        description TEXT,
        image TEXT DEFAULT 'car_default.png',
        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        added_by INTEGER,
        FOREIGN KEY (added_by) REFERENCES users(id)
    )''')

    # Sales Table
    c.execute('''CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        vehicle_id INTEGER NOT NULL,
        sale_date DATE NOT NULL,
        sale_price REAL NOT NULL,
        discount REAL DEFAULT 0,
        tax_rate REAL DEFAULT 0.15,
        payment_status TEXT DEFAULT 'pending',  -- pending / partial / paid
        payment_method TEXT DEFAULT 'cash',
        staff_id INTEGER,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (customer_id) REFERENCES customers(id),
        FOREIGN KEY (vehicle_id) REFERENCES vehicles(id),
        FOREIGN KEY (staff_id) REFERENCES users(id)
    )''')

    # Payments Table
    c.execute('''CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sale_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        payment_date DATE NOT NULL,
        payment_method TEXT DEFAULT 'cash',
        reference TEXT,
        notes TEXT,
        recorded_by INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (sale_id) REFERENCES sales(id),
        FOREIGN KEY (recorded_by) REFERENCES users(id)
    )''')

    # Bookings (Test Drive & Appointments)
    c.execute('''CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        vehicle_id INTEGER NOT NULL,
        booking_type TEXT DEFAULT 'test_drive',  -- test_drive / service / appointment
        booking_date DATE NOT NULL,
        booking_time TEXT NOT NULL,
        duration_minutes INTEGER DEFAULT 60,
        status TEXT DEFAULT 'scheduled',  -- scheduled / completed / cancelled / no_show
        staff_id INTEGER,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (customer_id) REFERENCES customers(id),
        FOREIGN KEY (vehicle_id) REFERENCES vehicles(id),
        FOREIGN KEY (staff_id) REFERENCES users(id)
    )''')

    # Seed Admin User
    admin_pw = hashlib.sha256('admin123'.encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO users (username, password, full_name, email, role) VALUES (?, ?, ?, ?, ?)",
              ('admin', admin_pw, 'System Administrator', 'admin@csms.com', 'admin'))

    # Seed Staff User
    staff_pw = hashlib.sha256('staff123'.encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO users (username, password, full_name, email, role) VALUES (?, ?, ?, ?, ?)",
              ('staff', staff_pw, 'Sales Staff', 'staff@csms.com', 'staff'))

    # Seed Sample Vehicles
    sample_vehicles = [
        ('Toyota', 'Camry', 2023, 'Pearl White', 'VIN001', 28500, 0, 'Petrol', 'Automatic', 'available'),
        ('Honda', 'Civic', 2024, 'Midnight Blue', 'VIN002', 24900, 0, 'Petrol', 'Manual', 'available'),
        ('BMW', '3 Series', 2023, 'Space Grey', 'VIN003', 52000, 0, 'Petrol', 'Automatic', 'available'),
        ('Mercedes-Benz', 'C-Class', 2024, 'Obsidian Black', 'VIN004', 58500, 0, 'Petrol', 'Automatic', 'available'),
        ('Ford', 'Mustang', 2023, 'Race Red', 'VIN005', 38900, 500, 'Petrol', 'Manual', 'available'),
        ('Tesla', 'Model 3', 2024, 'Ultra Red', 'VIN006', 42000, 0, 'Electric', 'Automatic', 'available'),
        ('Audi', 'A4', 2023, 'Glacier White', 'VIN007', 47000, 0, 'Petrol', 'Automatic', 'reserved'),
        ('Hyundai', 'Tucson', 2024, 'Amazon Grey', 'VIN008', 31500, 0, 'Hybrid', 'Automatic', 'available'),
    ]
    for v in sample_vehicles:
        c.execute("INSERT OR IGNORE INTO vehicles (make, model, year, color, vin, price, mileage, fuel_type, transmission, status) VALUES (?,?,?,?,?,?,?,?,?,?)", v)

    # Seed Sample Customers
    sample_customers = [
        ('James Anderson', 'james@email.com', '+1-555-0101', '123 Oak Street', 'ID001', 'Interested in luxury vehicles'),
        ('Sarah Mitchell', 'sarah@email.com', '+1-555-0102', '456 Pine Avenue', 'ID002', 'Returning customer'),
        ('Robert Chen', 'rchen@email.com', '+1-555-0103', '789 Maple Drive', 'ID003', 'Looking for SUV'),
        ('Emma Wilson', 'emma@email.com', '+1-555-0104', '321 Cedar Lane', 'ID004', 'First-time buyer'),
    ]
    for cu in sample_customers:
        c.execute("INSERT OR IGNORE INTO customers (name, email, phone, address, id_number, notes) VALUES (?,?,?,?,?,?)", cu)

    conn.commit()
    conn.close()
    print("✅ Database initialized successfully.")


# ─── Auth Decorators ──────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to continue.', 'warning')
            return redirect(url_for('login'))
        # Check if admin has force-logged out this user
        conn = get_db()
        user_row = conn.execute("SELECT force_logout FROM users WHERE id=?", (session['user_id'],)).fetchone()
        conn.close()
        if user_row and user_row['force_logout'] == 1:
            session.clear()
            flash('You have been logged out by an administrator.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


# ─────────────────────────────────────────────────────────────────────
#  AUTH ROUTES
# ─────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        hashed = hash_password(password)

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=? AND password=?",
                            (username, hashed)).fetchone()

        if user:
            # Clear any force_logout flag and record login time
            conn.execute("UPDATE users SET force_logout=0, last_login=CURRENT_TIMESTAMP WHERE id=?", (user['id'],))
            conn.commit()
            conn.close()
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']
            session['role'] = user['role']
            session['photo'] = user['photo']
            flash(f'Welcome back, {user["full_name"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            conn.close()
            flash('Invalid credentials. Please try again.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


# ─────────────────────────────────────────────────────────────────────
#  DASHBOARD
# ─────────────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db()

    stats = {}
    stats['total_vehicles'] = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]
    stats['available_vehicles'] = conn.execute("SELECT COUNT(*) FROM vehicles WHERE status='available'").fetchone()[0]
    stats['total_customers'] = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    stats['total_sales'] = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
    stats['monthly_revenue'] = conn.execute(
        "SELECT COALESCE(SUM(sale_price - discount), 0) FROM sales WHERE strftime('%Y-%m', sale_date) = strftime('%Y-%m', 'now')"
    ).fetchone()[0] or 0
    stats['pending_bookings'] = conn.execute("SELECT COUNT(*) FROM bookings WHERE status='scheduled'").fetchone()[0]

    # Recent Sales
    recent_sales = conn.execute("""
        SELECT s.id, c.name as customer_name, v.make, v.model, v.year,
               s.sale_price, s.payment_status, s.sale_date
        FROM sales s
        JOIN customers c ON s.customer_id = c.id
        JOIN vehicles v ON s.vehicle_id = v.id
        ORDER BY s.created_at DESC LIMIT 5
    """).fetchall()

    # Recent Bookings
    upcoming_bookings = conn.execute("""
        SELECT b.id, c.name as customer_name, v.make, v.model,
               b.booking_date, b.booking_time, b.booking_type, b.status
        FROM bookings b
        JOIN customers c ON b.customer_id = c.id
        JOIN vehicles v ON b.vehicle_id = v.id
        WHERE b.status='scheduled'
        ORDER BY b.booking_date, b.booking_time LIMIT 5
    """).fetchall()

    # Monthly revenue last 6 months
    monthly_data = conn.execute("""
        SELECT strftime('%Y-%m', sale_date) as month,
               SUM(sale_price - discount) as revenue,
               COUNT(*) as count
        FROM sales
        GROUP BY month
        ORDER BY month DESC LIMIT 6
    """).fetchall()

    # Vehicle status breakdown
    vehicle_status = conn.execute("""
        SELECT status, COUNT(*) as count FROM vehicles GROUP BY status
    """).fetchall()

    conn.close()
    # Convert to plain dicts/lists for JSON serialization in templates
    vehicle_status_plain = [{'status': r['status'], 'count': r['count']} for r in vehicle_status]
    monthly_data_plain = [{'month': r['month'], 'revenue': r['revenue'] or 0, 'count': r['count']} for r in monthly_data]
    return render_template('dashboard.html',
                           stats=stats,
                           recent_sales=recent_sales,
                           upcoming_bookings=upcoming_bookings,
                           monthly_data=list(reversed(monthly_data_plain)),
                           vehicle_status=vehicle_status_plain)


# ─────────────────────────────────────────────────────────────────────
#  CUSTOMER ROUTES
# ─────────────────────────────────────────────────────────────────────

@app.route('/customers')
@login_required
def customers():
    search = request.args.get('search', '')
    conn = get_db()
    if search:
        rows = conn.execute(
            "SELECT * FROM customers WHERE name LIKE ? OR phone LIKE ? OR email LIKE ? ORDER BY created_at DESC",
            (f'%{search}%', f'%{search}%', f'%{search}%')
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM customers ORDER BY created_at DESC").fetchall()
    conn.close()
    return render_template('customers.html', customers=rows, search=search)


@app.route('/customers/add', methods=['GET', 'POST'])
@login_required
def add_customer():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form.get('email', '').strip()
        phone = request.form['phone'].strip()
        address = request.form.get('address', '').strip()
        id_number = request.form.get('id_number', '').strip()
        notes = request.form.get('notes', '').strip()

        conn = get_db()
        conn.execute(
            "INSERT INTO customers (name, email, phone, address, id_number, notes, created_by) VALUES (?,?,?,?,?,?,?)",
            (name, email, phone, address, id_number, notes, session['user_id'])
        )
        conn.commit()
        conn.close()
        flash('Customer added successfully!', 'success')
        return redirect(url_for('customers'))
    return render_template('customer_form.html', customer=None, action='Add')


@app.route('/customers/edit/<int:cid>', methods=['GET', 'POST'])
@login_required
def edit_customer(cid):
    conn = get_db()
    customer = conn.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone()

    if request.method == 'POST':
        conn.execute(
            "UPDATE customers SET name=?, email=?, phone=?, address=?, id_number=?, notes=? WHERE id=?",
            (request.form['name'], request.form.get('email'), request.form['phone'],
             request.form.get('address'), request.form.get('id_number'), request.form.get('notes'), cid)
        )
        conn.commit()
        conn.close()
        flash('Customer updated successfully!', 'success')
        return redirect(url_for('customers'))
    conn.close()
    return render_template('customer_form.html', customer=customer, action='Edit')


@app.route('/customers/delete/<int:cid>', methods=['POST'])
@admin_required
def delete_customer(cid):
    conn = get_db()
    conn.execute("DELETE FROM customers WHERE id=?", (cid,))
    conn.commit()
    conn.close()
    flash('Customer deleted.', 'info')
    return redirect(url_for('customers'))


@app.route('/customers/view/<int:cid>')
@login_required
def view_customer(cid):
    conn = get_db()
    customer = conn.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone()
    purchase_history = conn.execute("""
        SELECT s.id, v.make, v.model, v.year, s.sale_price, s.sale_date, s.payment_status
        FROM sales s JOIN vehicles v ON s.vehicle_id=v.id
        WHERE s.customer_id=? ORDER BY s.sale_date DESC
    """, (cid,)).fetchall()
    bookings = conn.execute("""
        SELECT b.*, v.make, v.model FROM bookings b
        JOIN vehicles v ON b.vehicle_id=v.id
        WHERE b.customer_id=? ORDER BY b.booking_date DESC
    """, (cid,)).fetchall()
    conn.close()
    return render_template('customer_detail.html', customer=customer,
                           purchase_history=purchase_history, bookings=bookings)


# ─────────────────────────────────────────────────────────────────────
#  VEHICLE ROUTES
# ─────────────────────────────────────────────────────────────────────

@app.route('/vehicles')
@login_required
def vehicles():
    search = request.args.get('search', '')
    status_filter = request.args.get('status', '')
    fuel_filter = request.args.get('fuel', '')

    conn = get_db()
    query = "SELECT * FROM vehicles WHERE 1=1"
    params = []

    if search:
        query += " AND (make LIKE ? OR model LIKE ? OR vin LIKE ?)"
        params += [f'%{search}%', f'%{search}%', f'%{search}%']
    if status_filter:
        query += " AND status=?"
        params.append(status_filter)
    if fuel_filter:
        query += " AND fuel_type=?"
        params.append(fuel_filter)

    query += " ORDER BY added_at DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return render_template('vehicles.html', vehicles=rows, search=search,
                           status_filter=status_filter, fuel_filter=fuel_filter)


@app.route('/vehicles/add', methods=['GET', 'POST'])
@login_required
def add_vehicle():
    if request.method == 'POST':
        conn = get_db()
        conn.execute("""
            INSERT INTO vehicles (make, model, year, color, vin, price, mileage,
                fuel_type, transmission, status, description, added_by)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            request.form['make'], request.form['model'], request.form['year'],
            request.form.get('color'), request.form.get('vin'),
            float(request.form['price']), int(request.form.get('mileage', 0)),
            request.form.get('fuel_type', 'Petrol'), request.form.get('transmission', 'Automatic'),
            request.form.get('status', 'available'), request.form.get('description'),
            session['user_id']
        ))
        conn.commit()
        conn.close()
        flash('Vehicle added to inventory!', 'success')
        return redirect(url_for('vehicles'))
    return render_template('vehicle_form.html', vehicle=None, action='Add')


@app.route('/vehicles/edit/<int:vid>', methods=['GET', 'POST'])
@login_required
def edit_vehicle(vid):
    conn = get_db()
    vehicle = conn.execute("SELECT * FROM vehicles WHERE id=?", (vid,)).fetchone()

    if request.method == 'POST':
        conn.execute("""
            UPDATE vehicles SET make=?, model=?, year=?, color=?, vin=?, price=?,
                mileage=?, fuel_type=?, transmission=?, status=?, description=?
            WHERE id=?
        """, (
            request.form['make'], request.form['model'], request.form['year'],
            request.form.get('color'), request.form.get('vin'),
            float(request.form['price']), int(request.form.get('mileage', 0)),
            request.form.get('fuel_type'), request.form.get('transmission'),
            request.form.get('status'), request.form.get('description'), vid
        ))
        conn.commit()
        conn.close()
        flash('Vehicle updated!', 'success')
        return redirect(url_for('vehicles'))
    conn.close()
    return render_template('vehicle_form.html', vehicle=vehicle, action='Edit')


@app.route('/vehicles/delete/<int:vid>', methods=['POST'])
@admin_required
def delete_vehicle(vid):
    conn = get_db()
    conn.execute("DELETE FROM vehicles WHERE id=?", (vid,))
    conn.commit()
    conn.close()
    flash('Vehicle removed from inventory.', 'info')
    return redirect(url_for('vehicles'))


# ─────────────────────────────────────────────────────────────────────
#  SALES ROUTES
# ─────────────────────────────────────────────────────────────────────

@app.route('/sales')
@login_required
def sales():
    conn = get_db()
    rows = conn.execute("""
        SELECT s.*, c.name as customer_name, v.make, v.model, v.year,
               u.full_name as staff_name
        FROM sales s
        JOIN customers c ON s.customer_id=c.id
        JOIN vehicles v ON s.vehicle_id=v.id
        LEFT JOIN users u ON s.staff_id=u.id
        ORDER BY s.created_at DESC
    """).fetchall()
    conn.close()
    return render_template('sales.html', sales=rows)


@app.route('/sales/new', methods=['GET', 'POST'])
@login_required
def new_sale():
    conn = get_db()

    if request.method == 'POST':
        customer_id = request.form['customer_id']
        vehicle_id = request.form['vehicle_id']
        sale_price = float(request.form['sale_price'])
        discount = float(request.form.get('discount', 0))
        tax_rate = float(request.form.get('tax_rate', 0.15))
        payment_method = request.form.get('payment_method', 'cash')
        payment_status = request.form.get('payment_status', 'pending')
        notes = request.form.get('notes', '')
        sale_date = request.form.get('sale_date') or date.today().isoformat()

        conn.execute("""
            INSERT INTO sales (customer_id, vehicle_id, sale_date, sale_price, discount,
                tax_rate, payment_status, payment_method, staff_id, notes)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """, (customer_id, vehicle_id, sale_date, sale_price, discount,
              tax_rate, payment_status, payment_method, session['user_id'], notes))

        # Mark vehicle as sold
        conn.execute("UPDATE vehicles SET status='sold' WHERE id=?", (vehicle_id,))
        conn.commit()
        sale_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

        # Auto-create payment if fully paid
        if payment_status == 'paid':
            final_price = (sale_price - discount) * (1 + tax_rate)
            conn.execute("""
                INSERT INTO payments (sale_id, amount, payment_date, payment_method, recorded_by)
                VALUES (?,?,?,?,?)
            """, (sale_id, final_price, sale_date, payment_method, session['user_id']))
            conn.commit()

        conn.close()
        flash('Sale recorded successfully!', 'success')
        return redirect(url_for('invoice', sale_id=sale_id))

    customers_list = conn.execute("SELECT id, name, phone FROM customers ORDER BY name").fetchall()
    vehicles_list = conn.execute(
        "SELECT id, make, model, year, price FROM vehicles WHERE status='available' ORDER BY make"
    ).fetchall()
    conn.close()
    return render_template('sale_form.html', customers=customers_list, vehicles=vehicles_list)


@app.route('/sales/invoice/<int:sale_id>')
@login_required
def invoice(sale_id):
    conn = get_db()
    sale = conn.execute("""
        SELECT s.*, c.name as customer_name, c.email as customer_email,
               c.phone as customer_phone, c.address as customer_address,
               v.make, v.model, v.year, v.color, v.vin,
               u.full_name as staff_name
        FROM sales s
        JOIN customers c ON s.customer_id=c.id
        JOIN vehicles v ON s.vehicle_id=v.id
        LEFT JOIN users u ON s.staff_id=u.id
        WHERE s.id=?
    """, (sale_id,)).fetchone()

    payments = conn.execute(
        "SELECT * FROM payments WHERE sale_id=? ORDER BY payment_date",
        (sale_id,)
    ).fetchall()
    conn.close()
    return render_template('invoice.html', sale=sale, payments=payments)


@app.route('/sales/invoice/<int:sale_id>/pdf')
@login_required
def invoice_pdf(sale_id):
    """Generate PDF invoice using ReportLab."""
    conn = get_db()
    sale = conn.execute("""
        SELECT s.*, c.name as customer_name, c.email as customer_email,
               c.phone as customer_phone, c.address as customer_address,
               v.make, v.model, v.year, v.color, v.vin,
               u.full_name as staff_name
        FROM sales s
        JOIN customers c ON s.customer_id=c.id
        JOIN vehicles v ON s.vehicle_id=v.id
        LEFT JOIN users u ON s.staff_id=u.id
        WHERE s.id=?
    """, (sale_id,)).fetchone()
    conn.close()

    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            rightMargin=20*mm, leftMargin=20*mm,
                            topMargin=20*mm, bottomMargin=20*mm)
    styles = getSampleStyleSheet()
    story = []

    # Header
    title_style = ParagraphStyle('Title', parent=styles['Heading1'],
                                 fontSize=24, textColor=colors.HexColor('#1a1a2e'), spaceAfter=6)
    subtitle_style = ParagraphStyle('Sub', parent=styles['Normal'],
                                    fontSize=10, textColor=colors.grey)

    story.append(Paragraph("🚗 CSMS Car Showroom", title_style))
    story.append(Paragraph("123 Auto Boulevard, City — Tel: +1-800-CSMS", subtitle_style))
    story.append(Spacer(1, 10*mm))

    inv_style = ParagraphStyle('Inv', parent=styles['Heading2'],
                               fontSize=14, textColor=colors.HexColor('#e94560'))
    story.append(Paragraph(f"INVOICE #{sale_id:04d}", inv_style))
    story.append(Paragraph(f"Date: {sale['sale_date']}", subtitle_style))
    story.append(Spacer(1, 6*mm))

    # Customer info
    story.append(Paragraph("<b>Bill To:</b>", styles['Normal']))
    story.append(Paragraph(sale['customer_name'], styles['Normal']))
    story.append(Paragraph(sale['customer_phone'] or 'N/A', styles['Normal']))
    story.append(Paragraph(sale['customer_address'] or 'N/A', styles['Normal']))
    story.append(Spacer(1, 6*mm))

    # Vehicle details
    story.append(Paragraph("<b>Vehicle Details:</b>", styles['Normal']))
    veh_data = [
        ['Make / Model', f"{sale['make']} {sale['model']}"],
        ['Year', str(sale['year'])],
        ['Color', sale['color'] or 'N/A'],
        ['VIN', sale['vin'] or 'N/A'],
    ]
    veh_table = Table(veh_data, colWidths=[60*mm, 100*mm])
    veh_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0f0f0')),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(veh_table)
    story.append(Spacer(1, 6*mm))

    # Pricing
    base = sale['sale_price']
    disc = sale['discount'] or 0
    subtotal = base - disc
    tax = subtotal * (sale['tax_rate'] or 0.15)
    total = subtotal + tax

    price_data = [
        ['Description', 'Amount'],
        ['Base Price', f"${base:,.2f}"],
        ['Discount', f"-${disc:,.2f}"],
        ['Subtotal', f"${subtotal:,.2f}"],
        [f"Tax ({(sale['tax_rate'] or 0.15)*100:.0f}%)", f"${tax:,.2f}"],
        ['TOTAL', f"${total:,.2f}"],
    ]
    price_table = Table(price_data, colWidths=[100*mm, 60*mm])
    price_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a1a2e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e94560')),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.white),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(price_table)
    story.append(Spacer(1, 6*mm))

    # Footer
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'],
                                  fontSize=9, textColor=colors.grey)
    story.append(Paragraph(f"Payment Status: <b>{sale['payment_status'].upper()}</b>", styles['Normal']))
    story.append(Paragraph(f"Served by: {sale['staff_name'] or 'N/A'}", footer_style))
    story.append(Spacer(1, 10*mm))
    story.append(Paragraph("Thank you for your purchase! — CSMS Car Showroom", footer_style))

    doc.build(story)
    buffer.seek(0)
    return send_file(buffer, mimetype='application/pdf',
                     download_name=f'invoice_{sale_id:04d}.pdf')


# ─────────────────────────────────────────────────────────────────────
#  PAYMENT ROUTES
# ─────────────────────────────────────────────────────────────────────

@app.route('/payments')
@login_required
def payments():
    conn = get_db()
    rows = conn.execute("""
        SELECT p.*, s.sale_price, c.name as customer_name, v.make, v.model,
               u.full_name as recorded_by_name
        FROM payments p
        JOIN sales s ON p.sale_id=s.id
        JOIN customers c ON s.customer_id=c.id
        JOIN vehicles v ON s.vehicle_id=v.id
        LEFT JOIN users u ON p.recorded_by=u.id
        ORDER BY p.created_at DESC
    """).fetchall()
    conn.close()
    return render_template('payments.html', payments=rows)


@app.route('/payments/add', methods=['GET', 'POST'])
@login_required
def add_payment():
    conn = get_db()
    if request.method == 'POST':
        conn.execute("""
            INSERT INTO payments (sale_id, amount, payment_date, payment_method, reference, notes, recorded_by)
            VALUES (?,?,?,?,?,?,?)
        """, (
            request.form['sale_id'], float(request.form['amount']),
            request.form['payment_date'], request.form.get('payment_method', 'cash'),
            request.form.get('reference'), request.form.get('notes'),
            session['user_id']
        ))
        # Update sale payment status
        sale_id = int(request.form['sale_id'])
        total_paid = conn.execute(
            "SELECT SUM(amount) FROM payments WHERE sale_id=?", (sale_id,)
        ).fetchone()[0] or 0
        sale = conn.execute("SELECT sale_price, discount, tax_rate FROM sales WHERE id=?", (sale_id,)).fetchone()
        total_due = (sale['sale_price'] - (sale['discount'] or 0)) * (1 + (sale['tax_rate'] or 0.15))

        if total_paid >= total_due:
            status = 'paid'
        elif total_paid > 0:
            status = 'partial'
        else:
            status = 'pending'

        conn.execute("UPDATE sales SET payment_status=? WHERE id=?", (status, sale_id))
        conn.commit()
        conn.close()
        flash('Payment recorded!', 'success')
        return redirect(url_for('payments'))

    pending_sales = conn.execute("""
        SELECT s.id, c.name, v.make, v.model, s.sale_price, s.discount, s.tax_rate
        FROM sales s JOIN customers c ON s.customer_id=c.id JOIN vehicles v ON s.vehicle_id=v.id
        WHERE s.payment_status != 'paid' ORDER BY s.sale_date DESC
    """).fetchall()
    conn.close()
    return render_template('payment_form.html', pending_sales=pending_sales)


# ─────────────────────────────────────────────────────────────────────
#  BOOKING ROUTES
# ─────────────────────────────────────────────────────────────────────

@app.route('/bookings')
@login_required
def bookings():
    conn = get_db()
    rows = conn.execute("""
        SELECT b.*, c.name as customer_name, c.phone as customer_phone,
               v.make, v.model, v.year, u.full_name as staff_name
        FROM bookings b
        JOIN customers c ON b.customer_id=c.id
        JOIN vehicles v ON b.vehicle_id=v.id
        LEFT JOIN users u ON b.staff_id=u.id
        ORDER BY b.booking_date DESC, b.booking_time DESC
    """).fetchall()
    conn.close()
    return render_template('bookings.html', bookings=rows)


@app.route('/bookings/add', methods=['GET', 'POST'])
@login_required
def add_booking():
    conn = get_db()
    if request.method == 'POST':
        conn.execute("""
            INSERT INTO bookings (customer_id, vehicle_id, booking_type, booking_date,
                booking_time, duration_minutes, status, staff_id, notes)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            request.form['customer_id'], request.form['vehicle_id'],
            request.form.get('booking_type', 'test_drive'),
            request.form['booking_date'], request.form['booking_time'],
            int(request.form.get('duration_minutes', 60)),
            'scheduled', session['user_id'],
            request.form.get('notes')
        ))
        conn.commit()
        conn.close()
        flash('Booking scheduled successfully!', 'success')
        return redirect(url_for('bookings'))

    customers_list = conn.execute("SELECT id, name, phone FROM customers ORDER BY name").fetchall()
    vehicles_list = conn.execute(
        "SELECT id, make, model, year FROM vehicles WHERE status != 'sold' ORDER BY make"
    ).fetchall()
    conn.close()
    return render_template('booking_form.html',
                           customers=customers_list, vehicles=vehicles_list,
                           booking=None, action='Add')


@app.route('/bookings/update_status/<int:bid>', methods=['POST'])
@login_required
def update_booking_status(bid):
    new_status = request.form.get('status')
    conn = get_db()
    conn.execute("UPDATE bookings SET status=? WHERE id=?", (new_status, bid))
    conn.commit()
    conn.close()
    flash(f'Booking marked as {new_status}.', 'success')
    return redirect(url_for('bookings'))


@app.route('/bookings/delete/<int:bid>', methods=['POST'])
@login_required
def delete_booking(bid):
    conn = get_db()
    conn.execute("DELETE FROM bookings WHERE id=?", (bid,))
    conn.commit()
    conn.close()
    flash('Booking deleted.', 'info')
    return redirect(url_for('bookings'))


# ─────────────────────────────────────────────────────────────────────
#  REPORTS
# ─────────────────────────────────────────────────────────────────────

@app.route('/reports')
@login_required
def reports():
    conn = get_db()

    # Sales summary
    total_revenue = conn.execute(
        "SELECT COALESCE(SUM(sale_price - discount), 0) FROM sales WHERE payment_status='paid'"
    ).fetchone()[0] or 0

    total_sales_count = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]

    # Monthly sales data (last 12 months)
    monthly = conn.execute("""
        SELECT strftime('%Y-%m', sale_date) as month,
               COUNT(*) as count,
               SUM(sale_price - discount) as revenue
        FROM sales
        GROUP BY month ORDER BY month DESC LIMIT 12
    """).fetchall()

    # Top vehicles sold
    top_vehicles = conn.execute("""
        SELECT v.make || ' ' || v.model || ' ' || v.year as name,
               COUNT(*) as sold_count,
               SUM(s.sale_price) as total_revenue
        FROM sales s JOIN vehicles v ON s.vehicle_id=v.id
        GROUP BY v.id ORDER BY sold_count DESC LIMIT 5
    """).fetchall()

    # Inventory summary
    inv_summary = conn.execute("""
        SELECT make, COUNT(*) as total,
               SUM(CASE WHEN status='available' THEN 1 ELSE 0 END) as available,
               SUM(CASE WHEN status='sold' THEN 1 ELSE 0 END) as sold,
               MIN(price) as min_price, MAX(price) as max_price
        FROM vehicles GROUP BY make ORDER BY total DESC
    """).fetchall()

    # Top customers
    top_customers = conn.execute("""
        SELECT c.name, COUNT(*) as purchases, SUM(s.sale_price) as total_spent
        FROM sales s JOIN customers c ON s.customer_id=c.id
        GROUP BY c.id ORDER BY total_spent DESC LIMIT 5
    """).fetchall()

    # Payment status summary
    payment_summary = conn.execute("""
        SELECT payment_status, COUNT(*) as count,
               SUM(sale_price - discount) as total
        FROM sales GROUP BY payment_status
    """).fetchall()

    conn.close()
    # Convert to plain dicts for JSON serialization
    monthly_plain = [{'month': r['month'], 'count': r['count'], 'revenue': r['revenue'] or 0} for r in monthly]
    payment_summary_plain = [{'status': r['payment_status'], 'count': r['count'], 'total': r['total'] or 0} for r in payment_summary]
    return render_template('reports.html',
                           total_revenue=total_revenue,
                           total_sales_count=total_sales_count,
                           monthly=list(reversed(monthly_plain)),
                           top_vehicles=top_vehicles,
                           inv_summary=inv_summary,
                           top_customers=top_customers,
                           payment_summary=payment_summary_plain)


# ─────────────────────────────────────────────────────────────────────
#  USER MANAGEMENT & PROFILE
# ─────────────────────────────────────────────────────────────────────

@app.route('/users')
@admin_required
def users():
    conn = get_db()
    rows = conn.execute("SELECT * FROM users ORDER BY role, full_name").fetchall()
    conn.close()
    return render_template('users.html', users=rows)


@app.route('/users/add', methods=['GET', 'POST'])
@admin_required
def add_user():
    if request.method == 'POST':
        conn = get_db()
        conn.execute("""
            INSERT INTO users (username, password, full_name, email, phone, role)
            VALUES (?,?,?,?,?,?)
        """, (
            request.form['username'],
            hash_password(request.form['password']),
            request.form['full_name'],
            request.form.get('email'),
            request.form.get('phone'),
            request.form.get('role', 'staff')
        ))
        conn.commit()
        conn.close()
        flash('User created successfully!', 'success')
        return redirect(url_for('users'))
    return render_template('user_form.html', user=None, action='Add')


@app.route('/users/delete/<int:uid>', methods=['POST'])
@admin_required
def delete_user(uid):
    if uid == session['user_id']:
        flash("You cannot delete your own account.", 'danger')
        return redirect(url_for('users'))
    conn = get_db()
    conn.execute("DELETE FROM users WHERE id=?", (uid,))
    conn.commit()
    conn.close()
    flash('User deleted.', 'info')
    return redirect(url_for('users'))


@app.route('/users/force_logout/<int:uid>', methods=['POST'])
@admin_required
def force_logout_user(uid):
    if uid == session['user_id']:
        flash("You cannot force-logout yourself.", 'danger')
        return redirect(url_for('users'))
    conn = get_db()
    user = conn.execute("SELECT full_name FROM users WHERE id=?", (uid,)).fetchone()
    if user:
        conn.execute("UPDATE users SET force_logout=1 WHERE id=?", (uid,))
        conn.commit()
        flash(f'{user["full_name"]} has been logged out.', 'success')
    conn.close()
    return redirect(url_for('users'))


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (session['user_id'],)).fetchone()

    if request.method == 'POST':
        full_name = request.form['full_name']
        email = request.form.get('email')
        phone = request.form.get('phone')
        new_password = request.form.get('new_password')

        if new_password:
            conn.execute(
                "UPDATE users SET full_name=?, email=?, phone=?, password=? WHERE id=?",
                (full_name, email, phone, hash_password(new_password), session['user_id'])
            )
        else:
            conn.execute(
                "UPDATE users SET full_name=?, email=?, phone=? WHERE id=?",
                (full_name, email, phone, session['user_id'])
            )
        conn.commit()
        session['full_name'] = full_name
        conn.close()
        flash('Profile updated!', 'success')
        return redirect(url_for('profile'))

    conn.close()
    return render_template('profile.html', user=user)


# ─────────────────────────────────────────────────────────────────────
#  API ENDPOINTS (for AJAX)
# ─────────────────────────────────────────────────────────────────────

@app.route('/api/vehicle/<int:vid>')
@login_required
def api_vehicle(vid):
    conn = get_db()
    v = conn.execute("SELECT * FROM vehicles WHERE id=?", (vid,)).fetchone()
    conn.close()
    if v:
        return jsonify(dict(v))
    return jsonify({'error': 'Not found'}), 404


# ─────────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    init_db()
    print("\n🚗 Car Showroom Management System")
    print("=" * 40)
    print("🌐 URL: http://127.0.0.1:5000")
    print("👤 Admin: admin / admin123")
    print("👤 Staff: staff / staff123")
    print("=" * 40)
    app.run(debug=True)
