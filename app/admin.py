import os
from flask import Blueprint, render_template, request, redirect, url_for, session, current_app
from werkzeug.security import generate_password_hash
from .db import get_db
import json
import re
import requests
from bs4 import BeautifulSoup
import urllib.parse

bp = Blueprint('admin', __name__, url_prefix='/admin')

def require_admin():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))

@bp.route('/')
def dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    return render_template('admin/dashboard.html')

@bp.route('/users', methods=['GET', 'POST'])
def users():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    if request.method == 'POST':
        username = request.form.get('username','').strip()
        password = request.form.get('password','')
        role = request.form.get('role','user')
        if username and password:
            db.execute('insert into users(username, password_hash, role, is_active) values (?, ?, ?, ?)', (
                username, generate_password_hash(password), role, 1
            ))
            db.commit()
        return redirect(url_for('admin.users'))
    rows = db.execute('select id, username, role, is_active from users order by id').fetchall()
    return render_template('admin/users.html', users=rows)

@bp.route('/settings', methods=['GET', 'POST'])
def settings():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    if request.method == 'POST':
        app_name = request.form.get('app_name','').strip()
        file = request.files.get('logo')
        if app_name:
            db.execute('insert or replace into settings(key, value) values (?, ?)', ('app_name', app_name))
        logo_path = None
        if file and file.filename:
            save_dir = current_app.config['UPLOAD_FOLDER']
            os.makedirs(save_dir, exist_ok=True)
            logo_path = 'uploads/logo.png'
            file.save(os.path.join(save_dir, 'logo.png'))
            db.execute('insert or replace into settings(key, value) values (?, ?)', ('logo_path', logo_path))
        db.commit()
        return redirect(url_for('admin.settings'))
    app_name_row = db.execute('select value from settings where key=?', ('app_name',)).fetchone()
    logo_row = db.execute('select value from settings where key=?', ('logo_path',)).fetchone()
    return render_template('admin/settings.html', app_name=app_name_row['value'] if app_name_row else '', logo_path=logo_row['value'] if logo_row else '')

@bp.route('/collect')
def collect():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    return render_template('admin/collect.html')

@bp.route('/warehouse')
def warehouse():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    return render_template('admin/warehouse.html')

@bp.route('/warehouse/list')
def warehouse_list():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    keyword = request.args.get('keyword','').strip()
    q = f"%{keyword}%" if keyword else '%'
    rows = db.execute('''
        select id, keyword, title, cover_url, origin_url, source, deep_fetched,
               (select count(1) from crawl_details d where d.item_id = crawl_item.id) as detail_count
        from crawl_item
        where title like ? or keyword like ?
        order by id desc
        limit 200
    ''' , (q, q)).fetchall()
    items = [dict(r) for r in rows]
    for it in items:
        agg = db.execute('select group_concat(site) as sites, count(1) as cnt from crawl_rules where id in (select rule_id from crawl_item_rules where item_id=?)', (it['id'],)).fetchone()
        it['bound_rule_count'] = agg['cnt'] if agg and agg['cnt'] else 0
        it['bound_sites'] = agg['sites'] if agg and agg['sites'] else ''
        try:
            domain = urllib.parse.urlparse(it['origin_url'] or '').netloc
        except Exception:
            domain = ''
        it['domain'] = domain
        it['source_display'] = ((it.get('source') or '') + (f" ({domain})" if domain else '')).strip()
    return {'items': items}

@bp.route('/warehouse/update', methods=['POST'])
def warehouse_update():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    p = request.get_json(force=True) or {}
    id_ = p.get('id')
    if not id_:
        return {'error':'missing id'}, 400
    fields = ['title','source','cover_url','keyword']
    sets = []
    args = []
    for f in fields:
        if f in p:
            sets.append(f"{f}=?")
            args.append(p.get(f))
    if not sets:
        return {'updated':0}
    args.append(id_)
    db.execute(f"update crawl_item set {', '.join(sets)} where id=?", args)
    db.commit()
    return {'updated':1}

