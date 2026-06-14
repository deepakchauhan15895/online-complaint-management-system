"""Create tables and seed initial data (roles, admin, sample users & complaints).

Run once locally:  python init_db.py
On Render it runs automatically via the start command.
"""
from datetime import datetime, timedelta
from app import create_app
from app.extensions import db
from app.models import (Role, User, Complaint, ComplaintComment,
                        ComplaintAttachment, ComplaintAssignment, AuditLog)


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()

        if Role.query.first():
            print('Database already seeded \u2014 skipping.')
            return

        # Roles
        admin_role = Role(name='admin', description='Administrator')
        user_role = Role(name='user', description='Regular user / employee')
        db.session.add_all([admin_role, user_role])
        db.session.commit()

        # Admin user
        admin = User(full_name='System Admin', email='admin@cms.com',
                     mobile='9000000001', role_id=admin_role.id, is_active=True)
        admin.set_password('Admin@123')
        db.session.add(admin)

        # Sample users
        u1 = User(full_name='Deepak Chauhan', email='deepak@cms.com',
                  mobile='9876543210', role_id=user_role.id, is_active=True)
        u1.set_password('User@123')
        u2 = User(full_name='Riya Sharma', email='riya@cms.com',
                  mobile='9876500011', role_id=user_role.id, is_active=True)
        u2.set_password('User@123')
        db.session.add_all([u1, u2])
        db.session.commit()

        # Sample complaints
        c1 = Complaint(title='Login page not loading',
                       category='Technical', priority='High', status='Open',
                       description='The login page shows a blank screen on mobile devices.',
                       user_id=u1.id)
        c2 = Complaint(title='Incorrect billing amount',
                       category='Billing', priority='Medium', status='In Progress',
                       description='I was charged twice for the same service this month.',
                       user_id=u2.id)
        c3 = Complaint(title='Slow customer service response',
                       category='Service', priority='Low', status='Resolved',
                       description='It took three days to get a reply to my query.',
                       user_id=u1.id)
        db.session.add_all([c1, c2, c3])
        db.session.commit()

        db.session.add(ComplaintComment(
            complaint_id=c2.id, user_id=admin.id, is_admin_remark=True,
            message='[Status: Open \u2192 In Progress] We are reviewing your billing records.'))
        db.session.commit()

        print('\u2705 Database seeded successfully!')
        print('\n\u2500\u2500 LOGIN CREDENTIALS \u2500\u2500')
        print('Admin : admin@cms.com / Admin@123')
        print('User  : deepak@cms.com / User@123')


if __name__ == '__main__':
    seed()
