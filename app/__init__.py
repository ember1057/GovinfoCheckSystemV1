from flask import Flask
from config.settings import config
from app.extensions import db, migrate, login_manager

def create_app(config_name='default'):
    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    app.config.from_object(config[config_name])

    # 初始化扩展
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    # 注册蓝图
    from app.main import main as main_blueprint
    app.register_blueprint(main_blueprint)
    
    from app.auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint, url_prefix='/auth')
    
    from app.admin import admin as admin_blueprint
    app.register_blueprint(admin_blueprint, url_prefix='/admin')

    from app.report import report as report_blueprint
    app.register_blueprint(report_blueprint, url_prefix='/report')
    
    from app.crawler import crawler as crawler_blueprint
    app.register_blueprint(crawler_blueprint, url_prefix='/crawler')

    from app.commands import register_commands
    register_commands(app)

    return app
