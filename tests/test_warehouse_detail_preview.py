import unittest
from app import create_app
from app.db import get_db

class WarehouseDetailPreviewTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)
        with self.app.app_context():
            db = get_db()
            url = 'http://example.com/?t=preview_case'
            db.execute('delete from crawl_details where item_id in (select id from crawl_item where origin_url=?)', (url,))
            db.execute('delete from crawl_item where origin_url=?', (url,))
            db.execute('insert into crawl_item(keyword, title, cover_url, origin_url, source, deep_fetched) values (?, ?, ?, ?, ?, ?)', (
                '预览', 'Preview Title', '', url, 'example.com', 1
            ))
            row = db.execute('select id from crawl_item where origin_url=?', (url,)).fetchone()
            db.execute('insert into crawl_details(item_id, final_url, content_excerpt, detail_title) values (?, ?, ?, ?)', (
                row['id'], url, 'This is content body for preview.', 'Detail Title'
            ))
            db.commit()

    def test_preview_detail(self):
        with self.app.app_context():
            db = get_db()
            row = db.execute('select id from crawl_item where source=? order by id desc', ('example.com',)).fetchone()
            id_ = row['id']
        r = self.client.get(f'/admin/warehouse/detail?id={id_}')
        self.assertEqual(r.status_code, 200)
        d = r.get_json()
        self.assertEqual(d['title'], 'Detail Title')
        self.assertIn('content', d)
        self.assertIn('This is content body', d['content'])

if __name__ == '__main__':
    unittest.main()
