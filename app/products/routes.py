from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.extensions import db
from app.models import Product, Category, Supplier, SaleItem, StockMovement
from app import login_required

products_bp = Blueprint('products', __name__, url_prefix='/products')


@products_bp.route('/')
@login_required
def index():
    search = request.args.get('search', '').strip()
    category_id = request.args.get('category_id', '', type=str)
    status_filter = request.args.get('status', '')

    query = Product.query

    if search:
        query = query.filter(
            db.or_(
                Product.name.ilike(f'%{search}%'),
                Product.sku.ilike(f'%{search}%')
            )
        )
    if category_id and category_id.isdigit():
        query = query.filter_by(category_id=int(category_id))
    if status_filter == 'out_of_stock':
        query = query.filter(Product.quantity_in_stock == 0)
    elif status_filter == 'low_stock':
        query = query.filter(
            Product.quantity_in_stock > 0,
            Product.quantity_in_stock <= Product.reorder_level
        )
    elif status_filter == 'active':
        query = query.filter_by(is_active=True)
    elif status_filter == 'inactive':
        query = query.filter_by(is_active=False)

    products = query.order_by(Product.name).all()
    categories = Category.query.order_by(Category.name).all()
    return render_template('products/index.html', products=products, categories=categories,
                           search=search, category_id=category_id, status_filter=status_filter)


@products_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new():
    categories = Category.query.order_by(Category.name).all()
    suppliers = Supplier.query.order_by(Supplier.name).all()

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        sku = request.form.get('sku', '').strip()
        errors = []

        if not name:
            errors.append('Product name is required.')
        if not sku:
            errors.append('SKU is required.')
        if sku and Product.query.filter_by(sku=sku).first():
            errors.append(f'SKU "{sku}" already exists. SKUs must be unique.')

        try:
            cost_price = float(request.form.get('cost_price', 0))
            selling_price = float(request.form.get('selling_price', 0))
            quantity = int(request.form.get('quantity_in_stock', 0))
            reorder_level = int(request.form.get('reorder_level', 0))
            if cost_price < 0:
                errors.append('Cost price cannot be negative.')
            if selling_price < 0:
                errors.append('Selling price cannot be negative.')
            if quantity < 0:
                errors.append('Initial quantity cannot be negative.')
            if reorder_level < 0:
                errors.append('Reorder level cannot be negative.')
        except ValueError:
            errors.append('Invalid numeric values provided.')
            cost_price = selling_price = 0.0
            quantity = reorder_level = 0

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('products/form.html', product=None,
                                   categories=categories, suppliers=suppliers,
                                   form_data=request.form)

        category_id = request.form.get('category_id') or None
        supplier_id = request.form.get('supplier_id') or None
        unit = request.form.get('unit', 'pcs').strip()
        is_active = request.form.get('is_active') == 'on'

        product = Product(
            name=name,
            sku=sku,
            category_id=int(category_id) if category_id else None,
            supplier_id=int(supplier_id) if supplier_id else None,
            cost_price=cost_price,
            selling_price=selling_price,
            quantity_in_stock=quantity,
            reorder_level=reorder_level,
            unit=unit,
            is_active=is_active,
        )
        db.session.add(product)
        db.session.flush()  # get product.id before commit

        # Record initial stock movement if quantity > 0
        if quantity > 0:
            from flask import session as flask_session
            movement = StockMovement(
                product_id=product.id,
                movement_type='INITIAL',
                quantity=quantity,
                reference='Initial Stock',
                note='Initial stock on product creation',
                user_id=flask_session.get('user_id'),
            )
            db.session.add(movement)

        db.session.commit()
        flash(f'Product "{name}" created successfully.', 'success')
        return redirect(url_for('products.index'))

    return render_template('products/form.html', product=None,
                           categories=categories, suppliers=suppliers, form_data={})


@products_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    product = Product.query.get_or_404(id)
    categories = Category.query.order_by(Category.name).all()
    suppliers = Supplier.query.order_by(Supplier.name).all()

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        sku = request.form.get('sku', '').strip()
        errors = []

        if not name:
            errors.append('Product name is required.')
        if not sku:
            errors.append('SKU is required.')
        sku_conflict = Product.query.filter(
            Product.sku == sku, Product.id != id
        ).first()
        if sku_conflict:
            errors.append(f'SKU "{sku}" is already used by another product.')

        try:
            cost_price = float(request.form.get('cost_price', 0))
            selling_price = float(request.form.get('selling_price', 0))
            reorder_level = int(request.form.get('reorder_level', 0))
            if cost_price < 0:
                errors.append('Cost price cannot be negative.')
            if selling_price < 0:
                errors.append('Selling price cannot be negative.')
            if reorder_level < 0:
                errors.append('Reorder level cannot be negative.')
        except ValueError:
            errors.append('Invalid numeric values provided.')
            cost_price = selling_price = 0.0
            reorder_level = 0

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('products/form.html', product=product,
                                   categories=categories, suppliers=suppliers,
                                   form_data=request.form)

        category_id = request.form.get('category_id') or None
        supplier_id = request.form.get('supplier_id') or None

        product.name = name
        product.sku = sku
        product.category_id = int(category_id) if category_id else None
        product.supplier_id = int(supplier_id) if supplier_id else None
        product.cost_price = cost_price
        product.selling_price = selling_price
        product.reorder_level = reorder_level
        product.unit = request.form.get('unit', 'pcs').strip()
        product.is_active = request.form.get('is_active') == 'on'

        db.session.commit()
        flash(f'Product "{name}" updated successfully.', 'success')
        return redirect(url_for('products.index'))

    return render_template('products/form.html', product=product,
                           categories=categories, suppliers=suppliers,
                           form_data={
                               'name': product.name,
                               'sku': product.sku,
                               'category_id': product.category_id or '',
                               'supplier_id': product.supplier_id or '',
                               'cost_price': product.cost_price,
                               'selling_price': product.selling_price,
                               'reorder_level': product.reorder_level,
                               'unit': product.unit,
                               'is_active': product.is_active,
                           })


@products_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    product = Product.query.get_or_404(id)

    sale_count = SaleItem.query.filter_by(product_id=id).count()
    if sale_count > 0:
        flash(f'Cannot delete — "{product.name}" appears in {sale_count} sale(s).', 'danger')
        return redirect(url_for('products.index'))

    movement_count = StockMovement.query.filter_by(product_id=id).count()
    if movement_count > 0:
        flash(f'Cannot delete — "{product.name}" has stock movement history.', 'danger')
        return redirect(url_for('products.index'))

    db.session.delete(product)
    db.session.commit()
    flash(f'Product "{product.name}" deleted.', 'success')
    return redirect(url_for('products.index'))
