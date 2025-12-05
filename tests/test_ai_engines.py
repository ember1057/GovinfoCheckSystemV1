import unittest
from app import create_app
from app.db import get_db

class AiEnginesTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)
        with self.app.app_context():
            db = get_db()
            db.execute('delete from ai_engines where provider in (?, ?)', ('OpenAI', 'OpenAI-Updated'))
            db.commit()

    def test_crud(self):
        r1 = self.client.post('/admin/ai_engines/save', json={
            'provider': 'OpenAI',
            'api_url': 'https://api.openai.com/v1/chat/completions',
            'api_key': 'sk-test',
            'model_name': 'gpt-4'
        })
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.get_json().get('inserted'), 1)
        rlist = self.client.get('/admin/ai_engines/list')
        self.assertEqual(rlist.status_code, 200)
        items = rlist.get_json()['items']
        self.assertTrue(any(i['provider']=='OpenAI' for i in items))
        with self.app.app_context():
            db = get_db()
            row = db.execute('select id from ai_engines where provider=?', ('OpenAI',)).fetchone()
            rid = row['id']
        r2 = self.client.post('/admin/ai_engines/save', json={
            'id': rid,
            'provider': 'OpenAI-Updated',
            'api_url': 'https://api.openai.com/v1/chat/completions',
            'api_key': 'sk-test',
            'model_name': 'gpt-4o'
        })
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.get_json().get('updated'), 1)
        r3 = self.client.post('/admin/ai_engines/delete', json={'id': rid})
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(r3.get_json().get('deleted'), 1)

if __name__ == '__main__':
    unittest.main()

