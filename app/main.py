"""Main blueprint: dashboard, complaint CRUD, comments, attachments, profile."""
import os
from flask import (Blueprint, render_template, request, redirect, url_for,
                   flash, send_from_directory, current_app, abort)
from flask_login import login_required, current_user
from .extensions import db
from .models import (Complaint, ComplaintComment, ComplaintAttachment,
                     ComplaintAssignment, User)
from .validators import validate_complaint
from .utils import validate_and_save_file, write_audit, send_email

main_bp = Blueprint('main', __name__)

CATEGORIES = ['Technical', 'Billing', 'Service', 'Product', 'Account', 'Other']
STATUSES = ['Open', 'In Progress', 'Resolved', 'Closed', 'Rejected']


@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))


@main_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_admin:
        stats = {
            'total': Complaint.query.count(),
            'open': Complaint.query.filter_by(status='Open').count(),
            'in_progress': Complaint.query.filter_by(status='In Progress').count(),
            'resolved': Complaint.query.filter_by(status='Resolved').count(),
            'closed': Complaint.query.filter_by(status='Closed').count(),
            'rejected': Complaint.query.filter_by(status='Rejected').count(),
            'users': User.query.count(),
        }
        recent = Complaint.query.order_by(Complaint.created_at.desc()).limit(8).all()
    else:
        q = Complaint.query.filter_by(user_id=current_user.id)
        stats = {
            'total': q.count(),
            'open': q.filter_by(status='Open').count(),
            'in_progress': q.filter_by(status='In Progress').count(),
            'resolved': q.filter_by(status='Resolved').count(),
            'closed': q.filter_by(status='Closed').count(),
            'rejected': q.filter_by(status='Rejected').count(),
        }
        recent = q.order_by(Complaint.created_at.desc()).limit(8).all()
    return render_template('dashboard.html', stats=stats, recent=recent, statuses=STATUSES)


@main_bp.route('/complaints')
@login_required
def my_complaints():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    q = Complaint.query.filter_by(user_id=current_user.id)
    if status in STATUSES:
        q = q.filter_by(status=status)
    pagination = q.order_by(Complaint.created_at.desc()).paginate(page=page, per_page=8, error_out=False)
    return render_template('my_complaints.html', pagination=pagination,
                           statuses=STATUSES, current_status=status)


@main_bp.route('/complaints/new', methods=['GET', 'POST'])
@login_required
def new_complaint():
    if request.method == 'POST':
        cleaned, errors = validate_complaint(request.form)

        # Validate attachment up-front (so we don't save a complaint then fail)
        attachment_result = None
        try:
            file = request.files.get('attachment')
            attachment_result = validate_and_save_file(file)
        except ValueError as e:
            errors.append(str(e))

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('complaint_form.html', categories=CATEGORIES,
                                   form=request.form, mode='new')

        complaint = Complaint(
            title=cleaned['title'], category=cleaned['category'],
            description=cleaned['description'], priority=cleaned['priority'],
            status='Open', user_id=current_user.id,
        )
        db.session.add(complaint)
        db.session.flush()

        if attachment_result:
            saved, original, mime = attachment_result
            db.session.add(ComplaintAttachment(
                complaint_id=complaint.id, filename=saved,
                original_name=original, mime_type=mime))

        db.session.commit()
        write_audit('complaint_create', f'Complaint #{complaint.id} created')

        # Email the user a confirmation that their complaint was registered
        send_email(
            current_user.email,
            f'Complaint Registered \u2014 {complaint.title}',
            f"Hi {current_user.full_name},\n\nYour complaint has been registered "
            f"successfully.\n\nTitle: {complaint.title}\nCategory: {complaint.category}\n"
            f"Priority: {complaint.priority}\nStatus: {complaint.status}\n\n"
            f"We will review it shortly. You can track its status anytime by logging in.\n\n"
            f"Regards,\nComplaintHub Team",
            html=f"<p>Hi <b>{current_user.full_name}</b>,</p><p>Your complaint has been "
                 f"<b>registered successfully</b>.</p>"
                 f"<table style='border-collapse:collapse'>"
                 f"<tr><td style='padding:4px 12px;color:#555'>Title</td><td style='padding:4px 12px'><b>{complaint.title}</b></td></tr>"
                 f"<tr><td style='padding:4px 12px;color:#555'>Category</td><td style='padding:4px 12px'>{complaint.category}</td></tr>"
                 f"<tr><td style='padding:4px 12px;color:#555'>Priority</td><td style='padding:4px 12px'>{complaint.priority}</td></tr>"
                 f"<tr><td style='padding:4px 12px;color:#555'>Status</td><td style='padding:4px 12px'>{complaint.status}</td></tr></table>"
                 f"<p>We will review it shortly. You can track its status anytime by logging in.</p>"
                 f"<p>Regards,<br>ComplaintHub Team</p>")

        flash('Complaint submitted successfully! A confirmation email has been sent to you.', 'success')
        return redirect(url_for('main.view_complaint', cid=complaint.id))

    return render_template('complaint_form.html', categories=CATEGORIES,
                           form={}, mode='new')


