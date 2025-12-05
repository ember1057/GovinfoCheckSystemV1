import unittest
from app import create_app

class CrawlTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    def login(self):
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)

    def test_api_structure(self):
        self.login()
        r = self.client.get('/api/crawl?q=西昌')
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertIn('items', data)
        self.assertIn('count', data)
        # 如果有数据，检查字段完整性
        if data['items']:
            it = data['items'][0]
            for k in ['title', 'abstract', 'cover_url', 'origin_url', 'source']:
                self.assertIn(k, it)

if __name__ == '__main__':
    unittest.main()
