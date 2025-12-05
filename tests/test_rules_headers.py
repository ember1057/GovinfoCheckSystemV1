import unittest
from app import create_app

RAW = '''accept
text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7
accept-encoding
gzip, deflate, br, zstd
accept-language
zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6
cache-control
max-age=0
connection
keep-alive
host
www.news.cn
referer
http://127.0.0.1:5000/
sec-ch-ua
"Chromium";v="142", "Microsoft Edge";v="142", "Not_A Brand";v="99"
sec-ch-ua-mobile
?0
sec-ch-ua-platform
"Windows"
sec-fetch-dest
document
sec-fetch-mode
navigate
sec-fetch-site
cross-site
sec-fetch-user
?1
upgrade-insecure-requests
1
user-agent
Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0
'''

class RulesHeadersTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)

    def test_normalize_headers(self):
        r = self.client.post('/admin/rules/normalize', json={'text': RAW})
        self.assertEqual(r.status_code, 200)
        js = r.get_json()['headers_json']
        self.assertIn('accept', js)
        self.assertIn('user-agent', js)
        self.assertIn('accept-encoding', js)
        self.assertIn('gzip, deflate', js)

    def test_update_rule_using_raw(self):
        r1 = self.client.post('/admin/rules/save', json={'site':'news.cn', 'title_xpath':'//h1', 'content_xpath':'//article', 'headers_json':'{}'})
        self.assertEqual(r1.status_code, 200)
        r2 = self.client.get('/admin/rules/list')
        rid = r2.get_json()['items'][0]['id']
        r3 = self.client.post('/admin/rules/save', json={'id': rid, 'site':'news.cn', 'title_xpath':'//h1', 'content_xpath':'//article', 'headers_raw': RAW})
        self.assertEqual(r3.status_code, 200)
        r4 = self.client.get('/admin/rules/list')
        item = [x for x in r4.get_json()['items'] if x['id']==rid][0]
        self.assertIn('gzip, deflate', item['headers_json'])

if __name__ == '__main__':
    unittest.main()
