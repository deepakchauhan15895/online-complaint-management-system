"""Test suite for the Online Complaint Management System.

Run with:  pytest tests/
(Requires a test database; set DATABASE_URL accordingly.)
"""
import pytest
from app import create_app
from app.extensions import db
from app.models import Role, User, Complaint


@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email, password):
    client.get('/logout')
    return client.post('/login', data={'email': email, 'password': password},
                       follow_redirects=True)


# ── Authentication tests ──
def test_admin_login(client):
    r = login(client, 'admin@cms.com', 'Admin@123')
    assert b'Dashboard' in r.data


def test_wrong_password_rejected(client):
    r = login(client, 'admin@cms.com', 'wrongpass')
    assert b'Invalid email or password' in r.data


# ── Validation tests ──
def test_weak_password_rejected(client):
    r = client.post('/signup', data={
        'full_name': 'Test User', 'email': 'weak@test.com',
        'mobile': '9876543210', 'password': 'weak', 'confirm_password': 'weak'
    }, follow_redirects=True)
    assert b'Password must be at least 8' in r.data


def test_invalid_mobile_rejected(client):
    r = client.post('/signup', data={
        'full_name': 'Test User', 'email': 'mob@test.com',
        'mobile': '123', 'password': 'Strong@123', 'confirm_password': 'Strong@123'
    }, follow_redirects=True)
    assert b'valid 10-digit mobile' in r.data


# ── Authorization tests ──
def test_user_cannot_access_admin(client):
    login(client, 'deepak@cms.com', 'User@123')
    r = client.get('/admin/complaints')
    assert r.status_code == 403


def test_admin_can_access_admin(client):
    login(client, 'admin@cms.com', 'Admin@123')
    r = client.get('/admin/complaints')
    assert r.status_code == 200


# ── API tests ──
def test_api_login(client):
    r = client.post('/api/auth/login',
                    json={'email': 'admin@cms.com', 'password': 'Admin@123'})
    assert r.get_json()['success'] is True


def test_api_requires_auth(client):
    client.get('/logout')
    r = client.get('/api/complaints')
    assert r.status_code in (401, 302)


# ── Edge cases ──
def test_missing_complaint_404(client):
    login(client, 'admin@cms.com', 'Admin@123')
    r = client.get('/complaints/99999')
    assert r.status_code == 404
