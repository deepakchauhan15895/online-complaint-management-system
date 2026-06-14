"""REST API blueprint (JSON).

Endpoints for authentication, user management, complaint management,
and dashboard statistics. CSRF is exempted for the API; protect with
login session (same-origin) — for cross-origin use, add token auth.
"""
from flask import Blueprint, jsonify, request
from flask_login import login_user, logout_user, login_required, current_user
from .extensions import db, csrf
from .models import User, Role, Complaint
from .validators import validate_signup, validate_complaint
from .utils import admin_required, write_audit

api_bp = Blueprint('api', __name__, url_prefix='/api')

STATUSES = ['Open', 'In Progress', 'Resolved', 'Closed', 'Rejected']


def complaint_to_dict(c):
    return {
        'id': c.id, 'title': c.title, 'category': c.category,
        'description': c.description, 'priority': c.priority,
        'status': c.status, 'created_at': c.created_at.isoformat(),
        'owner': c.owner.full_name,
    }


# ── Auth API ──
@api_bp.route('/auth/signup', methods=['POST'])
def api_signup():
    data = request.get_json(silent=True) or {}
    cleaned, errors = validate_signup(data)
    if not errors and User.query.filter_by(email=cleaned['email']).first():
        errors.append('Email already exists.')
    if errors:
        return jsonify({'success': False, 'errors': errors}), 400
    role = Role.query.filter_by(name='user').first()
    u = User(full_name=cleaned['full_name'], email=cleaned['email'],
             mobile=cleaned['mobile'], role_id=role.id, is_active=True)
    u.set_password(cleaned['password'])
    db.session.add(u)
    db.session.commit()
    return jsonify({'success': True, 'message': 'User created', 'user_id': u.id}), 201


@api_bp.route('/auth/login', methods=['POST'])
def api_login():
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip().lower()
    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(data.get('password') or ''):
        return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
    if not user.is_active:
        return jsonify({'success': False, 'message': 'Account deactivated'}), 403
    login_user(user)
    return jsonify({'success': True, 'user': {'id': user.id, 'name': user.full_name,
                                              'role': user.role.name}})


@api_bp.route('/auth/logout', methods=['POST'])
@login_required
def api_logout():
    logout_user()
    return jsonify({'success': True})


# ── Complaints API ──
@api_bp.route('/complaints', methods=['GET'])
@login_required
def api_list_complaints():
    if current_user.is_admin:
        items = Complaint.query.order_by(Complaint.created_at.desc()).all()
    else:
        items = Complaint.query.filter_by(user_id=current_user.id)\
            .order_by(Complaint.created_at.desc()).all()
    return jsonify({'success': True, 'count': len(items),
                    'complaints': [complaint_to_dict(c) for c in items]})


@api_bp.route('/complaints/<int:cid>', methods=['GET'])
@login_required
def api_get_complaint(cid):
    c = db.session.get(Complaint, cid)
    if not c:
        return jsonify({'success': False, 'message': 'Not found'}), 404
    if c.user_id != current_user.id and not current_user.is_admin:
        return jsonify({'success': False, 'message': 'Forbidden'}), 403
    return jsonify({'success': True, 'complaint': complaint_to_dict(c)})


@api_bp.route('/complaints', methods=['POST'])
@login_required
def api_create_complaint():
    data = request.get_json(silent=True) or {}
    cleaned, errors = validate_complaint(data)
    if errors:
        return jsonify({'success': False, 'errors': errors}), 400
    c = Complaint(title=cleaned['title'], category=cleaned['category'],
                  description=cleaned['description'], priority=cleaned['priority'],
                  status='Open', user_id=current_user.id)
    db.session.add(c)
    db.session.commit()
    return jsonify({'success': True, 'complaint': complaint_to_dict(c)}), 201


@api_bp.route('/complaints/<int:cid>/status', methods=['PATCH'])
@login_required
@admin_required
def api_update_status(cid):
    c = db.session.get(Complaint, cid)
    if not c:
        return jsonify({'success': False, 'message': 'Not found'}), 404
    data = request.get_json(silent=True) or {}
    status = data.get('status')
    if status not in STATUSES:
        return jsonify({'success': False, 'message': 'Invalid status'}), 400
    c.status = status
    db.session.commit()
    return jsonify({'success': True, 'complaint': complaint_to_dict(c)})


# ── Users API (admin) ──
@api_bp.route('/users', methods=['GET'])
@login_required
@admin_required
def api_list_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({'success': True, 'count': len(users), 'users': [
        {'id': u.id, 'name': u.full_name, 'email': u.email,
         'role': u.role.name, 'active': u.is_active} for u in users]})


# ── Dashboard stats API ──
@api_bp.route('/dashboard/stats', methods=['GET'])
@login_required
def api_dashboard_stats():
    if current_user.is_admin:
        base = Complaint.query
        stats = {s: base.filter_by(status=s).count() for s in STATUSES}
        stats['total'] = base.count()
        stats['users'] = User.query.count()
    else:
        base = Complaint.query.filter_by(user_id=current_user.id)
        stats = {s: base.filter_by(status=s).count() for s in STATUSES}
        stats['total'] = base.count()
    return jsonify({'success': True, 'stats': stats})


# API uses JSON, so exempt from CSRF (session login still required).
csrf.exempt(api_bp)