@bp.route('/warehouse/delete', methods=['POST'])
def warehouse_delete():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    p = request.get_json(force=True) or {}
    id_ = p.get('id')
    if not id_:
        return {'error':'missing id'}, 400
    db.execute('delete from crawl_details where item_id=?', (id_,))
    db.execute('delete from crawl_item where id=?', (id_,))
    db.commit()
    return {'deleted':1}

@bp.route('/warehouse/analyze', methods=['POST'])
def warehouse_analyze():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    p = request.get_json(force=True) or {}
    id_ = p.get('id')
    return {'id': id_, 'status': 'not_implemented', 'message': 'AI解析入口预留'}

@bp.route('/warehouse/detail')
def warehouse_detail():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    id_ = request.args.get('id')
    if not id_:
        return {'error':'missing id'}, 400
    row = db.execute('select id, origin_url, title from crawl_item where id=?', (id_,)).fetchone()
    if not row:
        return {'error':'not found'}, 404
    det = db.execute('select final_url, content_excerpt, detail_title, created_at from crawl_details where item_id=? order by id desc', (id_,)).fetchone()
    if not det:
        return {'id': row['id'], 'final_url': row['origin_url'], 'title': row['title'] or '', 'content': '', 'has_detail': False}
    return {'id': row['id'], 'final_url': det['final_url'] or row['origin_url'], 'title': (det['detail_title'] or row['title'] or ''), 'content': det['content_excerpt'] or '', 'has_detail': True}

def _match_rule(db, source: str):
    s = (source or '').lower()
    rows = db.execute('select id, site, title_xpath, content_xpath, headers_json from crawl_rules order by length(site) desc').fetchall()
    for r in rows:
        site = (r['site'] or '').strip().lower()
        if not site:
            continue
        if site in s or s.endswith(site):
            return dict(r)
    return None

def _match_rules(db, source: str):
    s = (source or '').lower()
    rows = db.execute('select id, site, display_name, title_xpath, content_xpath, headers_json from crawl_rules order by length(site) desc').fetchall()
    out = []
    for r in rows:
        site = (r['site'] or '').strip().lower()
        if site and (site in s or s.endswith(site)):
            out.append(dict(r))
    return out

def _xpath_to_css(x: str) -> str:
    if not x:
        return ''
    s = x.strip()
    s = re.sub(r"^//", '', s)
    s = re.sub(r"^/+", '', s)
    s = s.replace('//', ' ')
    s = s.replace('/', ' ')
    s = re.sub(r"\[\d+\]", '', s)
    s = re.sub(r"\[@id=['\"]([^'\"]+)['\"]\]", r"#\1", s)
    s = re.sub(r"(\w+)#", r"\1#", s)
    s = re.sub(r"\[@class=['\"]([^'\"]+)['\"]\]", lambda m: ''.join(['.'+c for c in m.group(1).split()]), s)
    s = re.sub(r"contains\(@class,\s*['\"]([^'\"]+)['\"]\)", lambda m: '.'+m.group(1), s)
    s = re.sub(r"\[(?:@)?(\w+)=['\"]([^'\"]+)['\"]\]", r"[\1='\2']", s)
    return s

