import csv
import io
from datetime import datetime
from flask import (Blueprint, render_template, request, Response)
from app.extensions import db
from app.models import Sale, SaleItem, Purchase, PurchaseItem, Product, StockMovement
from app import login_required

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')


def _parse_dates(date_from_str, date_to_str):
    date_from = date_to = None
    if date_from_str:
        try:
            date_from = datetime.strptime(date_from_str, '%Y-%m-%d')
        except ValueError:
            pass
    if date_to_str:
        try:
            date_to = datetime.strptime(date_to_str, '%Y-%m-%d')
            date_to = date_to.replace(hour=23, minute=59, second=59)
        except ValueError:
            pass
    return date_from, date_to


def _csv_response(rows, headers, filename):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    writer.writerows(rows)
    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )


# ── Sales Report ─────────────────────────────────────────────────────────────

@reports_bp.route('/sales')
@login_required
def sales():
    date_from_str = request.args.get('date_from', '')
    date_to_str = request.args.get('date_to', '')
    export = request.args.get('export', '')

    date_from, date_to = _parse_dates(date_from_str, date_to_str)

    query = Sale.query
    if date_from:
        query = query.filter(Sale.sale_date >= date_from)
    if date_to:
        query = query.filter(Sale.sale_date <= date_to)
    sales_list = query.order_by(Sale.sale_date.desc()).all()
    total_revenue = sum(s.total_amount for s in sales_list)

    if export == 'csv':
        rows = [[s.invoice_number,
                 s.sale_date.strftime('%Y-%m-%d %H:%M'),
                 len(s.items),
                 f'{s.total_amount:.2f}'] for s in sales_list]
        return _csv_response(rows,
                             ['Invoice Number', 'Date', 'Items', 'Total Amount'],
                             'sales_report.csv')

    return render_template('reports/sales.html',
                           sales=sales_list, total_revenue=total_revenue,
                           date_from=date_from_str, date_to=date_to_str)


# ── Purchases Report ──────────────────────────────────────────────────────────

@reports_bp.route('/purchases')
@login_required
def purchases():
    date_from_str = request.args.get('date_from', '')
    date_to_str = request.args.get('date_to', '')
    supplier_id = request.args.get('supplier_id', '')
    export = request.args.get('export', '')

    date_from, date_to = _parse_dates(date_from_str, date_to_str)

    query = Purchase.query
    if date_from:
        query = query.filter(Purchase.order_date >= date_from)
    if date_to:
        query = query.filter(Purchase.order_date <= date_to)
    if supplier_id and supplier_id.isdigit():
        query = query.filter_by(supplier_id=int(supplier_id))
    purchase_list = query.order_by(Purchase.order_date.desc()).all()
    total_cost = sum(p.total_cost for p in purchase_list)

    from app.models import Supplier
    suppliers = Supplier.query.order_by(Supplier.name).all()

    if export == 'csv':
        rows = [[p.id,
                 p.reference_number,
                 p.supplier.name if p.supplier else 'N/A',
                 p.order_date.strftime('%Y-%m-%d'),
                 p.received_date.strftime('%Y-%m-%d') if p.received_date else '',
                 p.status,
                 f'{p.total_cost:.2f}'] for p in purchase_list]
        return _csv_response(rows,
                             ['ID', 'Reference', 'Supplier', 'Order Date',
                              'Received Date', 'Status', 'Total Cost'],
                             'purchases_report.csv')

    return render_template('reports/purchases.html',
                           purchases=purchase_list, total_cost=total_cost,
                           suppliers=suppliers,
                           date_from=date_from_str, date_to=date_to_str,
                           selected_supplier=supplier_id)


# ── Stock Report ──────────────────────────────────────────────────────────────

@reports_bp.route('/stock')
@login_required
def stock():
    export = request.args.get('export', '')
    products = Product.query.order_by(Product.name).all()

    if export == 'csv':
        rows = [[p.name, p.sku,
                 p.category.name if p.category else 'N/A',
                 p.quantity_in_stock, p.reorder_level,
                 p.unit, p.stock_status] for p in products]
        return _csv_response(rows,
                             ['Product', 'SKU', 'Category', 'Quantity',
                              'Reorder Level', 'Unit', 'Status'],
                             'stock_report.csv')

    return render_template('reports/stock.html', products=products)


# ── Inventory Valuation Report ────────────────────────────────────────────────

@reports_bp.route('/valuation')
@login_required
def valuation():
    export = request.args.get('export', '')
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    grand_total = sum(p.inventory_value for p in products)

    if export == 'csv':
        rows = [[p.name, p.sku, p.quantity_in_stock,
                 f'{p.cost_price:.2f}',
                 f'{p.inventory_value:.2f}'] for p in products]
        return _csv_response(rows,
                             ['Product', 'SKU', 'Quantity', 'Cost Price', 'Total Value'],
                             'valuation_report.csv')

    return render_template('reports/valuation.html',
                           products=products, grand_total=grand_total)


# ── Stock Movement Report ─────────────────────────────────────────────────────

@reports_bp.route('/movements')
@login_required
def movements():
    date_from_str = request.args.get('date_from', '')
    date_to_str = request.args.get('date_to', '')
    movement_type = request.args.get('movement_type', '')
    export = request.args.get('export', '')

    date_from, date_to = _parse_dates(date_from_str, date_to_str)

    ALL_TYPES = ['PURCHASE_IN', 'SALE_OUT', 'ADJUSTMENT_IN',
                 'ADJUSTMENT_OUT', 'DAMAGED', 'INITIAL']
    query = StockMovement.query
    if date_from:
        query = query.filter(StockMovement.created_at >= date_from)
    if date_to:
        query = query.filter(StockMovement.created_at <= date_to)
    if movement_type and movement_type in ALL_TYPES:
        query = query.filter_by(movement_type=movement_type)

    movement_list = query.order_by(StockMovement.created_at.desc()).all()

    if export == 'csv':
        rows = [[m.created_at.strftime('%Y-%m-%d %H:%M'),
                 m.product.name,
                 m.movement_type,
                 m.quantity,
                 m.reference,
                 m.note] for m in movement_list]
        return _csv_response(rows,
                             ['Date', 'Product', 'Type', 'Quantity', 'Reference', 'Note'],
                             'movements_report.csv')

    return render_template('reports/movements.html',
                           movements=movement_list, all_types=ALL_TYPES,
                           date_from=date_from_str, date_to=date_to_str,
                           selected_type=movement_type)
