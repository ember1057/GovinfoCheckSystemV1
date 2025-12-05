import os
import re
import urllib.parse
import requests
from bs4 import BeautifulSoup
from flask import Blueprint, request, jsonify, session
from .db import get_db

DEFAULT_HEADERS = {
    'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'accept-language': 'zh-CN,zh;q=0.9',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0 Safari/537.36',
}

XINHUA_HEADERS = {
    'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'accept-language': 'zh-CN,zh;q=0.9',
    'user-agent': DEFAULT_HEADERS['user-agent'],
    'referer': 'http://sc.news.cn/',
}

def build_url(keyword: str, pn: int = 0) -> str:
    base = 'https://www.baidu.com/s'
    params = {
        'rtt': '1',
        'bsst': '1',
        'cl': '2',
        'tn': 'news',
        'rsv_dl': 'ns_pc',
        'word': keyword,
        'pn': str(int(pn) if pn is not None else 0),
    }
    return f"{base}?{urllib.parse.urlencode(params)}"

def normalize_text(t: str) -> str:
    return re.sub(r"\s+", " ", t or '').strip()

def parse_items(html: str):
    soup = BeautifulSoup(html, 'html.parser')
    items = []
    containers = []
    containers += soup.select('#content_left .result, #content_left .c-container')
    containers += soup.select('div.result, div.news-card, div.news, div.c-container')
    if not containers:
        containers = soup.select('h3')
    for c in containers:
        a = c.find('a')
        if not a or not a.get('href'):
            continue
        title = normalize_text(a.get_text())
        url = a.get('href')
        source = ''
        source_el = c.select_one('.c-author, .source, .news-source')
        if source_el:
            source = normalize_text(source_el.get_text())
        abstract = ''
        cover_url = None
        img = c.find('img')
        if img:
            cover_url = img.get('src') or img.get('data-src')
        if title:
            if not source and url:
                try:
                    host = urllib.parse.urlparse(url).netloc
                    source = host
                except Exception:
                    source = ''
            items.append({
                'title': title,
                'abstract': abstract,
                'cover_url': cover_url,
                'origin_url': url,
                'source': source,
            })
    # 去重
    seen = set()
    deduped = []
    for it in items:
        if it['title'] in seen:
            continue
        seen.add(it['title'])
        deduped.append(it)
    if deduped:
        return deduped[:50]
    fallback = []
    for a in soup.select('a[href*="/link?url="]'):
        href = a.get('href')
        title = normalize_text(a.get_text())
        if not title or not href:
            continue
        fallback.append({
            'title': title,
            'abstract': '',
            'cover_url': None,
            'origin_url': href,
            'source': '',
        })
    if not fallback:
        # parse data-tools JSON attributes
        for tag in soup.find_all(attrs={'data-tools': True}):
            dt = tag.get('data-tools')
            if not dt:
                continue
            try:
                import json
                data = json.loads(dt)
                title = normalize_text(data.get('title',''))
                url = data.get('url')
                if title and url:
                    fallback.append({
                        'title': title,
                        'abstract': '',
                        'cover_url': None,
                        'origin_url': url,
                        'source': '',
                    })
            except Exception:
                continue
    # 去重 fallback
    s2 = set(); out = []
    for it in fallback:
        k = (it['title'], it['origin_url'])
        if k in s2: continue
        s2.add(k); out.append(it)
    return out[:50]

def fetch_meta(url):
    try:
        r = requests.get(url, headers=DEFAULT_HEADERS, timeout=6, allow_redirects=True)
        final_url = r.url
        soup = BeautifulSoup(r.content, 'html.parser')
        # title
        title = None
        t1 = soup.find('meta', attrs={'property': 'og:title'})
        t2 = soup.find('title')
        if t1 and t1.get('content'):
            title = normalize_text(t1.get('content'))
        elif t2:
            title = normalize_text(t2.get_text())
        # image
        img = None
        g1 = soup.find('meta', attrs={'property': 'og:image'})
        g2 = soup.find('meta', attrs={'name': 'og:image'})
        for g in [g1, g2]:
            if g and g.get('content'):
                img = g.get('content')
                break
        return final_url, title, img
    except Exception:
        return url, None, None

def enrich_items(items, limit: int = 50):
    enriched = []
    for i, it in enumerate(items):
        if i >= limit:
            enriched.append(it)
            continue
        need_img = not is_valid_str(it.get('cover_url'))
        if need_img:
            final, _title, img = fetch_meta(it.get('origin_url'))
            if img:
                it['cover_url'] = img
            it['origin_url'] = final
            if not is_valid_str(it.get('source')) and isinstance(final, str):
                try:
                    host = urllib.parse.urlparse(final).netloc
                    it['source'] = host
                except Exception:
                    pass
        enriched.append(it)
    return enriched

def is_valid_str(v):
    if not v:
        return False
    if isinstance(v, str) and not normalize_text(v):
        return False
    return True

def is_valid_url(u):
    return isinstance(u, str) and u.startswith('http')

def clean_items(items):
    cleaned = []
    for it in items:
        invalid = 0
        invalid += 0 if is_valid_str(it.get('title')) else 1
        invalid += 0 if is_valid_str(it.get('source')) else 1
        invalid += 0 if is_valid_url(it.get('origin_url')) else 1
        invalid += 0 if is_valid_str(it.get('cover_url')) else 1
        if invalid >= 3:
            continue
        cleaned.append(it)
    return cleaned

