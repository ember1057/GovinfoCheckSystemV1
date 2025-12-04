from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import Report
from app.extensions import db
from app.crawler.baidu_spider import BaiduSpider

crawler = Blueprint('crawler', __name__)

@crawler.route('/', methods=['GET', 'POST'])
@login_required
def index():
    results = []
    keyword = ''
    if request.method == 'POST':
        keyword = request.form.get('keyword')
        if keyword:
            spider = BaiduSpider()
            # 实际爬取
            try:
                results = spider.search(keyword)
                if not results:
                     flash('未搜索到相关数据，可能是网络原因或被反爬拦截', 'warning')
                else:
                     flash(f'成功抓取到 {len(results)} 条数据', 'success')
            except Exception as e:
                flash(f'抓取过程中发生错误: {str(e)}', 'danger')
        else:
            flash('请输入关键字', 'warning')
            
    return render_template('crawler/index.html', results=results, keyword=keyword)

@crawler.route('/save', methods=['POST'])
@login_required
def save():
    title = request.form.get('title')
    abstract = request.form.get('abstract')
    cover = request.form.get('cover')
    original_url = request.form.get('original_url')
    source = request.form.get('source')
    keyword = request.form.get('keyword')
    
    # 保存到 Report 模型
    report = Report(
        title=title,
        content=abstract, # 暂时将概要作为内容
        abstract=abstract,
        cover_url=cover,
        original_url=original_url,
        source=source,
        keyword=keyword,
        user=current_user
    )
    
    db.session.add(report)
    db.session.commit()
    
    return {'status': 'success', 'message': '数据已保存到报告库'}
