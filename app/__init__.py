import os
import functools
from flask import Flask, session, redirect, url_for, flash
from config import Config
from app.extensions import db


def login_required(f):
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


def create_app(config_class=Config):
    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    app.config.from_object(config_class)

    # Ensure instance folder exists
    os.makedirs(os.path.join(app.root_path, '..', 'instance'), exist_ok=True)

    # Initialize extensions
    db.init_app(app)

    # Register blueprints
    from app.auth.routes import auth_bp
    from app.dashboard.routes import dashboard_bp
    from app.categories.routes import categories_bp
    from app.suppliers.routes import suppliers_bp
    from app.products.routes import products_bp
    from app.purchases.routes import purchases_bp
    from app.sales.routes import sales_bp
    from app.inventory.routes import inventory_bp
    from app.reports.routes import reports_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(suppliers_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(purchases_bp)
    app.register_blueprint(sales_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(reports_bp)

    # Create tables and seed admin
    with app.app_context():
        db.create_all()
        _seed_admin()

    # Favicon — return empty 204 to silence browser requests
    @app.route('/favicon.ico')
    def favicon():
        from flask import Response
        return Response(status=204)

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        from flask import render_template
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        from flask import render_template
        return render_template('errors/500.html'), 500

    return app


def _seed_admin():
    from app.models import User
    from werkzeug.security import generate_password_hash
    if not User.query.first():
        admin = User(
            username='admin',
            password_hash=generate_password_hash('admin123')
        )
        db.session.add(admin)
        db.session.commit()
        print("=" * 50)
        print("  Default admin created: admin / admin123")
        print("  CHANGE THIS PASSWORD after first login!")
        print("=" * 50)
