"""
seed.py — Populates the database with realistic demo data.
Run once: python seed.py
"""
from app import create_app
from app.extensions import db
from app.models import (Category, Supplier, Product, Purchase, PurchaseItem,
                        Sale, SaleItem, StockMovement)
from datetime import datetime, timedelta
import random

app = create_app()


def seed():
    with app.app_context():
        # Clear existing data (keep users)
        StockMovement.query.delete()
        SaleItem.query.delete()
        Sale.query.delete()
        PurchaseItem.query.delete()
        Purchase.query.delete()
        Product.query.delete()
        Supplier.query.delete()
        Category.query.delete()
        db.session.commit()

        # Categories
        cats = [
            Category(name='Electronics', description='Electronic devices and accessories'),
            Category(name='Office Supplies', description='Stationery and office items'),
            Category(name='Furniture', description='Office and home furniture'),
            Category(name='Cleaning Supplies', description='Cleaning and hygiene products'),
        ]
        db.session.add_all(cats)
        db.session.commit()

        # Suppliers
        sups = [
            Supplier(name='TechWorld Ltd', contact_person='Alice Johnson',
                     phone='+1-555-0101', email='alice@techworld.com',
                     address='123 Tech Ave, San Francisco, CA'),
            Supplier(name='OfficeHub Inc', contact_person='Bob Smith',
                     phone='+1-555-0202', email='bob@officehub.com',
                     address='456 Office Park, New York, NY'),
            Supplier(name='FurnishPro', contact_person='Carol White',
                     phone='+1-555-0303', email='carol@furnishpro.com',
                     address='789 Furniture Blvd, Chicago, IL'),
        ]
        db.session.add_all(sups)
        db.session.commit()

        # Products
        products_data = [
            dict(name='Laptop Pro 15"', sku='LAP-001', category_id=cats[0].id,
                 supplier_id=sups[0].id, cost_price=750.00, selling_price=1099.00,
                 quantity_in_stock=25, reorder_level=5, unit='pcs'),
            dict(name='Wireless Mouse', sku='MOU-001', category_id=cats[0].id,
                 supplier_id=sups[0].id, cost_price=12.00, selling_price=29.99,
                 quantity_in_stock=80, reorder_level=20, unit='pcs'),
            dict(name='USB-C Hub', sku='USB-001', category_id=cats[0].id,
                 supplier_id=sups[0].id, cost_price=18.00, selling_price=49.99,
                 quantity_in_stock=4, reorder_level=10, unit='pcs'),
            dict(name='Ballpoint Pens (Box)', sku='PEN-001', category_id=cats[1].id,
                 supplier_id=sups[1].id, cost_price=3.50, selling_price=8.99,
                 quantity_in_stock=0, reorder_level=15, unit='box'),
            dict(name='A4 Paper Ream', sku='PAP-001', category_id=cats[1].id,
                 supplier_id=sups[1].id, cost_price=4.00, selling_price=9.99,
                 quantity_in_stock=120, reorder_level=30, unit='ream'),
            dict(name='Office Chair', sku='CHR-001', category_id=cats[2].id,
                 supplier_id=sups[2].id, cost_price=90.00, selling_price=199.00,
                 quantity_in_stock=12, reorder_level=3, unit='pcs'),
            dict(name='Standing Desk', sku='DSK-001', category_id=cats[2].id,
                 supplier_id=sups[2].id, cost_price=180.00, selling_price=349.00,
                 quantity_in_stock=3, reorder_level=3, unit='pcs'),
            dict(name='Floor Cleaner 5L', sku='CLN-001', category_id=cats[3].id,
                 supplier_id=sups[1].id, cost_price=5.00, selling_price=12.00,
                 quantity_in_stock=50, reorder_level=10, unit='bottle'),
        ]
        products = []
        for pd in products_data:
            p = Product(**pd)
            db.session.add(p)
            products.append(p)
        db.session.flush()

        # Initial stock movements
        for p in products:
            if p.quantity_in_stock > 0:
                db.session.add(StockMovement(
                    product_id=p.id, movement_type='INITIAL',
                    quantity=p.quantity_in_stock,
                    reference='SEED', note='Initial stock from seed data',
                ))
        db.session.commit()

        # Received purchase (30 days ago)
        po1 = Purchase(
            supplier_id=sups[0].id,
            reference_number='PO-2024-001',
            notes='Quarterly electronics restock',
            status='received',
            order_date=datetime.utcnow() - timedelta(days=30),
            received_date=datetime.utcnow() - timedelta(days=28),
        )
        db.session.add(po1)
        db.session.flush()
        db.session.add(PurchaseItem(purchase_id=po1.id, product_id=products[0].id,
                                    quantity_ordered=10, quantity_received=10, unit_cost=750.00))
        db.session.add(PurchaseItem(purchase_id=po1.id, product_id=products[1].id,
                                    quantity_ordered=30, quantity_received=30, unit_cost=12.00))

        # Pending purchase
        po2 = Purchase(
            supplier_id=sups[1].id,
            reference_number='PO-2024-002',
            notes='Office supplies replenishment',
            status='pending',
            order_date=datetime.utcnow() - timedelta(days=2),
        )
        db.session.add(po2)
        db.session.flush()
        db.session.add(PurchaseItem(purchase_id=po2.id, product_id=products[3].id,
                                    quantity_ordered=50, quantity_received=0, unit_cost=3.50))
        db.session.add(PurchaseItem(purchase_id=po2.id, product_id=products[4].id,
                                    quantity_ordered=100, quantity_received=0, unit_cost=4.00))

        db.session.commit()

        # Sales (last 7 days)
        from datetime import date
        from app.models import User
        admin = User.query.first()

        sales_data = [
            (6, [(products[0], 2, 1099.00), (products[1], 1, 29.99)]),
            (5, [(products[5], 1, 199.00)]),
            (4, [(products[1], 3, 29.99), (products[7], 2, 12.00)]),
            (3, [(products[4], 5, 9.99)]),
            (2, [(products[0], 1, 1099.00), (products[2], 2, 49.99)]),
            (1, [(products[6], 1, 349.00)]),
            (0, [(products[1], 2, 29.99), (products[4], 3, 9.99)]),
        ]

        for days_ago, items in sales_data:
            today = date.today()
            sale_date = datetime.combine(today, datetime.min.time()) - timedelta(days=days_ago)
            # Reuse a simple prefix
            prefix = sale_date.strftime('INV-%Y%m%d')
            count = Sale.query.filter(Sale.invoice_number.like(f'{prefix}-%')).count()
            inv = f"{prefix}-{str(count + 1).zfill(4)}"

            # Check stock availability
            can_sell = True
            for prod, qty, _ in items:
                if prod.quantity_in_stock < qty:
                    can_sell = False
                    break

            if not can_sell:
                continue

            total = sum(qty * price for _, qty, price in items)
            sale = Sale(
                invoice_number=inv,
                user_id=admin.id if admin else None,
                total_amount=total,
                sale_date=sale_date,
            )
            db.session.add(sale)
            db.session.flush()

            for prod, qty, price in items:
                db.session.add(SaleItem(
                    sale_id=sale.id, product_id=prod.id,
                    quantity=qty, unit_price=price, subtotal=qty * price,
                ))
                prod.quantity_in_stock -= qty
                db.session.add(StockMovement(
                    product_id=prod.id, movement_type='SALE_OUT',
                    quantity=qty, reference=inv, note=f'Demo sale: {inv}',
                    user_id=admin.id if admin else None,
                ))

        db.session.commit()
        print("Seed data loaded successfully!")
        print(f"  Categories: {Category.query.count()}")
        print(f"  Suppliers:  {Supplier.query.count()}")
        print(f"  Products:   {Product.query.count()}")
        print(f"  Purchases:  {Purchase.query.count()}")
        print(f"  Sales:      {Sale.query.count()}")
        print(f"  Movements:  {StockMovement.query.count()}")


if __name__ == '__main__':
    seed()
