# Flask Demo App

一个基于 Flask 的 RESTful API 示例应用，使用 PostgreSQL 作为数据库。

## 功能

- 用户管理（创建、查询）
- 健康检查端点
- CORS 跨域支持

## 技术栈

- Python 3.10+
- Flask 3.0
- Flask-SQLAlchemy (ORM)
- Flask-CORS (跨域)
- PostgreSQL 15
- Gunicorn (生产服务器)

## 本地开发

```bash
# 安装依赖
pip install -r requirements.txt

# 启动开发服务器
python app.py
```

应用将在 http://localhost:5000 启动。

## API 端点

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | / | 首页信息 |
| GET | /health | 健康检查 |
| GET | /api/users | 获取用户列表 |
| POST | /api/users | 创建用户 |

## 生产部署

```bash
# 使用 Gunicorn 启动
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```