def fetch_detail_content(url: str, max_len: int = 5000) -> str:
    try:
        r = requests.get(url, headers=DEFAULT_HEADERS, timeout=10, allow_redirects=True)
        soup = BeautifulSoup(r.content, 'html.parser')
        content = []
        selectors = [
            'article', '.article', '#article', '.article-content', '.content', '#content', '.post', '.main-content'
        ]
        node = None
        for sel in selectors:
            node = soup.select_one(sel)
            if node:
                break
        if not node:
            node = soup
        for p in node.find_all(['p','div','span']):
            txt = normalize_text(p.get_text())
            if len(txt) >= 10:
                content.append(txt)
            if sum(len(t) for t in content) > max_len:
                break
        text = '\n'.join(content)
        return text[:max_len]
    except Exception:
        return ''

def crawl_news(keyword: str, pn: int = 0):
    headers = dict(DEFAULT_HEADERS)
    cookie = os.environ.get('BAIDU_COOKIE')
    if cookie:
        headers['cookie'] = cookie
    url = build_url(keyword, pn=pn)
    try:
        r = requests.get(url, headers=headers, timeout=10, allow_redirects=True)
        r.raise_for_status()
        return parse_items(r.text)
    except Exception:
        try:
            r = requests.get(url, timeout=10, allow_redirects=True)
            r.raise_for_status()
            return parse_items(r.text)
        except Exception:
            try:
                r = requests.get(url, headers={'user-agent': headers['user-agent']}, timeout=10, allow_redirects=True, verify=False)
                r.raise_for_status()
                return parse_items(r.text)
            except Exception:
                return []

def crawl_aggregate(keyword: str, start_pn: int = 0, pages: int = 1, step: int = 10, limit: int | None = None):
    pages = max(1, int(pages or 1))
    start_pn = int(start_pn or 0)
    step = int(step or 10)
    all_items = []
    for i in range(pages):
        pn = start_pn + i * step
        try:
            items = crawl_news(keyword, pn=pn)
            all_items.extend(items)
        except Exception:
            continue
    # 去重
    seen = set()
    deduped = []
    for it in all_items:
        key = (it.get('title'), it.get('origin_url'))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(it)
    enriched = enrich_items(deduped, limit=50)
    cleaned = clean_items(enriched)
    if limit:
        cleaned = cleaned[:int(limit)]
    return cleaned

def parse_xinhua(html: str):
    soup = BeautifulSoup(html, 'html.parser')
    items = []
    def norm(base, u):
        try:
            if not u:
                return None
            if u.startswith('//'):
                return 'https:' + u
            return urllib.parse.urljoin(base, u)
        except Exception:
            return u
    for a in soup.select('a[href]'):
        href = norm('http://sc.news.cn/', a.get('href'))
        if not href or href.startswith('javascript') or href.startswith('#'):
            continue
        try:
            host = urllib.parse.urlparse(href).netloc
            if 'news.cn' not in host:
                continue
        except Exception:
            continue
        title = normalize_text(a.get_text())
        if not title:
            continue
        cover_url = None
        p = a.parent
        if p:
            img = p.find('img')
            if img:
                cover_url = img.get('src') or img.get('data-src') or img.get('data-original') or img.get('data-ori')
                cover_url = norm(href, cover_url)
        try:
            source = urllib.parse.urlparse(href).netloc
        except Exception:
            source = 'sc.news.cn'
        items.append({
            'title': title,
            'abstract': '',
            'cover_url': cover_url,
            'origin_url': href,
            'source': source,
        })
    # 去重
    seen = set(); out = []
    for it in items:
        k = (it['title'], it['origin_url'])
        if k in seen: continue
        seen.add(k); out.append(it)
    return out[:50]

def crawl_xinhua(keyword: str | None = None, limit: int | None = 50):
    url = 'http://sc.news.cn/scyw.htm'
    try:
        r = requests.get(url, headers=XINHUA_HEADERS, timeout=10)
        r.raise_for_status()
        items = parse_xinhua(r.content)
        if keyword:
            kw = normalize_text(keyword)
            items = [it for it in items if kw and kw in it['title']]
        if limit:
            items = items[:int(limit)]
        return items
    except Exception:
        return []

bp = Blueprint('crawler', __name__, url_prefix='/api')

@bp.route('/crawl')
def crawl_api():
    if not session.get('user_id'):
        return jsonify({'error': 'unauthorized'}), 401
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify({'items': [], 'count': 0})
    try:
        pn = int(request.args.get('pn', '0') or 0)
        pages = int(request.args.get('pages', '1') or 1)
        limit = request.args.get('limit')
        limit = int(limit) if (limit and str(limit).isdigit()) else None
        items = crawl_aggregate(q, start_pn=pn, pages=pages, step=10, limit=limit)
        if not items:
            db = get_db()
            rows = db.execute('select title, cover_url, origin_url, source, deep_fetched from crawl_item where keyword like ? order by id desc limit ?', (f"%{q}%", 50)).fetchall()
            items = [{
                'title': r['title'],
                'abstract': '',
                'cover_url': r['cover_url'],
                'origin_url': r['origin_url'],
                'source': r['source'],
                'deep_fetched': r['deep_fetched'],
            } for r in rows]
        return jsonify({'items': items, 'count': len(items), 'pn': pn, 'pages': pages})
    except Exception as e:
        return jsonify({'items': [], 'count': 0, 'error': str(e)})

@bp.route('/crawl_xinhua')
def crawl_xinhua_api():
    if not session.get('user_id'):
        return jsonify({'error': 'unauthorized'}), 401
    q = request.args.get('q', '').strip()
    limit = request.args.get('limit')
    limit = int(limit) if (limit and str(limit).isdigit()) else 50
    items = crawl_xinhua(q, limit=limit)
    return jsonify({'items': items, 'count': len(items)})
