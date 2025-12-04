from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import Report
from app.extensions import db

report = Blueprint('report', __name__)

@report.route('/dashboard')
@login_required
def dashboard():
    # 模拟数据用于图表展示
    return render_template('report/dashboard.html')

@report.route('/list')
@login_required
def list():
    reports = Report.query.order_by(Report.created_at.desc()).all()
    return render_template('report/list.html', reports=reports)

@report.route('/detail/<int:report_id>')
@login_required
def detail(report_id):
    report = Report.query.get_or_404(report_id)
    return render_template('report/detail.html', report=report)

@report.route('/add', methods=['POST'])
@login_required
def add_report():
    title = request.form.get('title')
    content = request.form.get('content')
    
    if not title or not content:
        flash('标题和内容不能为空', 'danger')
    else:
        report = Report(title=title, content=content, user=current_user)
        db.session.add(report)
        db.session.commit()
        flash('报告生成成功', 'success')
        
    return redirect(url_for('report.list'))

@report.route('/delete/<int:report_id>')
@login_required
def delete_report(report_id):
    report = Report.query.get_or_404(report_id)
    # 只有管理员或报告作者可以删除
    if not current_user.is_admin() and report.user_id != current_user.id:
        flash('您没有权限删除此报告', 'danger')
    else:
        db.session.delete(report)
        db.session.commit()
        flash('报告删除成功', 'success')
    return redirect(url_for('report.list'))
