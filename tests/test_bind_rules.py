import unittest
from app import create_app
from app.db import get_db

class BindRulesTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)
        with self.app.app_context():
            db = get_db()
            db.execute('insert or replace into crawl_rules(site, title_xpath, content_xpath, headers_json) values (?, ?, ?, ?)', (
                'a.example.com', '//*[@id="t"]', '//*[@class="c"]', '{}'
            ))
            db.execute('insert or replace into crawl_rules(site, title_xpath, content_xpath, headers_json) values (?, ?, ?, ?)', (
                'b.example.com', '//*[@id="t2"]', '//*[@class="c2"]', '{}'
            ))
            db.execute('delete from crawl_item where origin_url=?', ('http://example.com/?t=bind_case',))
            db.execute('insert into crawl_item(keyword, title, cover_url, origin_url, source, deep_fetched) values (?, ?, ?, ?, ?, ?)', (
                '绑定', 'BindCase', '', 'http://example.com/?t=bind_case', 'a.example.com', 0
            ))
            db.commit()

    def test_bind_and_list(self):
        with self.app.app_context():
            db = get_db()
            item = db.execute('select id from crawl_item where origin_url=?', ('http://example.com/?t=bind_case',)).fetchone()
            rid_a = db.execute('select id from crawl_rules where site=?', ('a.example.com',)).fetchone()['id']
            rid_b = db.execute('select id from crawl_rules where site=?', ('b.example.com',)).fetchone()['id']
        r = self.client.post('/admin/warehouse/bind_rules', json={'id': item['id'], 'rule_ids':[rid_a, rid_b]})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json().get('bound'), 1)
        rlist = self.client.get('/admin/warehouse/list')
        items = rlist.get_json()['items']
        it = [x for x in items if x['id']==item['id']][0]
        self.assertTrue(it['bound_rule_count'] >= 2)
        self.assertIn('a.example.com', it['bound_sites'] or '')
        self.assertIn('b.example.com', it['bound_sites'] or '')

if __name__ == '__main__':
    unittest.main()

