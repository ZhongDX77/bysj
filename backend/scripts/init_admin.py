"""初始化管理员账号脚本。

用法：
    cd backend
    python scripts/init_admin.py <username> <password> [email]
    示例：python scripts/init_admin.py admin admin123
"""
import sys
import os

# 将 backend 目录加入路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from app.models.user import User
from app.core.security import hash_password


def main():
    if len(sys.argv) < 3:
        print("用法: python scripts/init_admin.py <username> <password> [email]")
        sys.exit(1)
    username = sys.argv[1]
    password = sys.argv[2]
    email = sys.argv[3] if len(sys.argv) > 3 else None

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.username == username).first()
        if existing:
            existing.password_hash = hash_password(password)
            existing.role = "admin"
            existing.is_active = True
            if email:
                existing.email = email
            db.commit()
            print(f"已重置管理员 [{username}] 的密码并设为 admin 角色")
        else:
            user = User(
                username=username,
                password_hash=hash_password(password),
                email=email,
                role="admin",
                is_active=True,
            )
            db.add(user)
            db.commit()
            print(f"管理员 [{username}] 创建成功，角色: admin")
    finally:
        db.close()


if __name__ == "__main__":
    main()
