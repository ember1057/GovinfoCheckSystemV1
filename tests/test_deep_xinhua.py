import unittest
from app import create_app
from app.db import get_db

XINHUA_URL = 'https://www.news.cn/20251123/bb4fd26ee24c4ec3a7c9056c91c2284d/c.html'

class DeepXinhuaTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        # 登录管理员
        self.client.post('/login', data={'username':'admin','password':'admin123'}, follow_redirects=True)
        with self.app.app_context():
            db = get_db()
            # 写入规则：匹配 news.cn，使用常见内容容器选择器
            headers_json = '{"user-agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0 Safari/537.36","accept":"text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8","accept-language":"zh-CN,zh;q=0.9","referer":"https://www.news.cn/","accept-encoding":"gzip, deflate"}'
            db.execute('insert or replace into crawl_rules(site, title_xpath, content_xpath, headers_json) values (?, ?, ?, ?)', (
                'news.cn', '//*[@class="title"]', '//*[contains(@class,"article")]', headers_json
            ))
            # 清理并插入测试条目
            db.execute('delete from crawl_details where item_id in (select id from crawl_item where origin_url=?)', (XINHUA_URL,))
            db.execute('delete from crawl_item where origin_url=?', (XINHUA_URL,))
            db.execute('insert into crawl_item(keyword, title, cover_url, origin_url, source, deep_fetched) values (?, ?, ?, ?, ?, ?)', (
                '新华社', '', '', XINHUA_URL, 'www.news.cn', 0
            ))
            db.commit()

    def test_deep_collect_with_rule(self):
        # 获取ID
        with self.app.app_context():
            db = get_db()
            row = db.execute('select id from crawl_item where origin_url=?', (XINHUA_URL,)).fetchone()
            self.assertIsNotNone(row)
            id_ = row['id']
        # 执行批量深度采集（单条）
        r = self.client.post('/admin/warehouse/deep_rule_batch', json={'ids':[id_]})
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertTrue(data['processed'] >= 1)
        # 需要成功存储
        self.assertTrue(data['results'][0].get('stored'), msg=str(data))
        # 列表应显示已采集状态
        rlist = self.client.get('/admin/warehouse/list')
        items = rlist.get_json()['items']
        item = [x for x in items if x['id']==id_][0]
        self.assertTrue(item['detail_count'] >= 1)
        # 预览接口应返回内容
        rprev = self.client.get(f'/admin/warehouse/detail?id={id_}')
        self.assertEqual(rprev.status_code, 200)
        prev = rprev.get_json()
        self.assertTrue(prev.get('has_detail'))
        self.assertTrue(len(prev.get('content','')) > 30)

if __name__ == '__main__':
    unittest.main()