@main_bp.route('/complaints/<int:cid>')
@login_required
def view_complaint(cid):
    c = db.session.get(Complaint, cid)
    if not c:
        abort(404)
    # Access control: owner or admin only
    if c.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    comments = ComplaintComment.query.filter_by(complaint_id=cid)\
        .order_by(ComplaintComment.created_at).all()
    return render_template('complaint_detail.html', c=c, comments=comments,
                           statuses=STATUSES)


@main_bp.route('/complaints/<int:cid>/edit', methods=['GET', 'POST'])
@login_required
def edit_complaint(cid):
    c = db.session.get(Complaint, cid)
    if not c:
        abort(404)
    if c.user_id != current_user.id:
        abort(403)
    # Editable only before processing starts
    if c.status != 'Open':
        flash('This complaint can no longer be edited because it is being processed.', 'warning')
        return redirect(url_for('main.view_complaint', cid=cid))

    if request.method == 'POST':
        cleaned, errors = validate_complaint(request.form)

        # Validate any newly uploaded attachment up-front
        attachment_result = None
        try:
            file = request.files.get('attachment')
            attachment_result = validate_and_save_file(file)
        except ValueError as e:
            errors.append(str(e))

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('complaint_form.html', categories=CATEGORIES,
                                   form=request.form, mode='edit', c=c)
        c.title = cleaned['title']
        c.category = cleaned['category']
        c.description = cleaned['description']
        c.priority = cleaned['priority']

        # Save the new attachment if one was uploaded
        if attachment_result:
            saved, original, mime = attachment_result
            db.session.add(ComplaintAttachment(
                complaint_id=c.id, filename=saved,
                original_name=original, mime_type=mime))

        db.session.commit()
        write_audit('complaint_edit', f'Complaint #{c.id} edited')

        # Email the user a confirmation that their complaint was updated
        send_email(
            current_user.email,
            f'Complaint Updated \u2014 {c.title}',
            f"Hi {current_user.full_name},\n\nYour complaint has been updated "
            f"successfully.\n\nTitle: {c.title}\nCategory: {c.category}\n"
            f"Priority: {c.priority}\nStatus: {c.status}\n\nRegards,\nComplaintHub Team",
            html=f"<p>Hi <b>{current_user.full_name}</b>,</p><p>Your complaint has been "
                 f"<b>updated successfully</b>.</p>"
                 f"<table style='border-collapse:collapse'>"
                 f"<tr><td style='padding:4px 12px;color:#555'>Title</td><td style='padding:4px 12px'><b>{c.title}</b></td></tr>"
                 f"<tr><td style='padding:4px 12px;color:#555'>Category</td><td style='padding:4px 12px'>{c.category}</td></tr>"
                 f"<tr><td style='padding:4px 12px;color:#555'>Priority</td><td style='padding:4px 12px'>{c.priority}</td></tr></table>"
                 f"<p>Regards,<br>ComplaintHub Team</p>")

        flash('Complaint updated.', 'success')
        return redirect(url_for('main.view_complaint', cid=cid))

    return render_template('complaint_form.html', categories=CATEGORIES,
                           form={'title': c.title, 'category': c.category,
                                 'description': c.description, 'priority': c.priority},
                           mode='edit', c=c)


