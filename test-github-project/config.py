"""应用配置。"""
import os


class Config:
    """基础配置。"""
    DEBUG = False
    TESTING = False
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/myapp'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key')


class DevelopmentConfig(Config):
    """开发环境配置。"""
    DEBUG = True


class ProductionConfig(Config):
    """生产环境配置。"""
    DEBUG = False


class TestingConfig(Config):
    """测试环境配置。"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig,
}
