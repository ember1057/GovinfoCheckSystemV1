import unittest
from app import create_app

class CrawlXinhuaTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        # login
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)

    def test_xinhua_api(self):
        r = self.client.get('/api/crawl_xinhua?q=四川')
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertIn('items', data)
        if data['items']:
            it = data['items'][0]
            for k in ['title','abstract','cover_url','origin_url','source']:
                self.assertIn(k, it)

if __name__ == '__main__':
    unittest.main()

