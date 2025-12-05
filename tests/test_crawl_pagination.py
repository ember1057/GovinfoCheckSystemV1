import unittest
from app import create_app

class CrawlPaginationTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)

    def test_api_pn_page_params(self):
        r1 = self.client.get('/api/crawl?q=成都&pages=1&pn=0')
        r2 = self.client.get('/api/crawl?q=成都&pages=1&pn=10')
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        d1 = r1.get_json(); d2 = r2.get_json()
        self.assertIn('count', d1); self.assertIn('items', d1)
        self.assertIn('count', d2); self.assertIn('items', d2)
        if d1['items']:
            self.assertIn('abstract', d1['items'][0])
            self.assertIn('cover_url', d1['items'][0])

    def test_api_pages_aggregate(self):
        r = self.client.get('/api/crawl?q=成都&pages=2&pn=0')
        self.assertEqual(r.status_code, 200)
        d = r.get_json()
        self.assertIn('items', d)
        self.assertIn('pages', d)
        self.assertEqual(d['pages'], 2)

if __name__ == '__main__':
    unittest.main()
