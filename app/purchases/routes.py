from datetime import datetime
from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session as flask_session)
from app.extensions import db
from app.models import Purchase, PurchaseItem, Supplier, Product, StockMovement
from app import login_required

purchases_bp = Blueprint('purchases', __name__, url_prefix='/purchases')


@purchases_bp.route('/')
@login_required
def index():
    purchases = Purchase.query.order_by(Purchase.order_date.desc()).all()
    return render_template('purchases/index.html', purchases=purchases)


@purchases_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new():
    suppliers = Supplier.query.order_by(Supplier.name).all()
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()

    if request.method == 'POST':
        supplier_id = request.form.get('supplier_id') or None
        reference_number = request.form.get('reference_number', '').strip()
        notes = request.form.get('notes', '').strip()

        # Parse line items
        items_data = []
        i = 0
        while True:
            pid_key = f'product_id_{i}'
            qty_key = f'quantity_{i}'
            cost_key = f'unit_cost_{i}'
            if pid_key not in request.form:
                break
            pid = request.form.get(pid_key, '').strip()
            qty = request.form.get(qty_key, '').strip()
            cost = request.form.get(cost_key, '').strip()
            if pid:
                items_data.append({'product_id': pid, 'quantity': qty, 'unit_cost': cost})
            i += 1

        if not items_data:
            flash('At least one line item is required.', 'danger')
            return render_template('purchases/form.html',
                                   suppliers=suppliers, products=products,
                                   form_data=request.form)

        errors = []
        parsed_items = []
        for idx, item in enumerate(items_data):
            try:
                pid = int(item['product_id'])
                qty = int(item['quantity'])
                cost = float(item['unit_cost'])
                if qty <= 0:
                    errors.append(f'Row {idx + 1}: Quantity must be greater than 0.')
                if cost < 0:
                    errors.append(f'Row {idx + 1}: Unit cost cannot be negative.')
                parsed_items.append({'product_id': pid, 'quantity': qty, 'unit_cost': cost})
            except (ValueError, TypeError):
                errors.append(f'Row {idx + 1}: Invalid quantity or unit cost.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('purchases/form.html',
                                   suppliers=suppliers, products=products,
                                   form_data=request.form)

        purchase = Purchase(
            supplier_id=int(supplier_id) if supplier_id else None,
            reference_number=reference_number,
            notes=notes,
            status='pending',
            created_by=flask_session.get('user_id'),
        )
        db.session.add(purchase)
        db.session.flush()

        for item in parsed_items:
            pi = PurchaseItem(
                purchase_id=purchase.id,
                product_id=item['product_id'],
                quantity_ordered=item['quantity'],
                quantity_received=0,
                unit_cost=item['unit_cost'],
            )
            db.session.add(pi)

        db.session.commit()
        flash('Purchase order created successfully.', 'success')
        return redirect(url_for('purchases.detail', id=purchase.id))

    return render_template('purchases/form.html',
                           suppliers=suppliers, products=products, form_data={})


@purchases_bp.route('/<int:id>')
@login_required
def detail(id):
    purchase = Purchase.query.get_or_404(id)
    return render_template('purchases/detail.html', purchase=purchase)


@purchases_bp.route('/<int:id>/receive', methods=['POST'])
@login_required
def receive(id):
    purchase = Purchase.query.get_or_404(id)

    if purchase.status == 'received':
        flash('This purchase has already been received.', 'warning')
        return redirect(url_for('purchases.detail', id=id))

    try:
        for item in purchase.items:
            product = Product.query.get(item.product_id)
            if not product:
                raise ValueError(f'Product ID {item.product_id} not found.')

            item.quantity_received = item.quantity_ordered
            product.quantity_in_stock += item.quantity_received

            movement = StockMovement(
                product_id=product.id,
                movement_type='PURCHASE_IN',
                quantity=item.quantity_received,
                reference=f'PO-{purchase.id}',
                note=f'Purchase received. Ref: {purchase.reference_number or "N/A"}',
                user_id=flask_session.get('user_id'),
            )
            db.session.add(movement)

        purchase.status = 'received'
        purchase.received_date = datetime.utcnow()
        db.session.commit()
        flash('Purchase marked as received. Stock updated.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error receiving purchase: {str(e)}', 'danger')

    return redirect(url_for('purchases.detail', id=id))


@purchases_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    purchase = Purchase.query.get_or_404(id)
    if purchase.status == 'received':
        flash('Cannot delete a received purchase order.', 'danger')
        return redirect(url_for('purchases.index'))

    db.session.delete(purchase)
    db.session.commit()
    flash('Purchase order deleted.', 'success')
    return redirect(url_for('purchases.index'))
