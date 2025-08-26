# -*- coding: utf-8 -*-
"""
钢材采购优化系统 Flask 重构版本
应用工厂模式初始化
"""

from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_marshmallow import Marshmallow
from flask_restful import Api
from flask_jwt_extended import JWTManager
from celery import Celery

from app.config import Config

# 全局扩展实例
db = SQLAlchemy()
migrate = Migrate()
ma = Marshmallow()
jwt = JWTManager()
celery = Celery(__name__, broker=Config.CELERY_BROKER_URL)


def create_app(config_class=Config):
    """应用工厂函数"""
    app = Flask(__name__)
    
    # 支持字典配置或配置类
    if isinstance(config_class, dict):
        app.config.update(config_class)
    else:
        app.config.from_object(config_class)
    
    # 初始化扩展
    db.init_app(app)
    migrate.init_app(app, db)
    ma.init_app(app)
    jwt.init_app(app)
    
    # 配置CORS
    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000", "https://*.netlify.app"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    # 配置Celery
    celery.conf.update(app.config)
    
    # 导入所有模型以确保SQLAlchemy能够识别它们
    from app.models import (
        DesignSteel, ModuleSteel, Remainder, OptimizationTask,
        OptimizationResult, OptimizationSolution, OptimizationConstraints,
        User, FileRecord, Constraint, SystemMetric, AlertRecord
    )
    
    # 注册蓝图
    from app.api.v1 import register_blueprints
    register_blueprints(app)
    
    # 注册错误处理器
    from app.utils.exceptions import register_error_handlers
    register_error_handlers(app)
    
    # 根路径路由
    @app.route('/')
    def index():
        return {
            'success': True,
            'message': '欢迎使用钢材采购优化系统 Flask V3.0',
            'version': '3.0.0-flask',
            'api_endpoints': {
                'health': '/api/health',
                'api_v1': '/api/v1',
                'steel': '/api/v1/steel',
                'optimization': '/api/v1/optimization',
                'files': '/api/v1/files'
            },
            'documentation': 'API文档请访问相应的端点'
        }
    
    # 健康检查端点
    @app.route('/api/health')
    def health_check():
        return {
            'success': True,
            'message': '钢材采购优化系统 Flask V3.0 运行正常',
            'version': '3.0.0-flask',
            'status': 'healthy'
        }
    
    # 兼容性路由：将 /api/optimize 重定向到正确的优化端点
    @app.route('/api/optimize', methods=['POST'])
    def optimize_compatibility():
        """兼容性路由：处理前端的 /api/optimize 请求"""
        from flask import request, make_response
        import requests
        import json
        
        # 转发请求到实际的优化端点
        try:
            response = requests.post(
                'http://localhost:5099/api/v1/tasks',
                json=request.get_json(),
                headers={'Content-Type': 'application/json'}
            )
            
            # 创建响应对象
            flask_response = make_response(response.content)
            flask_response.status_code = response.status_code
            flask_response.headers['Content-Type'] = 'application/json'
            
            return flask_response
        except Exception as e:
            from app.utils.response import error_response
            return error_response('请求转发失败', 500)
    
    return app


def make_celery(app):
    """创建Celery实例"""
    celery = Celery(
        app.import_name,
        backend=app.config['CELERY_RESULT_BACKEND'],
        broker=app.config['CELERY_BROKER_URL']
    )
    celery.conf.update(app.config)
    
    class ContextTask(celery.Task):
        """使任务在应用上下文中运行"""
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    
    celery.Task = ContextTask
    return celery