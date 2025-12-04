from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from functools import wraps
from app.models import User, Role, SystemSetting
from app.extensions import db

admin = Blueprint('admin', __name__)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('您没有权限访问此页面', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

@admin.route('/users')
@login_required
@admin_required
def users():
    users = User.query.all()
    roles = Role.query.all()
    return render_template('admin/users.html', users=users, roles=roles)

@admin.route('/users/add', methods=['POST'])
@login_required
@admin_required
def add_user():
    username = request.form.get('username')
    password = request.form.get('password')
    role_id = request.form.get('role_id')
    
    if User.query.filter_by(username=username).first():
        flash('用户名已存在', 'danger')
        return redirect(url_for('admin.users'))
        
    user = User(username=username, role_id=role_id)
    user.password = password
    db.session.add(user)
    db.session.commit()
    flash('用户添加成功', 'success')
    return redirect(url_for('admin.users'))

@admin.route('/users/delete/<int:user_id>')
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user == current_user:
        flash('不能删除自己', 'danger')
        return redirect(url_for('admin.users'))
        
    db.session.delete(user)
    db.session.commit()
    flash('用户删除成功', 'success')
    return redirect(url_for('admin.users'))

@admin.route('/settings', methods=['GET', 'POST'])
@login_required
@admin_required
def settings():
    if request.method == 'POST':
        app_name = request.form.get('app_name')
        app_logo = request.form.get('app_logo')
        
        setting_name = SystemSetting.query.filter_by(key='app_name').first()
        if not setting_name:
            setting_name = SystemSetting(key='app_name')
            db.session.add(setting_name)
        setting_name.value = app_name
        
        setting_logo = SystemSetting.query.filter_by(key='app_logo').first()
        if not setting_logo:
            setting_logo = SystemSetting(key='app_logo')
            db.session.add(setting_logo)
        setting_logo.value = app_logo
        
        db.session.commit()
        flash('设置已保存', 'success')
        
    settings = {s.key: s.value for s in SystemSetting.query.all()}
    return render_template('admin/settings.html', settings=settings)

@admin.route('/roles')
@login_required
@admin_required
def roles():
    roles = Role.query.all()
    return render_template('admin/roles.html', roles=roles)

@admin.route('/roles/add', methods=['POST'])
@login_required
@admin_required
def add_role():
    name = request.form.get('name')
    if Role.query.filter_by(name=name).first():
        flash('角色名已存在', 'danger')
    else:
        role = Role(name=name)
        db.session.add(role)
        db.session.commit()
        flash('角色添加成功', 'success')
    return redirect(url_for('admin.roles'))

@admin.route('/roles/delete/<int:role_id>')
@login_required
@admin_required
def delete_role(role_id):
    role = Role.query.get_or_404(role_id)
    if role.default or role.name == 'Administrator':
         flash('无法删除系统默认角色', 'danger')
    elif role.users.count() > 0:
         flash('该角色下还有用户，无法删除', 'danger')
    else:
        db.session.delete(role)
        db.session.commit()
        flash('角色删除成功', 'success')
    return redirect(url_for('admin.roles'))
