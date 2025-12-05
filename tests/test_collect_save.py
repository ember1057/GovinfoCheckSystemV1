import unittest
from app import create_app
from app.db import get_db

class CollectSaveTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)

    def test_save_selected_items(self):
        payload = {
            'keyword': '测试',
            'items': [
                {'title':'T1','cover_url':'','origin_url':'http://example.com/a','source':'ex','abstract':''},
                {'title':'T2','cover_url':'','origin_url':'http://example.com/b','source':'ex','abstract':''},
            ]
        }
        r = self.client.post('/admin/collect/save', json=payload)
        self.assertEqual(r.status_code, 200)
        data = r.get_json(); self.assertTrue(data['saved'] >= 2)
        with self.app.app_context():
            db = get_db()
            rows = db.execute('select count(*) c from crawl_item where origin_url in (?, ?)', ('http://example.com/a','http://example.com/b')).fetchone()
            self.assertTrue(rows['c'] >= 2)
        # upsert update
        payload['items'][0]['title'] = 'T1-Updated'
        r2 = self.client.post('/admin/collect/save', json=payload)
        self.assertEqual(r2.status_code, 200)
        with self.app.app_context():
            db = get_db()
            row = db.execute('select title from crawl_item where origin_url=?', ('http://example.com/a',)).fetchone()
            self.assertEqual(row['title'], 'T1-Updated')

if __name__ == '__main__':
    unittest.main()
