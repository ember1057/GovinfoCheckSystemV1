import os
from flask import Flask
from .db import init_db, close_db

def create_app():
    app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), '..', 'static'), template_folder=os.path.join(os.path.dirname(__file__), '..', 'templates'))
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev')
    app.config['DATABASE'] = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'app.db'))
    app.teardown_appcontext(close_db)
    init_db(app)
    from .routes import bp as main_bp
    from .auth import bp as auth_bp
    from .admin import bp as admin_bp
    from .crawler import bp as crawler_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(crawler_bp)
    app.config['UPLOAD_FOLDER'] = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static', 'uploads'))
    from .db import get_db
    @app.context_processor
    def inject_settings():
        try:
            db = get_db()
            app_name_row = db.execute('select value from settings where key=?', ('app_name',)).fetchone()
            logo_row = db.execute('select value from settings where key=?', ('logo_path',)).fetchone()
            return {'app_name': app_name_row['value'] if app_name_row else '', 'logo_path': logo_row['value'] if logo_row else ''}
        except Exception:
            return {}
    return app

