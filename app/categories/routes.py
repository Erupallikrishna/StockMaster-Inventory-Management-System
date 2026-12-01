from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.extensions import db
from app.models import Category, Product
from app import login_required

categories_bp = Blueprint('categories', __name__, url_prefix='/categories')


@categories_bp.route('/')
@login_required
def index():
    categories = Category.query.order_by(Category.name).all()
    return render_template('categories/index.html', categories=categories)


@categories_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()

        if not name:
            flash('Category name is required.', 'danger')
            return render_template('categories/form.html', category=None,
                                   form_data=request.form)

        existing = Category.query.filter(
            db.func.lower(Category.name) == db.func.lower(name)
        ).first()
        if existing:
            flash(f'A category named "{name}" already exists.', 'danger')
            return render_template('categories/form.html', category=None,
                                   form_data=request.form)

        category = Category(name=name, description=description)
        db.session.add(category)
        db.session.commit()
        flash(f'Category "{name}" created successfully.', 'success')
        return redirect(url_for('categories.index'))

    return render_template('categories/form.html', category=None, form_data={})


@categories_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    category = Category.query.get_or_404(id)

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()

        if not name:
            flash('Category name is required.', 'danger')
            return render_template('categories/form.html', category=category,
                                   form_data=request.form)

        existing = Category.query.filter(
            db.func.lower(Category.name) == db.func.lower(name),
            Category.id != id
        ).first()
        if existing:
            flash(f'A category named "{name}" already exists.', 'danger')
            return render_template('categories/form.html', category=category,
                                   form_data=request.form)

        category.name = name
        category.description = description
        db.session.commit()
        flash(f'Category "{name}" updated successfully.', 'success')
        return redirect(url_for('categories.index'))

    return render_template('categories/form.html', category=category,
                           form_data={'name': category.name,
                                      'description': category.description})


@categories_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    category = Category.query.get_or_404(id)
    product_count = Product.query.filter_by(category_id=id).count()
    if product_count > 0:
        flash(f'Cannot delete — {product_count} product(s) are assigned to this category.',
              'danger')
        return redirect(url_for('categories.index'))

    db.session.delete(category)
    db.session.commit()
    flash(f'Category "{category.name}" deleted.', 'success')
    return redirect(url_for('categories.index'))
