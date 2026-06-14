"""Utility helpers: secure file uploads, audit logging, email, RBAC decorator."""
import os
import uuid
from functools import wraps
from flask import current_app, request, abort, flash, redirect, url_for
from flask_login import current_user
from werkzeug.utils import secure_filename
from .extensions import db
from .models import AuditLog

# python-magic is optional; fall back to extension check if unavailable
try:
    import magic  # type: ignore
    _HAS_MAGIC = True
except Exception:
    _HAS_MAGIC = False


def allowed_file(filename):
    return ('.' in filename and
            filename.rsplit('.', 1)[1].lower()
            in current_app.config['ALLOWED_EXTENSIONS'])


def validate_and_save_file(file_storage):
    """Validate a Werkzeug FileStorage and save it securely.

    Returns (saved_name, original_name, mime_type) on success,
    or raises ValueError on validation failure.
    """
    if not file_storage or file_storage.filename == '':
        return None  # no file provided is allowed (attachment optional)

    original = file_storage.filename
    if not allowed_file(original):
        raise ValueError('Invalid file type. Only PDF, JPG, JPEG, PNG are allowed.')

    # Read content to check size and MIME, then reset pointer
    file_storage.stream.seek(0, os.SEEK_END)
    size = file_storage.stream.tell()
    file_storage.stream.seek(0)
    if size > current_app.config['MAX_CONTENT_LENGTH']:
        raise ValueError('File too large. Maximum allowed size is 5 MB.')

    # MIME validation
    head = file_storage.stream.read(2048)
    file_storage.stream.seek(0)
    if _HAS_MAGIC:
        mime = magic.from_buffer(head, mime=True)
    else:
        # fallback mapping by extension
        ext = original.rsplit('.', 1)[1].lower()
        mime = {'pdf': 'application/pdf', 'jpg': 'image/jpeg',
                'jpeg': 'image/jpeg', 'png': 'image/png'}.get(ext, '')
    if mime not in current_app.config['ALLOWED_MIME_TYPES']:
        raise ValueError('File content does not match an allowed type.')

    # Secure unique filename
    safe = secure_filename(original)
    unique = f"{uuid.uuid4().hex}_{safe}"
    folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(folder, exist_ok=True)
    file_storage.save(os.path.join(folder, unique))
    return unique, original, mime


def write_audit(action, detail='', user_id=None):
    """Record an audit log entry."""
    try:
        uid = user_id if user_id is not None else (
            current_user.id if current_user.is_authenticated else None)
        log = AuditLog(
            user_id=uid,
            action=action,
            detail=detail,
            ip_address=request.remote_addr if request else None,
        )
        db.session.add(log)
        db.session.commit()
    except Exception:
        db.session.rollback()


def admin_required(f):
    """Decorator: allow only admin users."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        if not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return wrapper


def send_email(to_email, subject, body, html=None):
    """Send an email if SMTP is configured; otherwise log to console.

    To enable real emails, set these environment variables (or .env):
      MAIL_USERNAME = your Gmail address
      MAIL_PASSWORD = a Gmail "App Password" (not your normal password)
    See DEPLOYMENT_GUIDE.md for step-by-step Gmail setup.
    """
    if not current_app.config.get('MAIL_ENABLED'):
        print(f"\n[EMAIL → {to_email}]\nSubject: {subject}\n{body}\n")
        return True
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = current_app.config['MAIL_USERNAME']
    msg['To'] = to_email
    msg.attach(MIMEText(body, 'plain'))
    if html:
        msg.attach(MIMEText(html, 'html'))
    try:
        with smtplib.SMTP(current_app.config['MAIL_SERVER'],
                          current_app.config['MAIL_PORT'], timeout=15) as s:
            s.starttls()
            s.login(current_app.config['MAIL_USERNAME'],
                    current_app.config['MAIL_PASSWORD'])
            s.send_message(msg)
        return True
    except Exception as e:
        print(f"[email error] {e}")
        return False
