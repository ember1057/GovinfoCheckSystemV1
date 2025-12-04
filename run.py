import os
from app import create_app, models
from app.extensions import db

config_name = os.getenv('FLASK_CONFIG') or 'default'
app = create_app(config_name)

@app.shell_context_processor
def make_shell_context():
    return dict(db=db, User=models.User)

if __name__ == '__main__':
    app.run()
