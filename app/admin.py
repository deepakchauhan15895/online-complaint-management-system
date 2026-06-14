"""Admin blueprint: manage complaints, users, assignments, reports, exports."""
import io
from datetime import datetime
from flask import (Blueprint, render_template, request, redirect, url_for,
                   flash, send_file, abort)
from flask_login import login_required, current_user
from sqlalchemy import or_
from .extensions import db
from .models import (Complaint, ComplaintComment, ComplaintAssignment,
                     User, Role, AuditLog)
from .utils import admin_required, write_audit, send_email

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

STATUSES = ['Open', 'In Progress', 'Resolved', 'Closed', 'Rejected']


def _filtered_complaints_query():
    """Build a complaints query from the current request's filter args.

    Used by the list view AND the Excel/PDF exports so they all apply the
    same filters (status, priority, search). With no filters, returns all.
    """
    status = request.args.get('status', '')
    priority = request.args.get('priority', '')
    search = (request.args.get('q', '') or '').strip()

    query = Complaint.query
    if status in STATUSES:
        query = query.filter_by(status=status)
    if priority in ('Low', 'Medium', 'High'):
        query = query.filter_by(priority=priority)
    if search:
        like = f'%{search}%'
        query = query.filter(or_(Complaint.title.ilike(like),
                                 Complaint.description.ilike(like),
                                 Complaint.category.ilike(like)))
    return query


@admin_bp.route('/complaints')
@login_required
@admin_required
def complaints():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    priority = request.args.get('priority', '')
    search = (request.args.get('q', '') or '').strip()

    query = _filtered_complaints_query()
    pagination = query.order_by(Complaint.created_at.desc())\
        .paginate(page=page, per_page=10, error_out=False)
    return render_template('admin_complaints.html', pagination=pagination,
                           statuses=STATUSES, current_status=status,
                           current_priority=priority, search=search)


@admin_bp.route('/complaints/<int:cid>/status', methods=['POST'])
@login_required
@admin_required
def update_status(cid):
    c = db.session.get(Complaint, cid)
    if not c:
        abort(404)
    new_status = request.form.get('status')
    remark = (request.form.get('remark') or '').strip()
    if new_status not in STATUSES:
        flash('Invalid status.', 'danger')
        return redirect(url_for('main.view_complaint', cid=cid))

    old = c.status
    c.status = new_status
    if remark:
        db.session.add(ComplaintComment(
            complaint_id=cid, user_id=current_user.id,
            message=f'[Status: {old} \u2192 {new_status}] {remark}',
            is_admin_remark=True))
    db.session.commit()
    write_audit('status_update', f'Complaint #{cid}: {old} -> {new_status}')

    # Notify the complaint owner of the status change
    if new_status == 'Resolved':
        subject = f'Your complaint has been Resolved \u2014 {c.title}'
        intro = ('Good news! Your complaint has been <b>resolved</b>. '
                 'If you are satisfied, no further action is needed. '
                 'If the issue persists, you can add a comment on the complaint.')
        intro_txt = ('Good news! Your complaint has been resolved. If you are satisfied, '
                     'no further action is needed. If the issue persists, you can add a '
                     'comment on the complaint.')
    else:
        subject = f'Complaint status updated \u2014 {c.title}'
        intro = f'The status of your complaint has been updated to <b>{new_status}</b>.'
        intro_txt = f'The status of your complaint has been updated to {new_status}.'

    remark_txt = f'\n\nRemark from admin: {remark}' if remark else ''
    remark_html = (f"<p style='background:#f1f5f9;padding:10px 14px;border-radius:8px'>"
                   f"<b>Remark from admin:</b> {remark}</p>") if remark else ''

    send_email(
        c.owner.email, subject,
        f"Hi {c.owner.full_name},\n\n{intro_txt}\n\nComplaint: {c.title}\n"
        f"New status: {new_status}{remark_txt}\n\nRegards,\nComplaintHub Team",
        html=f"<p>Hi <b>{c.owner.full_name}</b>,</p><p>{intro}</p>"
             f"<table style='border-collapse:collapse'>"
             f"<tr><td style='padding:4px 12px;color:#555'>Complaint</td><td style='padding:4px 12px'><b>{c.title}</b></td></tr>"
             f"<tr><td style='padding:4px 12px;color:#555'>New status</td><td style='padding:4px 12px'><b>{new_status}</b></td></tr></table>"
             f"{remark_html}<p>Regards,<br>ComplaintHub Team</p>")
    flash(f'Status updated to {new_status}.', 'success')
    return redirect(url_for('main.view_complaint', cid=cid))


