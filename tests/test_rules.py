import unittest
from app import create_app
from app.db import get_db

class RulesTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)

    def test_rules_crud(self):
        r1 = self.client.post('/admin/rules/save', json={
            'site': 'news.cn',
            'title_xpath': '//h1',
            'content_xpath': '//article',
            'headers_json': '{"User-Agent":"TestAgent"}'
        })
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.get_json().get('inserted'), 1)
        r2 = self.client.get('/admin/rules/list')
        self.assertEqual(r2.status_code, 200)
        data = r2.get_json()
        self.assertTrue(len(data['items']) >= 1)
        rid = data['items'][0]['id']
        r3 = self.client.post('/admin/rules/save', json={
            'id': rid,
            'site': 'news.cn',
            'title_xpath': '//h1',
            'content_xpath': '//div[@class="content"]',
            'headers_json': '{"User-Agent":"TestAgent2"}'
        })
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(r3.get_json().get('updated'), 1)
        r4 = self.client.post('/admin/rules/delete', json={'id': rid})
        self.assertEqual(r4.status_code, 200)
        self.assertEqual(r4.get_json().get('deleted'), 1)

if __name__ == '__main__':
    unittest.main()