def _extract_with_rule(url: str, rule: dict | None):
    headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'accept-language': 'zh-CN,zh;q=0.9',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0 Safari/537.36',
        'accept-encoding': 'gzip, deflate',
    }
    used_selector = None
    if rule and rule.get('headers_json'):
        try:
            h2 = json.loads(rule['headers_json'])
            for k, v in h2.items():
                if not v:
                    continue
                if k.lower() == 'accept-encoding':
                    headers['accept-encoding'] = 'gzip, deflate'
                else:
                    headers[k.lower()] = v
        except Exception:
            pass
    r = requests.get(url, headers=headers, timeout=12, allow_redirects=True)
    soup = BeautifulSoup(r.content, 'html.parser')
    title = ''
    content = ''
    # title
    if rule and rule.get('title_xpath'):
        css = _xpath_to_css(rule['title_xpath'])
        if css:
            el = soup.select_one(css)
            if el:
                title = (el.get_text() or '').strip()
    if not title:
        t1 = soup.select_one('h1')
        if t1:
            title = (t1.get_text() or '').strip()
        if not title:
            t2 = soup.select_one('title')
            if t2:
                title = (t2.get_text() or '').strip()
    # content
    rule_succeeded = False
    if rule and rule.get('content_xpath'):
        css = _xpath_to_css(rule['content_xpath'])
        if css:
            node = soup.select_one(css)
            if node:
                used_selector = css
                parts = []
                for p in node.find_all(['p','div','span']):
                    txt = (p.get_text() or '').strip()
                    if len(txt) >= 10:
                        parts.append(txt)
                    if sum(len(t) for t in parts) > 5000:
                        break
                content = '\n'.join(parts)
                if content:
                    rule_succeeded = True
    if not content:
        selectors = ['article', '.article', '#article', '.article-content', '.content', '#content', '.post', '.main-content']
        node = None
        for sel in selectors:
            node = soup.select_one(sel)
            if node:
                used_selector = sel
                break
        if not node:
            node = soup
        parts = []
        for p in node.find_all(['p','div','span']):
            txt = (p.get_text() or '').strip()
            if len(txt) >= 10:
                parts.append(txt)
            if sum(len(t) for t in parts) > 5000:
                break
        content = '\n'.join(parts)
    return title, content, used_selector, rule_succeeded

@bp.route('/warehouse/deep_rule_batch', methods=['POST'])
def warehouse_deep_rule_batch():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    p = request.get_json(force=True) or {}
    ids = p.get('ids') or []
    if not ids:
        id_ = p.get('id')
        if id_:
            ids = [id_]
    results = []
    for id_ in ids:
        try:
            row = db.execute('select id, origin_url, source, title, keyword from crawl_item where id=?', (id_,)).fetchone()
            if not row:
                results.append({'id': id_, 'error': 'not_found'})
                continue
            bound = db.execute('select rule_id from crawl_item_rules where item_id=?', (id_,)).fetchall()
            rules = []
            if bound:
                for rr in bound:
                    r = db.execute('select id, site, display_name, title_xpath, content_xpath, headers_json from crawl_rules where id=?', (rr['rule_id'],)).fetchone()
                    if r:
                        rules.append(dict(r))
            else:
                rules = _match_rules(db, row['source'])
            title = ''
            content = ''
            used_sel = None
            rule_ok = False
            for rule in rules or [None]:
                t, c, s, ok = _extract_with_rule(row['origin_url'], rule)
                if t and not title:
                    title = t
                if c:
                    content = c; used_sel = s; rule_ok = ok
                    break
            # auto update rule when provided selector failed
            if rule and used_sel and not rule_ok:
                db.execute('update crawl_rules set content_xpath=?, updated_at=datetime("now") where id=?', (used_sel, rule['id']))
            # update item and store detail
            new_title = title or (row['title'] or '')
            if content:
                db.execute('update crawl_item set deep_fetched=1, title=coalesce(?, title) where id=?', (new_title, id_))
                db.execute('insert into crawl_details(item_id, final_url, content_excerpt, detail_title) values (?, ?, ?, ?)', (id_, row['origin_url'], content, new_title))
                results.append({'id': id_, 'stored': True, 'title': new_title, 'content_len': len(content)})
            else:
                db.execute('update crawl_item set title=coalesce(?, title) where id=?', (new_title, id_))
                results.append({'id': id_, 'stored': False, 'title': new_title, 'content_len': 0})
        except Exception as e:
            results.append({'id': id_, 'error': str(e), 'stored': False})
    db.commit()
    return {'processed': len(results), 'results': results}

