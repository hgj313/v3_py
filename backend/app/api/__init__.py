# -*- coding: utf-8 -*-
"""
API控制器层初始化
提供RESTful接口，保持与前端的兼容性
"""

from .optimization_controller import optimization_bp
from .steel_controller import steel_bp
from .remainder_controller import remainder_bp
from .constraint_controller import constraint_bp
from .file_controller import file_bp
from .export_controller import export_bp
from .health_controller import health_bp

# 导出所有蓝图
__all__ = [
    'optimization_bp',
    'steel_bp', 
    'remainder_bp',
    'constraint_bp',
    'file_bp',
    'export_bp',
    'health_bp'
]

# 注册所有蓝图的函数
def register_blueprints(app):
    """注册所有API蓝图"""
    app.register_blueprint(optimization_bp, url_prefix='/api/optimization')
    app.register_blueprint(steel_bp, url_prefix='/api/steel')
    app.register_blueprint(remainder_bp, url_prefix='/api/remainder')
    app.register_blueprint(constraint_bp, url_prefix='/api/constraint')
    app.register_blueprint(file_bp, url_prefix='/api/file')
    app.register_blueprint(export_bp, url_prefix='/api/export')
    app.register_blueprint(health_bp, url_prefix='/api/health')