import unittest
from app import create_app
from app.db import get_db

class WarehouseDeepRuleTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)
        with self.app.app_context():
            db = get_db()
            db.execute('insert or replace into crawl_rules(site, title_xpath, content_xpath, headers_json) values (?, ?, ?, ?)', (
                'example.com', '', '', '{}'
            ))
            url = 'http://example.com/?t=deep_rule_case'
            db.execute('delete from crawl_details where item_id in (select id from crawl_item where origin_url=?)', (url,))
            db.execute('delete from crawl_item where origin_url=?', (url,))
            db.execute('insert into crawl_item(keyword, title, cover_url, origin_url, source, deep_fetched) values (?, ?, ?, ?, ?, ?)', (
                '示例', 'Example Domain', '', url, 'example.com', 0
            ))
            db.commit()

    def test_deep_rule_batch(self):
        with self.app.app_context():
            db = get_db()
            row = db.execute('select id from crawl_item where origin_url like ?', ('http://example.com/?t=deep_rule_case',)).fetchone()
            id_ = row['id']
        r = self.client.post('/admin/warehouse/deep_rule_batch', json={'ids':[id_]})
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertTrue(data['processed'] >= 1)
        # check list reflects has detail when stored
        rlist = self.client.get('/admin/warehouse/list')
        items = rlist.get_json()['items']
        item = [x for x in items if x['id']==id_][0]
        stored = data['results'][0].get('stored')
        if stored:
            self.assertTrue(item['detail_count'] >= 1)
        else:
            self.assertEqual(item['detail_count'], 0)
            # deep_fetched should remain 0 when nothing stored
            self.assertEqual(item['deep_fetched'], 0)
        with self.app.app_context():
            db = get_db()
            row2 = db.execute('select deep_fetched from crawl_item where id=?', (id_,)).fetchone()
            det = db.execute('select content_excerpt from crawl_details where item_id=? order by id desc', (id_,)).fetchone()
            if stored:
                self.assertEqual(row2['deep_fetched'], 1)
                self.assertTrue(det is not None)
            else:
                self.assertEqual(row2['deep_fetched'], 0)
                self.assertTrue(det is None)

if __name__ == '__main__':
    unittest.main()