@main_bp.route('/complaints/<int:cid>/comment', methods=['POST'])
@login_required
def add_comment(cid):
    c = db.session.get(Complaint, cid)
    if not c:
        abort(404)
    if c.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    message = (request.form.get('message') or '').strip()
    if not message:
        flash('Comment cannot be empty.', 'danger')
    else:
        db.session.add(ComplaintComment(
            complaint_id=cid, user_id=current_user.id, message=message,
            is_admin_remark=current_user.is_admin))
        db.session.commit()
        write_audit('comment_add', f'Comment on complaint #{cid}')
        flash('Comment added.', 'success')
    return redirect(url_for('main.view_complaint', cid=cid))


@main_bp.route('/uploads/<path:filename>')
@login_required
def uploaded_file(filename):
    # Only allow access to attachments the user is permitted to see
    att = ComplaintAttachment.query.filter_by(filename=filename).first()
    if not att:
        abort(404)
    c = db.session.get(Complaint, att.complaint_id)
    if c.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)


@main_bp.route('/profile')
@login_required
def profile():
    return render_template('profile.html')


@main_bp.route('/my-reports')
@login_required
def my_reports():
    """Personal analytics page for a regular user."""
    q = Complaint.query.filter_by(user_id=current_user.id)
    by_status = {s: q.filter_by(status=s).count() for s in STATUSES}
    by_priority = {p: q.filter_by(priority=p).count() for p in ('Low', 'Medium', 'High')}
    by_category = {}
    for c in q.all():
        by_category[c.category] = by_category.get(c.category, 0) + 1
    total = q.count() or 1
    return render_template('my_reports.html', by_status=by_status,
                           by_priority=by_priority, by_category=by_category, total=total)


@main_bp.route('/my-reports/export/pdf')
@login_required
def my_export_pdf():
    """Let a user export their own complaints to PDF."""
    import io
    from datetime import datetime
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from flask import send_file
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), topMargin=1.5 * cm)
    styles = getSampleStyleSheet()
    elems = [Paragraph('My Complaints Report', styles['Title']),
             Paragraph(f"{current_user.full_name} \u2014 {datetime.now().strftime('%d %b %Y %H:%M')}", styles['Normal']),
             Spacer(1, 0.5 * cm)]
    data = [['#', 'Title', 'Category', 'Priority', 'Status', 'Created']]
    for i, c in enumerate(Complaint.query.filter_by(user_id=current_user.id)
                          .order_by(Complaint.id).all(), start=1):
        data.append([str(i), c.title[:35], c.category, c.priority, c.status,
                     c.created_at.strftime('%d/%m/%y')])
    t = Table(data, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4f46e5')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F2F2F2')]),
    ]))
    elems.append(t)
    doc.build(elems)
    buf.seek(0)
    write_audit('user_export_pdf', 'User exported own complaints to PDF')
    return send_file(buf, as_attachment=True, download_name='my_complaints.pdf',
                     mimetype='application/pdf')


@main_bp.route('/my-reports/export/excel')
@login_required
def my_export_excel():
    """Let a user export their own complaints to Excel."""
    import io
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from flask import send_file
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'My Complaints'
    headers = ['#', 'Title', 'Category', 'Priority', 'Status', 'Created']
    ws.append(headers)
    fill = PatternFill(start_color='4f46e5', end_color='4f46e5', fill_type='solid')
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = fill
        cell.alignment = Alignment(horizontal='center')
    for i, c in enumerate(Complaint.query.filter_by(user_id=current_user.id)
                          .order_by(Complaint.id).all(), start=1):
        ws.append([i, c.title, c.category, c.priority, c.status,
                   c.created_at.strftime('%Y-%m-%d %H:%M')])
    for col in ws.columns:
        width = max(len(str(cell.value or '')) for cell in col) + 3
        ws.column_dimensions[col[0].column_letter].width = min(width, 50)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    write_audit('user_export_excel', 'User exported own complaints to Excel')
    return send_file(buf, as_attachment=True, download_name='my_complaints.xlsx',
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
