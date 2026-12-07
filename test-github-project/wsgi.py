"""WSGI 入口，用于 Gunicorn 部署。"""
from app import app, db

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run()
