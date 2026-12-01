from datetime import datetime, date
from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session as flask_session)
from app.extensions import db
from app.models import Sale, SaleItem, Product, StockMovement
from app import login_required

sales_bp = Blueprint('sales', __name__, url_prefix='/sales')


def _generate_invoice_number():
    today = date.today()
    prefix = f"INV-{today.strftime('%Y%m%d')}"
    count = Sale.query.filter(
        Sale.invoice_number.like(f'{prefix}-%')
    ).count()
    return f"{prefix}-{str(count + 1).zfill(4)}"


@sales_bp.route('/')
@login_required
def index():
    sales = Sale.query.order_by(Sale.sale_date.desc()).all()
    return render_template('sales/index.html', sales=sales)


@sales_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new():
    products = Product.query.filter(
        Product.is_active == True,
        Product.quantity_in_stock > 0
    ).order_by(Product.name).all()

    if request.method == 'POST':
        notes = request.form.get('notes', '').strip()

        # Parse line items
        items_data = []
        i = 0
        while True:
            pid_key = f'product_id_{i}'
            if pid_key not in request.form:
                break
            pid = request.form.get(pid_key, '').strip()
            qty = request.form.get(f'quantity_{i}', '').strip()
            price = request.form.get(f'unit_price_{i}', '').strip()
            if pid:
                items_data.append({'product_id': pid, 'quantity': qty, 'unit_price': price})
            i += 1

        if not items_data:
            flash('At least one line item is required.', 'danger')
            return render_template('sales/form.html', products=products,
                                   form_data=request.form)

        errors = []
        parsed_items = []
        for idx, item in enumerate(items_data):
            try:
                pid = int(item['product_id'])
                qty = int(item['quantity'])
                price = float(item['unit_price'])
                if qty <= 0:
                    errors.append(f'Row {idx + 1}: Quantity must be greater than 0.')
                if price < 0:
                    errors.append(f'Row {idx + 1}: Unit price cannot be negative.')
                parsed_items.append({'product_id': pid, 'quantity': qty,
                                     'unit_price': price})
            except (ValueError, TypeError):
                errors.append(f'Row {idx + 1}: Invalid quantity or price.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('sales/form.html', products=products,
                                   form_data=request.form)

        # Stock validation — check ALL items before making ANY change
        stock_errors = []
        for item in parsed_items:
            product = Product.query.get(item['product_id'])
            if not product:
                stock_errors.append(f'Product ID {item["product_id"]} not found.')
            elif product.quantity_in_stock < item['quantity']:
                stock_errors.append(
                    f'Insufficient stock for "{product.name}" '
                    f'(available: {product.quantity_in_stock}, requested: {item["quantity"]}).'
                )

        if stock_errors:
            for e in stock_errors:
                flash(e, 'danger')
            return render_template('sales/form.html', products=products,
                                   form_data=request.form)

        # Atomic transaction — all or nothing
        try:
            invoice_number = _generate_invoice_number()
            total_amount = sum(i['quantity'] * i['unit_price'] for i in parsed_items)

            sale = Sale(
                invoice_number=invoice_number,
                user_id=flask_session.get('user_id'),
                notes=notes,
                total_amount=total_amount,
            )
            db.session.add(sale)
            db.session.flush()

            for item in parsed_items:
                product = Product.query.get(item['product_id'])
                subtotal = item['quantity'] * item['unit_price']

                sale_item = SaleItem(
                    sale_id=sale.id,
                    product_id=product.id,
                    quantity=item['quantity'],
                    unit_price=item['unit_price'],
                    subtotal=subtotal,
                )
                db.session.add(sale_item)

                product.quantity_in_stock -= item['quantity']

                movement = StockMovement(
                    product_id=product.id,
                    movement_type='SALE_OUT',
                    quantity=item['quantity'],
                    reference=invoice_number,
                    note=f'Sale: {invoice_number}',
                    user_id=flask_session.get('user_id'),
                )
                db.session.add(movement)

            db.session.commit()
            flash(f'Sale {invoice_number} recorded successfully.', 'success')
            return redirect(url_for('sales.invoice', id=sale.id))

        except Exception as e:
            db.session.rollback()
            flash(f'Error processing sale: {str(e)}', 'danger')
            return render_template('sales/form.html', products=products,
                                   form_data=request.form)

    return render_template('sales/form.html', products=products, form_data={})


@sales_bp.route('/<int:id>')
@login_required
def detail(id):
    sale = Sale.query.get_or_404(id)
    return render_template('sales/detail.html', sale=sale)


@sales_bp.route('/<int:id>/invoice')
@login_required
def invoice(id):
    sale = Sale.query.get_or_404(id)
    return render_template('sales/invoice.html', sale=sale)