@bp.route('/warehouse/auto_bind', methods=['POST'])
def warehouse_auto_bind():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    p = request.get_json(force=True) or {}
    ids = p.get('ids') or []
    if not ids:
        return {'error':'missing ids'}, 400
    bound_items = 0
    for item_id in ids:
        row = db.execute('select id, origin_url, source from crawl_item where id=?', (item_id,)).fetchone()
        if not row:
            continue
        try:
            domain = urllib.parse.urlparse(row['origin_url'] or '').netloc.strip().lower()
        except Exception:
            domain = ''
        src_name = (row['source'] or '').strip().lower()
        candidates = db.execute('select id, site, display_name from crawl_rules').fetchall()
        match_ids = []
        for r in candidates:
            site = (r['site'] or '').strip().lower()
            name = (r['display_name'] or '').strip().lower()
            if not site:
                continue
            cond_site = (site==domain) or domain.endswith(site)
            cond_name = (not src_name) or (name==src_name) or (src_name in name) or (name in src_name)
            if cond_site and cond_name:
                match_ids.append(r['id'])
        if match_ids:
            db.execute('delete from crawl_item_rules where item_id=?', (item_id,))
            for rid in match_ids:
                try:
                    db.execute('insert into crawl_item_rules(item_id, rule_id) values (?, ?)', (item_id, rid))
                except Exception:
                    continue
            bound_items += 1
    db.commit()
    return {'bound_items': bound_items}

@bp.route('/warehouse/bind_rules', methods=['POST'])
def warehouse_bind_rules():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    p = request.get_json(force=True) or {}
    ids = p.get('ids') or []
    id_ = p.get('id')
    if id_ and not ids:
        ids = [id_]
    rule_ids = p.get('rule_ids') or []
    if not ids or not rule_ids:
        return {'error':'missing ids or rule_ids'}, 400
    for item_id in ids:
        db.execute('delete from crawl_item_rules where item_id=?', (item_id,))
        for rid in rule_ids:
            try:
                db.execute('insert into crawl_item_rules(item_id, rule_id) values (?, ?)', (item_id, rid))
            except Exception:
                continue
    db.commit()
    return {'bound': len(ids), 'rules': len(rule_ids)}

@bp.route('/rules')
def rules():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    return render_template('admin/rules.html')

@bp.route('/ai_engines')
def ai_engines_page():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    return render_template('admin/ai_engines.html')

@bp.route('/rules/list')
def rules_list():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    rows = db.execute('select id, site, display_name, title_xpath, content_xpath, headers_json from crawl_rules order by id desc').fetchall()
    return {'items': [dict(r) for r in rows]}

@bp.route('/rules/options')
def rules_options():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    source = (request.args.get('source') or '').strip().lower()
    if source:
        rows = db.execute('select id, site, display_name, title_xpath, content_xpath from crawl_rules order by length(site) desc').fetchall()
        items = []
        for r in rows:
            site = (r['site'] or '').strip().lower()
            if site and (site in source or source.endswith(site)):
                items.append(dict(r))
    else:
        items = [dict(r) for r in db.execute('select id, site, display_name, title_xpath, content_xpath from crawl_rules order by id desc').fetchall()]
    return {'items': items}

@bp.route('/rules/save', methods=['POST'])
def rules_save():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    p = request.get_json(force=True) or {}
    id_ = p.get('id')
    site = (p.get('site') or '').strip()
    if not site:
        return {'error':'missing site'}, 400
    title_xpath = p.get('title_xpath') or ''
    content_xpath = p.get('content_xpath') or ''
    headers_json = p.get('headers_json') or ''
    headers_raw = p.get('headers_raw') or ''
    display_name = p.get('display_name') or ''
    if headers_raw and not headers_json:
        headers_json = _normalize_headers_text(headers_raw)
    if id_:
        db.execute('update crawl_rules set site=?, display_name=?, title_xpath=?, content_xpath=?, headers_json=?, updated_at=datetime("now") where id=?', (site, display_name, title_xpath, content_xpath, headers_json, id_))
        db.commit()
        return {'updated':1}
    else:
        db.execute('insert or replace into crawl_rules(site, display_name, title_xpath, content_xpath, headers_json, updated_at) values (?, ?, ?, ?, ?, datetime("now"))', (site, display_name, title_xpath, content_xpath, headers_json))
        db.commit()
        return {'inserted':1}

