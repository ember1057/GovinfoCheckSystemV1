import os
import sqlite3
from flask import g, current_app
from werkzeug.security import generate_password_hash

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'], detect_types=sqlite3.PARSE_DECLTYPES)
        g.db.row_factory = sqlite3.Row
    return g.db

def init_db(app):
    with app.app_context():
        db = sqlite3.connect(app.config['DATABASE'], detect_types=sqlite3.PARSE_DECLTYPES)
        db.execute('create table if not exists app_meta (key text primary key, value text)')
        db.execute('insert or ignore into app_meta(key, value) values (?, ?)', ('version', '0.1'))
        db.execute('create table if not exists users (id integer primary key autoincrement, username text unique, password_hash text, role text, is_active integer)')
        db.execute('create table if not exists settings (key text primary key, value text)')
        db.execute('''create table if not exists crawl_items (
            id integer primary key autoincrement,
            keyword text,
            title text,
            cover_url text,
            origin_url text unique,
            source text,
            deep_fetched integer default 0,
            abstract text,
            created_at text default (datetime('now'))
        )''')
        db.execute('''create table if not exists crawl_item (
            id integer primary key autoincrement,
            keyword text,
            title text,
            cover_url text,
            origin_url text unique,
            source text,
            deep_fetched integer default 0,
            abstract text,
            created_at text default (datetime('now'))
        )''')
        db.execute('''create table if not exists crawl_details (
            id integer primary key autoincrement,
            item_id integer,
            final_url text,
            content_excerpt text,
            created_at text default (datetime('now'))
        )''')
        try:
            db.execute("alter table crawl_details add column detail_title text")
        except Exception:
            pass
        db.execute('''create table if not exists crawl_rules (
            id integer primary key autoincrement,
            site text unique,
            display_name text,
            title_xpath text,
            content_xpath text,
            headers_json text,
            created_at text default (datetime('now')),
            updated_at text
        )''')
        try:
            db.execute("alter table crawl_rules add column display_name text")
        except Exception:
            pass
        db.execute('''create table if not exists crawl_item_rules (
            id integer primary key autoincrement,
            item_id integer,
            rule_id integer,
            unique(item_id, rule_id)
        )''')
        db.execute('''create table if not exists ai_engines (
            id integer primary key autoincrement,
            provider text,
            api_url text,
            api_key text,
            model_name text,
            created_at text default (datetime('now')),
            updated_at text
        )''')
        cur = db.execute('select count(*) c from users')
        row = cur.fetchone()
        if row and row[0] == 0:
            db.execute('insert into users(username, password_hash, role, is_active) values (?, ?, ?, ?)', (
                'admin', generate_password_hash('admin123'), 'admin', 1
            ))
        db.execute('insert or ignore into settings(key, value) values (?, ?)', ('app_name', '政企智能舆情分析报告生成智能体应用系统'))
        upload_dir = os.path.join(os.path.dirname(__file__), '..', 'static', 'uploads')
        os.makedirs(os.path.abspath(upload_dir), exist_ok=True)
        db.commit()
        db.close()

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()
