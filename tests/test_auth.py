import unittest
from app import create_app

class AuthTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    def test_redirect_to_login(self):
        r = self.client.get('/')
        self.assertEqual(r.status_code, 302)
        self.assertIn('/login', r.headers['Location'])

    def test_login_success(self):
        r = self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn('系统框架已启动'.encode('utf-8'), r.data)

    def test_logout(self):
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)
        r = self.client.get('/logout', follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn('账户登录'.encode('utf-8'), r.data)

if __name__ == '__main__':
    unittest.main()