@bp.route('/rules/delete', methods=['POST'])
def rules_delete():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    p = request.get_json(force=True) or {}
    id_ = p.get('id')
    if not id_:
        return {'error':'missing id'}, 400
    db.execute('delete from crawl_rules where id=?', (id_,))
    db.commit()
    return {'deleted':1}

@bp.route('/rules/duplicate', methods=['POST'])
def rules_duplicate():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    p = request.get_json(force=True) or {}
    id_ = p.get('id')
    new_site = (p.get('site') or '').strip()
    if not id_:
        return {'error':'missing id'}, 400
    if not new_site:
        return {'error':'missing site'}, 400
    r = db.execute('select site, title_xpath, content_xpath, headers_json from crawl_rules where id=?', (id_,)).fetchone()
    if not r:
        return {'error':'not found'}, 404
    db.execute('insert into crawl_rules(site, title_xpath, content_xpath, headers_json, updated_at) values (?, ?, ?, ?, datetime("now"))', (
        new_site, r['title_xpath'] or '', r['content_xpath'] or '', r['headers_json'] or ''
    ))
    db.commit()
    return {'inserted':1}

@bp.route('/ai_engines/list')
def ai_engines_list():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    rows = db.execute('select id, provider, api_url, api_key, model_name from ai_engines order by id desc').fetchall()
    return {'items': [dict(r) for r in rows]}

@bp.route('/ai_engines/save', methods=['POST'])
def ai_engines_save():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    p = request.get_json(force=True) or {}
    id_ = p.get('id')
    provider = (p.get('provider') or '').strip()
    api_url = (p.get('api_url') or '').strip()
    api_key = (p.get('api_key') or '').strip()
    model_name = (p.get('model_name') or '').strip()
    if not provider or not api_url or not model_name:
        return {'error':'missing provider/api_url/model_name'}, 400
    if id_:
        db.execute('update ai_engines set provider=?, api_url=?, api_key=?, model_name=?, updated_at=datetime("now") where id=?', (
            provider, api_url, api_key, model_name, id_
        ))
        db.commit()
        return {'updated':1}
    else:
        db.execute('insert into ai_engines(provider, api_url, api_key, model_name, updated_at) values (?, ?, ?, ?, datetime("now"))', (
            provider, api_url, api_key, model_name
        ))
        db.commit()
        return {'inserted':1}

@bp.route('/ai_engines/delete', methods=['POST'])
def ai_engines_delete():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    p = request.get_json(force=True) or {}
    id_ = p.get('id')
    if not id_:
        return {'error':'missing id'}, 400
    db.execute('delete from ai_engines where id=?', (id_,))
    db.commit()
    return {'deleted':1}

@bp.route('/ai_engines/chat', methods=['POST'])
def ai_engines_chat():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    p = request.get_json(force=True) or {}
    id_ = p.get('id')
    messages = p.get('messages') or []
    if not id_ or not messages:
        return {'error':'missing id or messages'}, 400
    row = db.execute('select api_url, api_key, model_name from ai_engines where id=?', (id_,)).fetchone()
    if not row:
        return {'error':'engine not found'}, 404
    api_url = (row['api_url'] or '').strip()
    api_key = (row['api_key'] or '').strip()
    model_name = (row['model_name'] or '').strip()
    if api_url.startswith('mock://'):
        last_user = ''
        for m in reversed(messages):
            if m.get('role') == 'user':
                last_user = m.get('content') or ''
                break
        return {'reply': 'echo: ' + last_user}
    headers = {'Authorization': 'Bearer ' + api_key, 'Content-Type': 'application/json'}
    def last_user(ms):
        for m in reversed(ms):
            if m.get('role') == 'user':
                return m.get('content') or ''
        return ''
    def try_chat(url):
        p = {'model': model_name, 'messages': messages}
        return requests.post(url, headers=headers, json=p, timeout=20)
    def try_completion(url):
        prompt = last_user(messages)
        p = {'model': model_name, 'prompt': prompt}
        return requests.post(url, headers=headers, json=p, timeout=20)
    cands = [api_url]
    u = api_url.rstrip('/')
    if u.endswith('/v1'):
        cands.append(u + '/chat/completions')
        cands.append(u + '/completions')
    else:
        cands.append(u + '/v1/chat/completions')
        cands.append(u + '/v1/completions')
    errors = []
    for url in cands:
        try:
            r = try_chat(url)
            if r.status_code == 404:
                rc = try_completion(url)
                r = rc
            if r.status_code >= 400:
                try:
                    errj = r.json()
                    msg = errj.get('error') or errj.get('message') or str(errj)
                except Exception:
                    msg = r.text
                errors.append(f'{url} -> HTTP {r.status_code}: {msg}')
                continue
            j = {}
            try:
                j = r.json()
            except Exception:
                pass
            content = ''
            try:
                content = j['choices'][0]['message']['content']
            except Exception:
                try:
                    content = j['choices'][0]['text']
                except Exception:
                    content = r.text or ''
            return {'reply': content or ''}
        except Exception as e:
            errors.append(f'{url} -> {str(e)}')
            continue
    return {'reply': '', 'error': '; '.join(errors) or 'no endpoint succeeded'}

