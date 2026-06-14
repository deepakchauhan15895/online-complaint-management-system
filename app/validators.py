"""Server-side validation helpers.

These mirror the client-side checks so validation cannot be bypassed.
"""
import re

EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$')
MOBILE_RE = re.compile(r'^[6-9]\d{9}$')  # Indian 10-digit mobile starting 6-9
# Password: >=8 chars, 1 upper, 1 lower, 1 digit, 1 special
PASSWORD_RE = re.compile(
    r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}$'
)


def validate_signup(form):
    """Return (cleaned_dict, errors_list). Trims whitespace on text fields."""
    errors = []
    full_name = (form.get('full_name') or '').strip()
    email = (form.get('email') or '').strip().lower()
    mobile = (form.get('mobile') or '').strip()
    password = form.get('password') or ''
    confirm = form.get('confirm_password') or ''

    if not full_name:
        errors.append('Full name is required.')
    elif len(full_name) < 3:
        errors.append('Full name must be at least 3 characters.')

    if not email:
        errors.append('Email is required.')
    elif not EMAIL_RE.match(email):
        errors.append('Please enter a valid email address.')

    if not mobile:
        errors.append('Mobile number is required.')
    elif not MOBILE_RE.match(mobile):
        errors.append('Enter a valid 10-digit mobile number.')

    if not password:
        errors.append('Password is required.')
    elif not PASSWORD_RE.match(password):
        errors.append('Password must be at least 8 characters and include an '
                      'uppercase letter, a lowercase letter, a number, and a special character.')

    if password != confirm:
        errors.append('Password and Confirm Password do not match.')

    cleaned = {'full_name': full_name, 'email': email,
               'mobile': mobile, 'password': password}
    return cleaned, errors


def validate_password_strength(password):
    return bool(PASSWORD_RE.match(password or ''))


def validate_complaint(form):
    errors = []
    title = (form.get('title') or '').strip()
    category = (form.get('category') or '').strip()
    description = (form.get('description') or '').strip()
    priority = (form.get('priority') or '').strip()

    if not title:
        errors.append('Complaint title is required.')
    elif len(title) < 5:
        errors.append('Title must be at least 5 characters.')

    if not category:
        errors.append('Please select a category.')

    if not description:
        errors.append('Description is required.')
    elif len(description) < 10:
        errors.append('Description must be at least 10 characters.')

    if priority not in ('Low', 'Medium', 'High'):
        errors.append('Please select a valid priority.')

    cleaned = {'title': title, 'category': category,
               'description': description, 'priority': priority}
    return cleaned, errors
