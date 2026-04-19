# 🚗 Car Showroom Management System (CSMS)

A full-stack web application for managing a car dealership — built with Python Flask, SQLite, and Bootstrap.

---

## ✨ Features

| Module | Capabilities |
|---|---|
| **Authentication** | Role-based login (Admin / Staff), session management, password hashing |
| **Customers** | Add/edit/delete customers, view purchase history, search & filter |
| **Vehicles** | Full inventory management, status tracking (available/sold/reserved), search & filter |
| **Sales** | Record sales, link customer + vehicle, live price calculator |
| **Invoicing** | Web invoice view + **PDF download** via ReportLab |
| **Payments** | Track payments, mark invoices as paid/partial/pending |
| **Bookings** | Schedule test drives & appointments, update statuses |
| **Reports** | Revenue charts, top vehicles, top customers, inventory breakdown |
| **User Management** | Admin-only: create/delete users, role assignment |
| **Profile** | Edit name, email, phone, change password |

---

## 🏗️ Technology Stack

- **Backend**: Python 3.x + Flask
- **Database**: SQLite (zero configuration)
- **Frontend**: HTML5, Bootstrap 5.3, Chart.js 4
- **PDF**: ReportLab
- **Auth**: Session-based with SHA-256 password hashing

---

## 📁 Project Structure

```
car_showroom_management/
├── app.py                    # Main application (routes + logic)
├── database.db               # SQLite database (auto-created)
├── requirements.txt
├── README.md
│
├── templates/
│   ├── base.html             # Shared layout with sidebar nav
│   ├── login.html            # Login page
│   ├── dashboard.html        # Dashboard with charts
│   ├── customers.html        # Customer list
│   ├── customer_form.html    # Add/edit customer
│   ├── customer_detail.html  # Customer profile
│   ├── vehicles.html         # Vehicle card grid
│   ├── vehicle_form.html     # Add/edit vehicle
│   ├── sales.html            # Sales list
│   ├── sale_form.html        # New sale with calculator
│   ├── invoice.html          # Invoice viewer
│   ├── payments.html         # Payments list
│   ├── payment_form.html     # Record payment
│   ├── bookings.html         # Bookings list
│   ├── booking_form.html     # Schedule booking
│   ├── reports.html          # Analytics & charts
│   ├── users.html            # User management (admin)
│   ├── user_form.html        # Add user
│   └── profile.html          # My profile
│
└── static/                   # CSS, JS, images (CDN-sourced)
```

---

## 🗄️ Database Schema

```
users         → id, username, password, full_name, email, phone, role, created_at
customers     → id, name, email, phone, address, id_number, notes, created_by
vehicles      → id, make, model, year, color, vin, price, mileage, fuel_type,
                transmission, status, description, added_by
sales         → id, customer_id, vehicle_id, sale_date, sale_price, discount,
                tax_rate, payment_status, payment_method, staff_id, notes
payments      → id, sale_id, amount, payment_date, payment_method, reference,
                recorded_by
bookings      → id, customer_id, vehicle_id, booking_type, booking_date,
                booking_time, duration_minutes, status, staff_id, notes
```

---

## 🚀 Quick Start

### 1. Clone / Extract the project
```bash
cd car_showroom_management
```

### 2. Create virtual environment (recommended)
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the application
```bash
python app.py
```

### 5. Open in browser
```
http://127.0.0.1:5000
```

---

## 🔐 Default Credentials

| Role  | Username | Password  |
|-------|----------|-----------|
| Admin | `admin`  | `admin123` |
| Staff | `staff`  | `staff123` |

> **Admin** can: manage users, delete any record, access all modules  
> **Staff** can: manage customers, vehicles, sales, bookings, payments

---

## 🎯 Key Workflows

### Record a Sale
1. Go to **Sales → New Sale**
2. Select customer + vehicle
3. Price auto-fills from inventory
4. Set discount, tax rate, payment method
5. Click **Record Sale** → redirected to invoice page
6. Download **PDF invoice** with one click

### Schedule Test Drive
1. Go to **Bookings → New Booking**
2. Select customer, vehicle, date/time
3. Choose type: Test Drive / Service / Appointment
4. After the booking: mark as **Completed** or **Cancelled**

### View Analytics
- Go to **Reports** to see:
  - Monthly revenue bar + line chart
  - Payment status doughnut chart
  - Top selling vehicles table
  - Top customers by spending
  - Inventory breakdown by make

---

## 🎨 UI Design

- **Dark theme** with deep navy background
- **Syne font** for headings (geometric, bold)
- **DM Sans** for body text
- **Amber accent** (`#f59e0b`) for CTAs
- Responsive sidebar navigation
- Card-based layout with hover effects
- Professional badge system for statuses

---

## 📚 Academic Notes (Final Year Project)

This project demonstrates:
- **MVC Architecture**: Routes (Controller) + Templates (View) + SQLite (Model)
- **RESTful-style routing**: GET for display, POST for mutations
- **Security**: Password hashing, session auth, role-based access control
- **Database Design**: Normalized tables with FK relationships
- **PDF Generation**: ReportLab for professional invoice output
- **Data Visualization**: Chart.js for analytics dashboards
- **Responsive UI**: Bootstrap 5 grid + custom dark theme

---

*Built with Flask + SQLite + Bootstrap 5 | Car Showroom Management System v1.0*