def _normalize_headers_text(txt: str) -> str:
    lines = [l.strip() for l in (txt or '').splitlines()]
    headers = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line:
            i += 1
            continue
        if ':' in line:
            k, v = line.split(':', 1)
            headers[k.strip()] = v.strip()
            i += 1
            continue
        key = line
        val = ''
        j = i + 1
        while j < len(lines) and not lines[j].lower() in ('accept','accept-encoding','accept-language','cache-control','connection','host','referer','sec-ch-ua','sec-ch-ua-mobile','sec-ch-ua-platform','sec-fetch-dest','sec-fetch-mode','sec-fetch-site','sec-fetch-user','upgrade-insecure-requests','user-agent') and ':' not in lines[j]:
            j += 1
        if i + 1 < len(lines):
            val = lines[i+1].strip()
        headers[key] = val
        i = j
    norm = {}
    for k, v in headers.items():
        kk = k.strip().lower()
        norm[kk] = v.strip()
    clean = {}
    if 'accept' in norm and norm['accept']:
        clean['accept'] = norm['accept']
    if 'accept-language' in norm and norm['accept-language']:
        clean['accept-language'] = norm['accept-language']
    ae = norm.get('accept-encoding')
    if ae:
        clean['accept-encoding'] = 'gzip, deflate'
    ua = norm.get('user-agent')
    if ua:
        clean['user-agent'] = ua
    ref = norm.get('referer')
    if ref:
        clean['referer'] = ref
    schu = norm.get('sec-ch-ua')
    if schu:
        clean['sec-ch-ua'] = schu
    return json.dumps(clean, ensure_ascii=False)

@bp.route('/rules/normalize', methods=['POST'])
def rules_normalize():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    p = request.get_json(force=True) or {}
    text = p.get('text') or ''
    return {'headers_json': _normalize_headers_text(text)}

@bp.route('/collect/save', methods=['POST'])
def collect_save():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    data = request.get_json(force=True) or {}
    items = data.get('items') or []
    inserted = 0
    updated = 0
    for it in items:
        try:
            src = it.get('source') or ''
            if not src and it.get('origin_url'):
                try:
                    import urllib.parse
                    src = urllib.parse.urlparse(it.get('origin_url')).netloc
                except Exception:
                    src = ''
            # upsert: update if exists, else insert
            row = db.execute('select id, deep_fetched from crawl_item where origin_url=?', (it.get('origin_url'),)).fetchone()
            if row:
                db.execute('update crawl_item set keyword=?, title=?, cover_url=coalesce(?, cover_url), source=coalesce(?, source), abstract=coalesce(?, abstract) where id=?', (
                    data.get('keyword',''), it.get('title',''), it.get('cover_url'), src, it.get('abstract',''), row['id']
                ))
                updated += 1
            else:
                db.execute('insert into crawl_item(keyword, title, cover_url, origin_url, source, abstract, deep_fetched) values (?, ?, ?, ?, ?, ?, ?)', (
                    data.get('keyword',''), it.get('title',''), it.get('cover_url'), it.get('origin_url'), src, it.get('abstract',''), 0
                ))
                inserted += 1
        except Exception:
            continue
    db.commit()
    return {'inserted': inserted, 'updated': updated, 'saved': inserted + updated}

