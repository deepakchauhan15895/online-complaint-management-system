"""SQLAlchemy models for the Online Complaint Management System.

Tables: roles, users, complaints, complaint_comments,
complaint_attachments, complaint_assignments, audit_logs.
"""
from datetime import datetime
from flask_login import UserMixin
from .extensions import db, bcrypt


class Role(db.Model):
    __tablename__ = 'roles'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True, nullable=False)  # admin / user
    description = db.Column(db.String(120))

    users = db.relationship('User', backref='role', lazy=True)


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    mobile = db.Column(db.String(15), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    reset_token = db.Column(db.String(100), nullable=True)
    reset_token_expiry = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    complaints = db.relationship('Complaint', backref='owner', lazy=True,
                                 foreign_keys='Complaint.user_id',
                                 cascade='all, delete-orphan')
    comments = db.relationship('ComplaintComment', backref='author', lazy=True,
                               cascade='all, delete-orphan')

    # ── Password helpers (bcrypt) ──
    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role and self.role.name == 'admin'


class Complaint(db.Model):
    __tablename__ = 'complaints'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(60), nullable=False)
    description = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(10), nullable=False, default='Low')  # Low/Medium/High
    status = db.Column(db.String(20), nullable=False, default='Open')
    # Open / In Progress / Resolved / Closed / Rejected
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    comments = db.relationship('ComplaintComment', backref='complaint', lazy=True,
                               cascade='all, delete-orphan')
    attachments = db.relationship('ComplaintAttachment', backref='complaint', lazy=True,
                                  cascade='all, delete-orphan')
    assignment = db.relationship('ComplaintAssignment', backref='complaint', uselist=False,
                                 cascade='all, delete-orphan')

    @property
    def user_seq(self):
        """Per-user sequence number: this user's 1st, 2nd, 3rd... complaint.

        Counts how many complaints this user created at or before this one,
        so each user sees their own complaints numbered from 1 regardless of
        the global database id.
        """
        return (Complaint.query
                .filter(Complaint.user_id == self.user_id,
                        Complaint.id <= self.id)
                .count())


class ComplaintComment(db.Model):
    __tablename__ = 'complaint_comments'
    id = db.Column(db.Integer, primary_key=True)
    complaint_id = db.Column(db.Integer, db.ForeignKey('complaints.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_admin_remark = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ComplaintAttachment(db.Model):
    __tablename__ = 'complaint_attachments'
    id = db.Column(db.Integer, primary_key=True)
    complaint_id = db.Column(db.Integer, db.ForeignKey('complaints.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)       # stored (secure) name
    original_name = db.Column(db.String(255), nullable=False)  # user's original name
    mime_type = db.Column(db.String(100))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)


class ComplaintAssignment(db.Model):
    __tablename__ = 'complaint_assignments'
    id = db.Column(db.Integer, primary_key=True)
    complaint_id = db.Column(db.Integer, db.ForeignKey('complaints.id'), nullable=False)
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    assigned_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow)

    assignee = db.relationship('User', foreign_keys=[assigned_to])


class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    action = db.Column(db.String(120), nullable=False)
    detail = db.Column(db.Text)
    ip_address = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', foreign_keys=[user_id])
