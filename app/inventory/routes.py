from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session as flask_session)
from app.extensions import db
from app.models import StockMovement, Product
from app import login_required
from datetime import datetime

inventory_bp = Blueprint('inventory', __name__, url_prefix='/inventory')

MOVEMENT_TYPES = ['ADJUSTMENT_IN', 'ADJUSTMENT_OUT', 'DAMAGED']
ALL_TYPES = ['PURCHASE_IN', 'SALE_OUT', 'ADJUSTMENT_IN', 'ADJUSTMENT_OUT', 'DAMAGED', 'INITIAL']


@inventory_bp.route('/')
@login_required
def index():
    product_id = request.args.get('product_id', '', type=str)
    movement_type = request.args.get('movement_type', '')
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')

    query = StockMovement.query.join(Product)

    if product_id and product_id.isdigit():
        query = query.filter(StockMovement.product_id == int(product_id))
    if movement_type and movement_type in ALL_TYPES:
        query = query.filter(StockMovement.movement_type == movement_type)
    if date_from:
        try:
            df = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(StockMovement.created_at >= df)
        except ValueError:
            pass
    if date_to:
        try:
            dt = datetime.strptime(date_to, '%Y-%m-%d')
            dt = dt.replace(hour=23, minute=59, second=59)
            query = query.filter(StockMovement.created_at <= dt)
        except ValueError:
            pass

    movements = query.order_by(StockMovement.created_at.desc()).all()
    products = Product.query.order_by(Product.name).all()

    return render_template('inventory/index.html',
                           movements=movements, products=products,
                           all_types=ALL_TYPES,
                           selected_product=product_id,
                           selected_type=movement_type,
                           date_from=date_from,
                           date_to=date_to)


@inventory_bp.route('/adjust', methods=['GET', 'POST'])
@login_required
def adjust():
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()

    if request.method == 'POST':
        product_id = request.form.get('product_id', '').strip()
        movement_type = request.form.get('movement_type', '').strip()
        note = request.form.get('note', '').strip()

        errors = []
        if not product_id or not product_id.isdigit():
            errors.append('Please select a product.')
        if movement_type not in MOVEMENT_TYPES:
            errors.append('Invalid adjustment type.')
        if not note:
            errors.append('A reason/note is required for stock adjustments.')

        try:
            quantity = int(request.form.get('quantity', 0))
            if quantity <= 0:
                errors.append('Quantity must be greater than 0.')
        except (ValueError, TypeError):
            errors.append('Invalid quantity.')
            quantity = 0

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('inventory/adjust.html', products=products,
                                   movement_types=MOVEMENT_TYPES, form_data=request.form)

        product = Product.query.get_or_404(int(product_id))

        if movement_type in ('ADJUSTMENT_OUT', 'DAMAGED'):
            if product.quantity_in_stock < quantity:
                flash(
                    f'Insufficient stock. Available: {product.quantity_in_stock} {product.unit}.',
                    'danger'
                )
                return render_template('inventory/adjust.html', products=products,
                                       movement_types=MOVEMENT_TYPES, form_data=request.form)
            product.quantity_in_stock -= quantity
        else:  # ADJUSTMENT_IN
            product.quantity_in_stock += quantity

        movement = StockMovement(
            product_id=product.id,
            movement_type=movement_type,
            quantity=quantity,
            reference='MANUAL',
            note=note,
            user_id=flask_session.get('user_id'),
        )
        db.session.add(movement)

        try:
            db.session.commit()
            flash(f'Stock adjustment recorded for "{product.name}".', 'success')
            return redirect(url_for('inventory.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error saving adjustment: {str(e)}', 'danger')

    return render_template('inventory/adjust.html', products=products,
                           movement_types=MOVEMENT_TYPES, form_data={})