@bp.route('/collect/list')
def collect_list():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    rows = db.execute('select id, keyword, title, cover_url, origin_url, source, deep_fetched from crawl_item order by id desc limit 100').fetchall()
    items = [dict(r) for r in rows]
    return {'items': items, 'count': len(items)}

@bp.route('/collect/deep', methods=['POST'])
def collect_deep():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    payload = request.get_json(force=True) or {}
    item_id = payload.get('id')
    origin_url = payload.get('origin_url')
    if not item_id and not origin_url:
        return {'error':'missing id or origin_url'}, 400
    if not item_id:
        row = db.execute('select id, origin_url from crawl_item where origin_url=?', (origin_url,)).fetchone()
        if row:
            item_id = row['id']
    if not item_id and origin_url:
        from app.crawler import fetch_meta
        final, meta_title, _img = fetch_meta(origin_url)
        # derive source
        try:
            import urllib.parse
            src = urllib.parse.urlparse(final).netloc
        except Exception:
            src = ''
        db.execute('insert or ignore into crawl_item(keyword, title, cover_url, origin_url, source, abstract, deep_fetched) values (?, ?, ?, ?, ?, ?, ?)', (
            payload.get('keyword',''), payload.get('title') or meta_title or '', _img, final, src, '', 1
        ))
        db.commit()
        row = db.execute('select id, origin_url from crawl_item where origin_url=?', (final,)).fetchone()
        if row:
            item_id = row['id']
    row = db.execute('select id, origin_url, source, title, keyword from crawl_item where id=?', (item_id,)).fetchone()
    if not row:
        return {'error':'not found'}, 404
    from app.crawler import fetch_meta, fetch_detail_content
    final, meta_title, _img = fetch_meta(row['origin_url'])
    content = fetch_detail_content(final)
    # ensure source and title
    try:
        import urllib.parse
        src = urllib.parse.urlparse(final).netloc
    except Exception:
        src = row['source'] or ''
    new_title = row['title'] or (meta_title or '')
    new_keyword = row['keyword'] or payload.get('keyword','')
    db.execute('update crawl_item set deep_fetched=1, cover_url=coalesce(?, cover_url), source=coalesce(?, source), title=coalesce(?, title), keyword=coalesce(?, keyword) where id=?', (_img, src, new_title, new_keyword, item_id))
    db.commit()
    return {'id': item_id, 'final_url': final, 'deep_fetched': 1, 'title': new_title, 'cover_url': _img, 'source': src, 'keyword': new_keyword, 'content': content}

@bp.route('/collect/deep/store', methods=['POST'])
def collect_deep_store():
    if session.get('role') != 'admin':
        return redirect(url_for('main.index'))
    db = get_db()
    payload = request.get_json(force=True) or {}
    item_id = payload.get('id')
    origin_url = payload.get('origin_url')
    content = payload.get('content','')
    if not item_id and origin_url:
        row = db.execute('select id from crawl_item where origin_url=?', (origin_url,)).fetchone()
        if row:
            item_id = row['id']
    if not item_id:
        return {'error':'missing id'}, 400
    row = db.execute('select origin_url from crawl_item where id=?', (item_id,)).fetchone()
    if not row:
        return {'error':'not found'}, 404
    final_url = row['origin_url']
    trow = db.execute('select title from crawl_item where id=?', (item_id,)).fetchone()
    dtitle = trow['title'] if trow else ''
    db.execute('insert into crawl_details(item_id, final_url, content_excerpt, detail_title) values (?, ?, ?, ?)', (item_id, final_url, content or '', dtitle))
    if content:
        db.execute('update crawl_item set deep_fetched=1 where id=?', (item_id,))
    db.commit()
    return {'id': item_id, 'stored': True}
