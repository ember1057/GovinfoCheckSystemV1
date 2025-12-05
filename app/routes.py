from flask import Blueprint, render_template, session, redirect, url_for
from .db import get_db

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    if not session.get('user_id'):
        return redirect(url_for('auth.login'))
    db = get_db()
    cur = db.execute('select value from app_meta where key=?', ('version',))
    row = cur.fetchone()
    version = row['value'] if row else ''
    app_name_row = db.execute('select value from settings where key=?', ('app_name',)).fetchone()
    app_name = app_name_row['value'] if app_name_row else ''
    return render_template('index.html', version=version, app_name=app_name, role=session.get('role'))

@bp.route('/crawl')
def crawl_page():
    if not session.get('user_id'):
        return redirect(url_for('auth.login'))
    return render_template('crawl.html')

@bp.route('/debug/routes')
def routes_map():
    from flask import current_app
    return "\n".join(sorted([str(r) for r in current_app.url_map.iter_rules()]))
