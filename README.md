# StockMaster — Inventory & Stock Management System

A lightweight, professional web application for small businesses to manage products,
inventory, suppliers, purchases, sales, and reports.

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.9+ · Flask · Flask-SQLAlchemy |
| Database | SQLite (file: `instance/inventory.db`) |
| Frontend | HTML5 · CSS3 · Vanilla JavaScript |
| Charts | Chart.js (CDN) |

## Features

- **Dashboard** — Live KPI cards, sales trend chart, top-selling products, low-stock & out-of-stock alerts
- **Products** — Add, edit, delete with SKU uniqueness, search, filter by category/status
- **Categories** — Full CRUD with duplicate name prevention and dependency checks
- **Suppliers** — Full CRUD with purchase history view and dependency checks
- **Purchases** — Multi-product purchase orders, receive stock atomically, full history
- **Sales** — Multi-product sales, real-time stock validation, printable invoices, atomic transactions
- **Inventory** — Manual stock adjustments (in/out/damaged), full movement history with filters
- **Reports** — Sales, purchases, stock, valuation, and movement reports with CSV export
- **Authentication** — Secure admin login/logout with bcrypt password hashing

## Installation

```bash
# 1. Navigate into the project directory
cd inventory-system

# 2. Create a virtual environment
python -m venv venv

# 3. Activate the virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt
```

## Running the Application

```bash
# Start the development server
python run.py
```

Open your browser at: **http://localhost:5000**

## Default Admin Credentials

| Field | Value |
|---|---|
| Username | `admin` |
| Password | `admin123` |

> **Important:** Change this password in production. Set a strong `SECRET_KEY`
> environment variable before deploying.

## Loading Demo Data (Optional)

```bash
python seed.py
```

This creates 4 categories, 3 suppliers, 8 products, 2 purchase orders, and 7 days of sales.

## Project Structure

```
inventory-system/
├── app/
│   ├── __init__.py          # Flask app factory + login_required decorator
│   ├── extensions.py        # SQLAlchemy db instance
│   ├── models.py            # All SQLAlchemy models
│   ├── auth/routes.py       # Login / Logout
│   ├── dashboard/routes.py  # Dashboard KPIs and charts
│   ├── categories/routes.py
│   ├── suppliers/routes.py
│   ├── products/routes.py
│   ├── purchases/routes.py
│   ├── sales/routes.py
│   ├── inventory/routes.py
│   └── reports/routes.py
├── templates/               # Jinja2 HTML templates
│   ├── base.html
│   ├── auth/login.html
│   ├── dashboard/index.html
│   ├── categories/
│   ├── suppliers/
│   ├── products/
│   ├── purchases/
│   ├── sales/
│   ├── inventory/
│   ├── reports/
│   └── errors/
├── static/
│   ├── css/style.css
│   └── js/main.js
├── instance/
│   └── inventory.db         # SQLite database (auto-created on first run)
├── config.py
├── requirements.txt
├── seed.py
└── run.py
```

## Database Tables

| Table | Purpose |
|---|---|
| `users` | Admin authentication |
| `categories` | Product categories |
| `suppliers` | Supplier contact info |
| `products` | Product catalog with stock level |
| `purchases` | Purchase order headers |
| `purchase_items` | Line items per purchase (multi-product) |
| `sales` | Sale headers with invoice number |
| `sale_items` | Line items per sale (multi-product) |
| `stock_movements` | Audit log for every stock change |

## Business Rules Enforced

1. Stock never goes negative — validated before every deduction
2. Purchases increase stock only when marked as received
3. A purchase cannot be received twice
4. All stock mutations are wrapped in SQLAlchemy transactions
5. Sales are atomic — if any item fails validation, no stock is changed
6. Every stock change creates a `StockMovement` record
7. SKU values are unique (DB constraint + application check)
8. Category names are unique (application check)

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `SECRET_KEY` | Flask session secret | `dev-secret-key-change-in-production` |
| `DATABASE_URL` | SQLAlchemy database URI | `sqlite:///instance/inventory.db` |

## Production Note

Before going live:
1. Set `SECRET_KEY` to a long random string
2. Change the default admin password
3. Set `DEBUG=False` in `run.py`
