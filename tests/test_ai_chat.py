import unittest
from app import create_app
from app.db import get_db

class AiChatTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)
        with self.app.app_context():
            db = get_db()
            db.execute('delete from ai_engines where provider=?', ('Mock',))
            db.execute('insert into ai_engines(provider, api_url, api_key, model_name) values (?, ?, ?, ?)', (
                'Mock', 'mock://echo', 'sk-test', 'mock-model'
            ))
            db.commit()

    def test_chat_echo(self):
        with self.app.app_context():
            db = get_db()
            row = db.execute('select id from ai_engines where provider=?', ('Mock',)).fetchone()
            id_ = row['id']
        payload = {'id': id_, 'messages': [{'role':'system','content':'You are assistant.'}, {'role':'user','content':'你好，测试聊天'}]}
        r = self.client.post('/admin/ai_engines/chat', json=payload)
        self.assertEqual(r.status_code, 200)
        d = r.get_json()
        self.assertIn('echo:', d.get('reply',''))

if __name__ == '__main__':
    unittest.main()

