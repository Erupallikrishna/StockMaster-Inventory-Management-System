from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, session as flask_session
from app.extensions import db
from app.models import Product, Category, Supplier, Sale, SaleItem, StockMovement
from app import login_required

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@login_required
def index():
    # KPI counts
    total_products = Product.query.filter_by(is_active=True).count()
    total_categories = Category.query.count()
    total_suppliers = Supplier.query.count()

    # Stock KPIs
    total_stock = db.session.query(
        db.func.sum(Product.quantity_in_stock)
    ).filter_by(is_active=True).scalar() or 0

    inventory_value = db.session.query(
        db.func.sum(Product.quantity_in_stock * Product.cost_price)
    ).filter_by(is_active=True).scalar() or 0.0

    # Sales KPIs
    today = date.today()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())

    today_sales = db.session.query(
        db.func.sum(Sale.total_amount)
    ).filter(
        Sale.sale_date >= today_start,
        Sale.sale_date <= today_end
    ).scalar() or 0.0

    month_start = today.replace(day=1)
    month_start_dt = datetime.combine(month_start, datetime.min.time())
    monthly_sales = db.session.query(
        db.func.sum(Sale.total_amount)
    ).filter(Sale.sale_date >= month_start_dt).scalar() or 0.0

    # Alerts
    low_stock = Product.query.filter(
        Product.is_active == True,
        Product.quantity_in_stock > 0,
        Product.quantity_in_stock <= Product.reorder_level,
        Product.reorder_level > 0
    ).order_by(Product.quantity_in_stock).limit(10).all()

    out_of_stock = Product.query.filter(
        Product.is_active == True,
        Product.quantity_in_stock == 0
    ).order_by(Product.name).limit(10).all()

    # Recent transactions
    recent_movements = StockMovement.query.order_by(
        StockMovement.created_at.desc()
    ).limit(10).all()

    # Sales trend — last 7 days
    trend_labels = []
    trend_data = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        d_start = datetime.combine(d, datetime.min.time())
        d_end = datetime.combine(d, datetime.max.time())
        total = db.session.query(db.func.sum(Sale.total_amount)).filter(
            Sale.sale_date >= d_start,
            Sale.sale_date <= d_end
        ).scalar() or 0.0
        trend_labels.append(d.strftime('%b %d'))
        trend_data.append(round(total, 2))

    # Top 5 selling products
    top_products_query = db.session.query(
        Product.name,
        db.func.sum(SaleItem.quantity).label('total_sold')
    ).join(SaleItem, Product.id == SaleItem.product_id
    ).group_by(Product.id
    ).order_by(db.text('total_sold DESC')
    ).limit(5).all()

    top_product_labels = [r[0] for r in top_products_query]
    top_product_data = [int(r[1]) for r in top_products_query]

    return render_template('dashboard/index.html',
                           total_products=total_products,
                           total_categories=total_categories,
                           total_suppliers=total_suppliers,
                           total_stock=total_stock,
                           inventory_value=inventory_value,
                           today_sales=today_sales,
                           monthly_sales=monthly_sales,
                           low_stock=low_stock,
                           out_of_stock=out_of_stock,
                           recent_movements=recent_movements,
                           trend_labels=trend_labels,
                           trend_data=trend_data,
                           top_product_labels=top_product_labels,
                           top_product_data=top_product_data)
