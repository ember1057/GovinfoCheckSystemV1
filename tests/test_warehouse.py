import unittest
from app import create_app
from app.db import get_db

class WarehouseTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)
        with self.app.app_context():
            db = get_db()
            db.execute('insert or ignore into crawl_item(keyword,title,cover_url,origin_url,source,abstract,deep_fetched) values (?,?,?,?,?,?,?)', (
                '测试','测试标题','','https://example.com/x','example.com','',0
            ))
            db.commit()

    def test_list_update_delete(self):
        r = self.client.get('/admin/warehouse/list')
        self.assertEqual(r.status_code, 200)
        data = r.get_json(); self.assertIn('items', data)
        self.assertTrue(len(data['items']) >= 1)
        item_id = data['items'][0]['id']
        # update
        r2 = self.client.post('/admin/warehouse/update', json={'id': item_id, 'title':'新标题', 'source':'example.com'})
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.get_json().get('updated'), 1)
        # delete
        r3 = self.client.post('/admin/warehouse/delete', json={'id': item_id})
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(r3.get_json().get('deleted'), 1)

if __name__ == '__main__':
    unittest.main()

