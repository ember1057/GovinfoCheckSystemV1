import unittest
from app import create_app
from app.db import get_db

class AutoBindRulesTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)
        with self.app.app_context():
            db = get_db()
            db.execute('delete from crawl_rules where site in (?, ?)', ('a.example.com', 'b.example.com'))
            db.execute('insert into crawl_rules(site, display_name, title_xpath, content_xpath, headers_json) values (?, ?, ?, ?, ?)', (
                'a.example.com', 'A站', '//*[@id="t"]', '//*[@class="c"]', '{}'
            ))
            db.execute('insert into crawl_rules(site, display_name, title_xpath, content_xpath, headers_json) values (?, ?, ?, ?, ?)', (
                'b.example.com', 'B站', '//*[@id="t2"]', '//*[@class="c2"]', '{}'
            ))
            url = 'http://a.example.com/?t=auto_bind_case'
            db.execute('delete from crawl_item where origin_url=?', (url,))
            db.execute('insert into crawl_item(keyword, title, cover_url, origin_url, source, deep_fetched) values (?, ?, ?, ?, ?, ?)', (
                '自动', 'AutoBind', '', url, 'A站', 0
            ))
            db.commit()

    def test_auto_bind(self):
        with self.app.app_context():
            db = get_db()
            item = db.execute('select id from crawl_item where source=? order by id desc', ('A站',)).fetchone()
            self.assertIsNotNone(item)
        r = self.client.post('/admin/warehouse/auto_bind', json={'ids':[item['id']]})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json().get('bound_items') >= 1)
        rlist = self.client.get('/admin/warehouse/list')
        items = rlist.get_json()['items']
        it = [x for x in items if x['id']==item['id']][0]
        self.assertTrue(it['bound_rule_count'] >= 1)
        self.assertIn('a.example.com', it['bound_sites'] or '')
        self.assertIn('A站', it['source_display'] or '')

if __name__ == '__main__':
    unittest.main()

