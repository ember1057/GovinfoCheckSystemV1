import unittest
from app import create_app

class SmokeTest(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_index(self):
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)
        r = self.client.get('/')
        self.assertEqual(r.status_code, 200)
        self.assertIn('系统框架已启动'.encode('utf-8'), r.data)

if __name__ == '__main__':
    unittest.main()
