import unittest
from app.crawler import clean_items

class CrawlCleanTest(unittest.TestCase):
    def test_dirty_filtered(self):
        items = [
            {'title':'A','abstract':'','cover_url':None,'origin_url':'http://x','source':''},
            {'title':'','abstract':'','cover_url':None,'origin_url':'','source':''},
            {'title':'B','abstract':'s','cover_url':'','origin_url':'http://y','source':'src'},
        ]
        res = clean_items(items)
        self.assertEqual(len(res), 2)
        titles = {it['title'] for it in res}
        self.assertTrue({'A','B'}.issubset(titles))

if __name__ == '__main__':
    unittest.main()
