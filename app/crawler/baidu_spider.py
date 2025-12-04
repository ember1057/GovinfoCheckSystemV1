import requests
from bs4 import BeautifulSoup
from urllib.parse import quote
import time
import random
import json
import os

class BaiduSpider:
    def __init__(self):
        self.headers = {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            # 'Accept-Encoding': 'gzip, deflate, br, zstd', # 让 requests 自动处理编码
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
            'Cache-Control': 'max-age=0',
            'Connection': 'keep-alive',
            'Cookie': 'BAIDUID=8691FC1D2A4DC6E3053E26A293DBBF6A:FG=1; BDUSS=WplZ2FJMmpuZWlDRmFDeVl3VDB4YTlEaFpCYXlVSUVuZldKYS13Vnd3OHlEUnBvRVFBQUFBJCQAAAAAAAAAAAEAAAChDEyMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADKA8mcygPJnS; BDUSS_BFESS=WplZ2FJMmpuZWlDRmFDeVl3VDB4YTlEaFpCYXlVSUVuZldKYS13Vnd3OHlEUnBvRVFBQUFBJCQAAAAAAAAAAAEAAAChDEyMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADKA8mcygPJnS; BDSFRCVID=JeDOJeC62iXm7MJELI43-h22SmTIybjTH6_nlMklKYfm0_Xr-yWeEG0nHf8g0KuKQVqVogKKXgOTH9kF_2uxOjjg8UtVJeC6EG0Ptf8g0x5; H_BDCLCKID_SF=Jbu8oDK2tIP3f-KkM-uaD6J3jeT22-usWDTR2hcH0KLKjfnzjUckQfAPja-LaTDHLKjna4Tt2fb1Mx7khMcOhMP4bxFjyhvHH65U0l5Ttnr1eCnTDMRhyp_ZKJjyKMniyIv9-pPX2hQrh459XP68bTkA5bjZKxtq3mkjbPbDfn02JKKu-n5jHjjBjHDq3e; BIDUPSID=8691FC1D2A4DC6E3053E26A293DBBF6A; PSTM=1764752047; H_PS_PSSID=60271_63147_66097_66105_66211_66221_66167_66365_66277_66253_66393_66529_66593_66602_66611_66640_66654_66675_66668_66684_66716_66744_66625_66757_66773_66788_66791_66800_66803; BD_UPN=12314753; ab_sr=1.0.1_MjZiMjVhNDdiMWFiYTY3OTIxNjRkNWIzYjU2YjI0YmU3YzBmZTRjODA4ZmJkMjZlOTUxNmE1NTg3MmNkOTA5Yjk0YjIwODhkYjdjOTM3Y2RkMWNlODE5ZTMzZjY4NTBlYzRlMTJmMDZmYWQ4MzFlNjJmYTFiMWUyNzdlZTAwYzQ2MTdmY2RlMDk4ZGU3MzA2MTFmZWVlYzMxOWE2Yzk0Mg==; H_WISE_SIDS=60271_63147_66097_66105_66211_66221_66167_66365_66277_66253_66393_66529_66593_66602_66611_66640_66654_66675_66668_66684_66716_66744_66625_66757_66773_66788_66791_66800_66803; BDSFRCVID_BFESS=JeDOJeC62iXm7MJELI43-h22SmTIybjTH6_nlMklKYfm0_Xr-yWeEG0nHf8g0KuKQVqVogKKXgOTH9kF_2uxOjjg8UtVJeC6EG0Ptf8g0x5; H_BDCLCKID_SF_BFESS=Jbu8oDK2tIP3f-KkM-uaD6J3jeT22-usWDTR2hcH0KLKjfnzjUckQfAPja-LaTDHLKjna4Tt2fb1Mx7khMcOhMP4bxFjyhvHH65U0l5Ttnr1eCnTDMRhyp_ZKJjyKMniyIv9-pPX2hQrh459XP68bTkA5bjZKxtq3mkjbPbDfn02JKKu-n5jHjjBjHDq3e; BA_HECTOR=8k8k8l002h05ag0la4240k2la40k001kj1q9c25; BAIDUID_BFESS=8691FC1D2A4DC6E3053E26A293DBBF6A:FG=1; channel=bing; ZFY=xTzSLS2VKTg6f17qq8sMjSJ8JoQsrBz1738D5ltyf2s:C; COOKIE_SESSION=0_0_1_0_0_3_1_0_1_1_2_0_0_0_0_0_0_0_1764812907%7C1%230_0_1764813098%7C1%7C1; BDRCVFR[feWj1Vr5u3D]=-_EV5wtlMr0mh-8uz4WUvY; delPer=0; PSINO=6; BD_CK_SAM=1; sugstore=1; SMARTINPUT=%5Bobject%20Object%5D; H_PS_645EC=4867sjbOyDizJ56chKrayX9%2FU4%2F9%2BjvL2b%2Bi2IuU7BGzKxe2mLOBHo5XBIfxcanmNxIX',
            'Host': 'www.baidu.com',
            'Referer': 'https://www.bing.com/',
            'Sec-Ch-Ua': '"Chromium";v="142", "Microsoft Edge";v="142", "Not_A Brand";v="99"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'same-origin',
            'Sec-Fetch-User': '?1',
            'Upgrade-Insecure-Requests': '1',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0'
        }

    def search(self, keyword, max_pages=3):
        """
        搜索关键字
        :param keyword: 关键字
        :param max_pages: 爬取的最大页数，默认为3
        :return: 结果列表
        """
        all_results = []
        
        for page in range(max_pages):
            pn = page * 10
            url = f"https://www.baidu.com/s?wd={quote(keyword)}&pn={pn}&rsv_spt=1&rsv_iqid=0xedf947530000571b&issp=1&f=8&rsv_bp=1&rsv_idx=2&ie=utf-8&tn=baiduhome_pg&rsv_enter=1&rsv_dl=tb&rsv_sug3=13&rsv_sug1=2&rsv_sug7=100&rsv_btype=i&inputT=4415&rsv_sug4=4415"
            
            print(f"Crawling page {page+1} (pn={pn})...")
            try:
                response = requests.get(url, headers=self.headers, timeout=10)
                response.encoding = 'utf-8'
                
                if response.status_code == 200:
                    items = self.parse_html(response.text)
                    if not items:
                        print(f"Page {page+1} yielded no items.")
                        # 如果第一页就没数据，可能是反爬或真的没数据，停止
                        # 如果中间页没数据，也停止
                        break
                    
                    all_results.extend(items)
                    print(f"Page {page+1} found {len(items)} items.")
                    
                    # 随机延时，避免过快被封
                    time.sleep(random.uniform(0.5, 1.5))
                else:
                    print(f"Failed to retrieve data for page {page+1}. Status Code: {response.status_code}")
                    break
            except Exception as e:
                print(f"An error occurred on page {page+1}: {e}")
                break
        
        # 保存结果到文件
        self.save_to_file(all_results)
        
        return all_results

    def save_to_file(self, results):
        """
        将结果保存到 JSON 文件，每次覆盖
        """
        file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'crawler_results.json')
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=4)
            print(f"Results saved to {file_path}")
        except Exception as e:
            print(f"Failed to save results to file: {e}")

    def parse_html(self, html):
        soup = BeautifulSoup(html, 'html.parser')
        results = []
        
        # 尝试多种选择器
        # 1. 标准 PC 端搜索结果 (包括普通结果和部分卡片结果)
        items = soup.select('.result.c-container')
        
        # 2. 如果标准选择器结果较少，尝试补充其他类型的容器
        if len(items) < 5:
             # 尝试获取资讯类、视频类等其他结构
             more_items = soup.select('.result-op.c-container')
             items.extend(more_items)
        
        if not items:
             # 3. 最后尝试最宽松的选择器（可能会包含一些非标准结果）
             items = soup.select('.c-container')
        
        if not items:
            print(f"Warning: No items found. HTML preview: {html[:200]}...")

        for item in items:
            try:
                # 标题
                title_elem = item.select_one('h3.t a') or item.select_one('h3 a')
                if not title_elem:
                    continue
                    
                title = title_elem.get_text(strip=True)
                original_url = title_elem.get('href', '#')
                
                # 概要
                abstract_elem = item.select_one('.c-abstract') or \
                                item.select_one('.content-right_8Zs40') or \
                                item.select_one('.c-span18')
                abstract = abstract_elem.get_text(strip=True) if abstract_elem else "暂无概要"
                
                # 封面 (尝试获取左侧图片)
                img_elem = item.select_one('.c-img') or item.select_one('img')
                cover = img_elem.get('src', '') if img_elem else ""
                
                # 来源
                source_elem = item.select_one('.c-color-gray') or \
                              item.select_one('.source_1Vdff') or \
                              item.select_one('.c-showurl')
                source = source_elem.get_text(strip=True) if source_elem else "百度搜索"

                results.append({
                    'title': title,
                    'abstract': abstract,
                    'cover': cover,
                    'original_url': original_url,
                    'source': source
                })
            except Exception as e:
                print(f"Error parsing item: {e}")
                continue
                
        return results

if __name__ == "__main__":
    spider = BaiduSpider()
    results = spider.search("可替换的关键字")
    print(f"Found {len(results)} results.")
    for res in results:
        print(res)
