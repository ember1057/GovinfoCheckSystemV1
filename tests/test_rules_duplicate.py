import unittest
from app import create_app
from app.db import get_db

class RulesDuplicateTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)
        with self.app.app_context():
            db = get_db()
            db.execute('delete from crawl_rules where site in (?, ?)', ('dup.example.com', 'dup.example.com.copy'))
            db.execute('insert into crawl_rules(site, title_xpath, content_xpath, headers_json) values (?, ?, ?, ?)', (
                'dup.example.com', '//*[@id="t"]', '//*[@class="c"]', '{"user-agent":"UA"}'
            ))
            db.commit()

    def test_duplicate_rule(self):
        with self.app.app_context():
            db = get_db()
            r = db.execute('select id from crawl_rules where site=?', ('dup.example.com',)).fetchone()
            rid = r['id']
        r2 = self.client.post('/admin/rules/duplicate', json={'id': rid, 'site': 'dup.example.com.copy'})
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.get_json().get('inserted'), 1)
        with self.app.app_context():
            db = get_db()
            a = db.execute('select site, title_xpath, content_xpath, headers_json from crawl_rules where site=?', ('dup.example.com',)).fetchone()
            b = db.execute('select site, title_xpath, content_xpath, headers_json from crawl_rules where site=?', ('dup.example.com.copy',)).fetchone()
            self.assertEqual(a['title_xpath'], b['title_xpath'])
            self.assertEqual(a['content_xpath'], b['content_xpath'])
            self.assertEqual(a['headers_json'], b['headers_json'])

if __name__ == '__main__':
    unittest.main()

