"""Authentication blueprint: signup, login, logout, forgot/reset/change password."""
import secrets
from datetime import datetime, timedelta
from flask import (Blueprint, render_template, request, redirect, url_for,
                   flash, session, current_app)
from flask_login import login_user, logout_user, login_required, current_user
from .extensions import db, limiter
from .models import User, Role
from .validators import validate_signup, validate_password_strength
from .utils import write_audit, send_email

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    if request.method == 'POST':
        cleaned, errors = validate_signup(request.form)

        # Email uniqueness
        if not errors and User.query.filter_by(email=cleaned['email']).first():
            errors.append('An account with this email already exists.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('signup.html', form=request.form)

        user_role = Role.query.filter_by(name='user').first()
        user = User(
            full_name=cleaned['full_name'],
            email=cleaned['email'],
            mobile=cleaned['mobile'],
            role_id=user_role.id,
            is_active=True,
        )
        user.set_password(cleaned['password'])
        db.session.add(user)
        db.session.commit()
        write_audit('signup', f'New user registered: {user.email}', user_id=user.id)

        # Send welcome email (includes login credentials as requested)
        emailed = send_email(
            user.email,
            'Welcome to ComplaintHub \u2014 Your Account Details',
            f"Hi {user.full_name},\n\nYour ComplaintHub account has been created "
            f"successfully.\n\nLogin email: {user.email}\nPassword: {cleaned['password']}\n\n"
            f"For your security, please keep this email private and consider changing "
            f"your password after your first login.\n\nRegards,\nComplaintHub Team",
            html=f"<p>Hi <b>{user.full_name}</b>,</p><p>Your ComplaintHub account has "
                 f"been created successfully.</p>"
                 f"<table style='border-collapse:collapse'>"
                 f"<tr><td style='padding:4px 12px;color:#555'>Login email</td>"
                 f"<td style='padding:4px 12px'><b>{user.email}</b></td></tr>"
                 f"<tr><td style='padding:4px 12px;color:#555'>Password</td>"
                 f"<td style='padding:4px 12px'><b>{cleaned['password']}</b></td></tr></table>"
                 f"<p style='color:#b45309'>For your security, please keep this email private "
                 f"and consider changing your password after your first login.</p>"
                 f"<p>Regards,<br>ComplaintHub Team</p>")

        if current_app.config.get('MAIL_ENABLED') and emailed:
            flash(f'Account created successfully! Your login details (including your '
                  f'password) have been sent to {user.email}. Please check your inbox '
                  f'and spam folder.', 'success')
        else:
            flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('signup.html', form={})


@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit('10 per minute', methods=['POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    if request.method == 'POST':
        email = (request.form.get('email') or '').strip().lower()
        password = request.form.get('password') or ''
        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            write_audit('login_failed', f'Failed login for: {email}',
                        user_id=user.id if user else None)
            flash('Invalid email or password.', 'danger')
            return render_template('login.html')

        if not user.is_active:
            flash('Your account has been deactivated. Contact the administrator.', 'warning')
            return render_template('login.html')

        login_user(user)
        session.permanent = True
        write_audit('login', f'User logged in: {user.email}', user_id=user.id)
        flash(f'Welcome back, {user.full_name.split()[0]}!', 'success')
        next_page = request.args.get('next')
        return redirect(next_page or url_for('main.dashboard'))

    return render_template('login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    write_audit('logout', f'User logged out: {current_user.email}')
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = (request.form.get('email') or '').strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            token = secrets.token_urlsafe(32)
            user.reset_token = token
            user.reset_token_expiry = datetime.utcnow() + timedelta(hours=1)
            db.session.commit()
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            write_audit('forgot_password', f'Reset requested for: {email}', user_id=user.id)

            # Try to email the link
            emailed = send_email(
                user.email, 'Password Reset Request \u2014 ComplaintHub',
                f"Hi {user.full_name},\n\nWe received a request to reset your password.\n\n"
                f"Click the link below to set a new password (valid for 1 hour):\n{reset_url}\n\n"
                f"If you did not request this, you can ignore this email.\n\nRegards,\nComplaintHub Team",
                html=f"<p>Hi <b>{user.full_name}</b>,</p><p>We received a request to reset your "
                     f"password.</p><p><a href='{reset_url}' style='background:#4f46e5;color:#fff;"
                     f"padding:10px 18px;border-radius:8px;text-decoration:none'>Reset Password</a></p>"
                     f"<p>Or copy this link (valid 1 hour):<br>{reset_url}</p>"
                     f"<p>If you did not request this, you can ignore this email.</p>")

            # If email isn't configured, show the link on-screen so reset still works
            if not current_app.config.get('MAIL_ENABLED'):
                flash('Email is not configured on this server, so here is your reset link '
                      '(valid 1 hour):', 'info')
                return render_template('forgot_password.html', reset_link=reset_url)

            # Email is configured: tell the user clearly whether it went out
            if emailed:
                flash(f'A password reset link has been sent to {user.email}. '
                      f'Please check your inbox (and spam folder).', 'success')
            else:
                flash('We could not send the reset email right now. Please try again '
                      'in a moment.', 'warning')
            return redirect(url_for('auth.login'))

        flash('If an account exists for that email, a reset link has been sent.', 'info')
        return redirect(url_for('auth.login'))
    return render_template('forgot_password.html')


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    user = User.query.filter_by(reset_token=token).first()
    if not user or not user.reset_token_expiry or user.reset_token_expiry < datetime.utcnow():
        flash('This reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.forgot_password'))

    # Safety: if someone is logged in, log them out so the reset can't be
    # confused with the currently logged-in account.
    if current_user.is_authenticated:
        logout_user()

    if request.method == 'POST':
        password = request.form.get('password') or ''
        confirm = request.form.get('confirm_password') or ''
        if not validate_password_strength(password):
            flash('Password must be at least 8 characters with uppercase, lowercase, '
                  'number, and special character.', 'danger')
            return render_template('reset_password.html', token=token, account_email=user.email)
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('reset_password.html', token=token, account_email=user.email)
        user.set_password(password)
        user.reset_token = None
        user.reset_token_expiry = None
        db.session.commit()
        write_audit('reset_password', f'Password reset for: {user.email}', user_id=user.id)
        emailed = send_email(
            user.email, 'Your password was reset \u2014 ComplaintHub',
            f"Hi {user.full_name},\n\nYour ComplaintHub password was just reset "
            f"successfully.\n\nLogin email: {user.email}\nNew password: {password}\n\n"
            f"If this wasn't you, please contact the administrator immediately.\n\n"
            f"Regards,\nComplaintHub Team",
            html=f"<p>Hi <b>{user.full_name}</b>,</p><p>Your ComplaintHub password was "
                 f"just <b>reset successfully</b>.</p>"
                 f"<table style='border-collapse:collapse'>"
                 f"<tr><td style='padding:4px 12px;color:#555'>Login email</td>"
                 f"<td style='padding:4px 12px'><b>{user.email}</b></td></tr>"
                 f"<tr><td style='padding:4px 12px;color:#555'>New password</td>"
                 f"<td style='padding:4px 12px'><b>{password}</b></td></tr></table>"
                 f"<p style='color:#b45309'>If this wasn't you, please contact the "
                 f"administrator immediately.</p><p>Regards,<br>ComplaintHub Team</p>")
        if current_app.config.get('MAIL_ENABLED') and emailed:
            flash(f'Your password has been reset. A confirmation has been sent to '
                  f'{user.email}. Please log in.', 'success')
        else:
            flash('Your password has been reset. Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('reset_password.html', token=token, account_email=user.email)


@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        # Re-fetch the logged-in user directly from the DB by their own id.
        # This guarantees we update THIS user's record and never another account.
        user = db.session.get(User, current_user.id)
        old = request.form.get('old_password') or ''
        new = request.form.get('new_password') or ''
        confirm = request.form.get('confirm_password') or ''
        if not user.check_password(old):
            flash('Current password is incorrect.', 'danger')
        elif not validate_password_strength(new):
            flash('New password must be at least 8 characters with uppercase, lowercase, '
                  'number, and special character.', 'danger')
        elif new != confirm:
            flash('New passwords do not match.', 'danger')
        else:
            user.set_password(new)
            db.session.commit()
            write_audit('change_password', f'Password changed: {user.email}', user_id=user.id)
            emailed = send_email(
                user.email, 'Your password was changed \u2014 ComplaintHub',
                f"Hi {user.full_name},\n\nYour ComplaintHub password was just "
                f"changed successfully.\n\nLogin email: {user.email}\nNew password: {new}\n\n"
                f"If this wasn't you, please contact the administrator immediately.\n\n"
                f"Regards,\nComplaintHub Team",
                html=f"<p>Hi <b>{user.full_name}</b>,</p><p>Your ComplaintHub password "
                     f"was just <b>changed successfully</b>.</p>"
                     f"<table style='border-collapse:collapse'>"
                     f"<tr><td style='padding:4px 12px;color:#555'>Login email</td>"
                     f"<td style='padding:4px 12px'><b>{user.email}</b></td></tr>"
                     f"<tr><td style='padding:4px 12px;color:#555'>New password</td>"
                     f"<td style='padding:4px 12px'><b>{new}</b></td></tr></table>"
                     f"<p style='color:#b45309'>If this wasn't you, please contact the "
                     f"administrator immediately.</p><p>Regards,<br>ComplaintHub Team</p>")
            if current_app.config.get('MAIL_ENABLED') and emailed:
                flash(f'Password changed successfully. A confirmation has been sent to '
                      f'{user.email}.', 'success')
            else:
                flash('Password changed successfully.', 'success')
            return redirect(url_for('main.profile'))
    return render_template('change_password.html')