@admin_bp.route('/complaints/<int:cid>/assign', methods=['POST'])
@login_required
@admin_required
def assign(cid):
    c = db.session.get(Complaint, cid)
    if not c:
        abort(404)
    assignee_id = request.form.get('assignee_id') or None
    if c.assignment:
        c.assignment.assigned_to = assignee_id
        c.assignment.assigned_by = current_user.id
        c.assignment.assigned_at = datetime.utcnow()
    else:
        db.session.add(ComplaintAssignment(
            complaint_id=cid, assigned_to=assignee_id,
            assigned_by=current_user.id))
    if c.status == 'Open':
        c.status = 'In Progress'
    db.session.commit()
    write_audit('assign', f'Complaint #{cid} assigned to user {assignee_id}')
    flash('Complaint assigned.', 'success')
    return redirect(url_for('main.view_complaint', cid=cid))


@admin_bp.route('/users')
@login_required
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    search = (request.args.get('q', '') or '').strip()
    query = User.query
    if search:
        like = f'%{search}%'
        query = query.filter(or_(User.full_name.ilike(like),
                                 User.email.ilike(like)))
    pagination = query.order_by(User.created_at.desc())\
        .paginate(page=page, per_page=10, error_out=False)
    return render_template('admin_users.html', pagination=pagination, search=search)


@admin_bp.route('/users/<int:uid>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_user(uid):
    u = db.session.get(User, uid)
    if not u:
        abort(404)
    if u.id == current_user.id:
        flash('You cannot deactivate your own account.', 'warning')
        return redirect(url_for('admin.users'))
    u.is_active = not u.is_active
    db.session.commit()
    write_audit('user_toggle', f'User {u.email} active={u.is_active}')
    flash(f'User {"activated" if u.is_active else "deactivated"}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/reports')
@login_required
@admin_required
def reports():
    by_status = {s: Complaint.query.filter_by(status=s).count() for s in STATUSES}
    by_priority = {p: Complaint.query.filter_by(priority=p).count()
                   for p in ('Low', 'Medium', 'High')}
    by_category = {}
    for c in Complaint.query.all():
        by_category[c.category] = by_category.get(c.category, 0) + 1
    total = Complaint.query.count() or 1
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(20).all()
    return render_template('admin_reports.html', by_status=by_status,
                           by_priority=by_priority, by_category=by_category,
                           total=total, logs=logs)


@admin_bp.route('/export/excel')
@login_required
@admin_required
def export_excel():
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Complaints'
    headers = ['ID', 'Title', 'Category', 'Priority', 'Status',
               'Submitted By', 'Email', 'Created']
    ws.append(headers)
    fill = PatternFill(start_color='0D6EFD', end_color='0D6EFD', fill_type='solid')
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = fill
        cell.alignment = Alignment(horizontal='center')
    for c in _filtered_complaints_query().order_by(Complaint.id).all():
        ws.append([c.id, c.title, c.category, c.priority, c.status,
                   c.owner.full_name, c.owner.email,
                   c.created_at.strftime('%Y-%m-%d %H:%M')])
    for col in ws.columns:
        width = max(len(str(cell.value or '')) for cell in col) + 3
        ws.column_dimensions[col[0].column_letter].width = min(width, 50)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    write_audit('export_excel', 'Complaints exported to Excel')
    return send_file(buf, as_attachment=True, download_name='complaints_report.xlsx',
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


@admin_bp.route('/export/pdf')
@login_required
@admin_required
def export_pdf():
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), topMargin=1.5 * cm)
    styles = getSampleStyleSheet()
    # Show which filters are active in the report subtitle
    fstatus = request.args.get('status', '')
    fpriority = request.args.get('priority', '')
    fsearch = (request.args.get('q', '') or '').strip()
    active = []
    if fstatus: active.append(f"Status: {fstatus}")
    if fpriority: active.append(f"Priority: {fpriority}")
    if fsearch: active.append(f"Search: '{fsearch}'")
    filter_line = ('Filters \u2014 ' + ', '.join(active)) if active else 'All complaints'

    elems = [Paragraph('Online Complaint Management System \u2014 Complaints Report', styles['Title']),
             Paragraph(f"Generated: {datetime.now().strftime('%d %b %Y %H:%M')}", styles['Normal']),
             Paragraph(filter_line, styles['Normal']),
             Spacer(1, 0.5 * cm)]
    data = [['ID', 'Title', 'Category', 'Priority', 'Status', 'Submitted By', 'Created']]
    for c in _filtered_complaints_query().order_by(Complaint.id).all():
        data.append([str(c.id), c.title[:30], c.category, c.priority, c.status,
                     c.owner.full_name, c.created_at.strftime('%d/%m/%y')])
    t = Table(data, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0D6EFD')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F2F2F2')]),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elems.append(t)
    doc.build(elems)
    buf.seek(0)
    write_audit('export_pdf', 'Complaints exported to PDF')
    return send_file(buf, as_attachment=True, download_name='complaints_report.pdf',
                     mimetype='application/pdf')
