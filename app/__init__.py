"""Application factory for the Online Complaint Management System."""
from flask import Flask, render_template, request, jsonify
from .config import get_config
from .extensions import db, login_manager, csrf, bcrypt, limiter


def create_app(config_object=None):
    app = Flask(__name__)
    app.config.from_object(config_object or get_config())

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    bcrypt.init_app(app)
    limiter.init_app(app)

    # User loader
    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Register blueprints
    from .auth import auth_bp
    from .main import main_bp
    from .admin import admin_bp
    from .api import api_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # ── Security headers ──
    @app.after_request
    def set_security_headers(resp):
        resp.headers['X-Content-Type-Options'] = 'nosniff'
        resp.headers['X-Frame-Options'] = 'SAMEORIGIN'
        resp.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        resp.headers['X-XSS-Protection'] = '1; mode=block'
        return resp

    # ── Error handlers ──
    def wants_json():
        return request.path.startswith('/api/')

    @app.errorhandler(400)
    def bad_request(e):
        if wants_json():
            return jsonify({'success': False, 'message': 'Bad request'}), 400
        return render_template('errors/error.html', code=400,
                               message='Bad Request'), 400

    @app.errorhandler(403)
    def forbidden(e):
        if wants_json():
            return jsonify({'success': False, 'message': 'Forbidden'}), 403
        return render_template('errors/error.html', code=403,
                               message='You are not authorized to access this page.'), 403

    @app.errorhandler(404)
    def not_found(e):
        if wants_json():
            return jsonify({'success': False, 'message': 'Not found'}), 404
        return render_template('errors/error.html', code=404,
                               message='Page not found.'), 404

    @app.errorhandler(413)
    def too_large(e):
        if wants_json():
            return jsonify({'success': False, 'message': 'File too large (max 5 MB)'}), 413
        return render_template('errors/error.html', code=413,
                               message='File too large. Maximum size is 5 MB.'), 413

    @app.errorhandler(429)
    def rate_limited(e):
        if wants_json():
            return jsonify({'success': False, 'message': 'Too many requests'}), 429
        return render_template('errors/error.html', code=429,
                               message='Too many attempts. Please try again later.'), 429

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()
        if wants_json():
            return jsonify({'success': False, 'message': 'Server error'}), 500
        return render_template('errors/error.html', code=500,
                               message='An internal error occurred.'), 500

    # Inject current year etc. into templates
    @app.context_processor
    def inject_globals():
        from datetime import datetime
        return {'current_year': datetime.now().year}

    return app
