import click
from app.extensions import db
from app.models import Role, User

def register_commands(app):
    @app.cli.command()
    def seed_db():
        """Seed the database with default data."""
        # Seed Roles
        roles = {
            'User': 0,
            'Administrator': 1
        }
        for r_name, perms in roles.items():
            role = Role.query.filter_by(name=r_name).first()
            if role is None:
                role = Role(name=r_name, permissions=perms)
                db.session.add(role)
        db.session.commit()
        
        # Seed Admin User
        admin_role = Role.query.filter_by(name='Administrator').first()
        admin_user = User.query.filter_by(username='admin').first()
        if admin_user is None:
            admin_user = User(username='admin', role=admin_role)
            admin_user.password = 'admin123'
            db.session.add(admin_user)
            db.session.commit()
            print('Admin user created (admin/admin123)')
        else:
            print('Admin user already exists')
