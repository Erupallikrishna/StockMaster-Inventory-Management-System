from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.extensions import db
from app.models import Supplier, Purchase
from app import login_required

suppliers_bp = Blueprint('suppliers', __name__, url_prefix='/suppliers')


@suppliers_bp.route('/')
@login_required
def index():
    suppliers = Supplier.query.order_by(Supplier.name).all()
    return render_template('suppliers/index.html', suppliers=suppliers)


@suppliers_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('Supplier name is required.', 'danger')
            return render_template('suppliers/form.html', supplier=None,
                                   form_data=request.form)

        supplier = Supplier(
            name=name,
            contact_person=request.form.get('contact_person', '').strip(),
            phone=request.form.get('phone', '').strip(),
            email=request.form.get('email', '').strip(),
            address=request.form.get('address', '').strip(),
        )
        db.session.add(supplier)
        db.session.commit()
        flash(f'Supplier "{name}" created successfully.', 'success')
        return redirect(url_for('suppliers.index'))

    return render_template('suppliers/form.html', supplier=None, form_data={})


@suppliers_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    supplier = Supplier.query.get_or_404(id)

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('Supplier name is required.', 'danger')
            return render_template('suppliers/form.html', supplier=supplier,
                                   form_data=request.form)

        supplier.name = name
        supplier.contact_person = request.form.get('contact_person', '').strip()
        supplier.phone = request.form.get('phone', '').strip()
        supplier.email = request.form.get('email', '').strip()
        supplier.address = request.form.get('address', '').strip()
        db.session.commit()
        flash(f'Supplier "{name}" updated successfully.', 'success')
        return redirect(url_for('suppliers.index'))

    return render_template('suppliers/form.html', supplier=supplier,
                           form_data={
                               'name': supplier.name,
                               'contact_person': supplier.contact_person,
                               'phone': supplier.phone,
                               'email': supplier.email,
                               'address': supplier.address,
                           })


@suppliers_bp.route('/<int:id>/view')
@login_required
def view(id):
    supplier = Supplier.query.get_or_404(id)
    purchases = Purchase.query.filter_by(supplier_id=id).order_by(
        Purchase.order_date.desc()).all()
    return render_template('suppliers/view.html', supplier=supplier, purchases=purchases)


@suppliers_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    supplier = Supplier.query.get_or_404(id)
    purchase_count = Purchase.query.filter_by(supplier_id=id).count()
    if purchase_count > 0:
        flash(f'Cannot delete — {purchase_count} purchase(s) reference this supplier.',
              'danger')
        return redirect(url_for('suppliers.index'))

    db.session.delete(supplier)
    db.session.commit()
    flash(f'Supplier "{supplier.name}" deleted.', 'success')
    return redirect(url_for('suppliers.index'))
