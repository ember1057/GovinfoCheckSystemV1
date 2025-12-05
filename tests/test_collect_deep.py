import unittest
from app import create_app
from app.db import get_db

class CollectDeepTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)

    def test_deep_on_unsaved(self):
        r = self.client.post('/admin/collect/deep', json={'origin_url':'https://www.example.com/', 'keyword':'测试'})
        self.assertEqual(r.status_code, 200)
        d = r.get_json()
        self.assertIn('final_url', d)
        with self.app.app_context():
            db = get_db()
            row = db.execute('select keyword, title, cover_url, source, deep_fetched from crawl_item where origin_url=?', (d['final_url'],)).fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(row['deep_fetched'], 1)
            self.assertEqual(row['keyword'], '测试')
            self.assertTrue(row['title'] is not None)
            self.assertTrue((row['source'] or '') != '')

if __name__ == '__main__':
    unittest.main()
