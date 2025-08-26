# -*- coding: utf-8 -*-
"""
API v1 蓝图
提供RESTful API接口
"""

from flask import Blueprint

# 创建蓝图
bp = Blueprint('api_v1', __name__)

# 导入各个控制器的蓝图
from app.api.steel_controller import steel_bp
from app.api.v1.steel_controller import steel_bp as steel_v1_bp
from app.api.optimization_controller import optimization_bp
from app.api.constraint_controller import constraint_bp
from app.api.remainder_controller import remainder_bp
from app.api.file_controller import file_bp
from app.api.export_controller import export_bp
from app.api.health_controller import health_bp
from app.api.auth_controller import auth_bp

# 导入钢材蓝图注册函数
from app.api.steel_controller import register_steel_blueprints

# 注册子蓝图到主蓝图
def register_blueprints(app):
    """注册所有API蓝图"""
    # 注册钢材相关的蓝图（包含/api/design-steels等路由）
    register_steel_blueprints(app)
    
    # 注册各个功能模块的蓝图
    app.register_blueprint(steel_v1_bp, url_prefix='/api/v1')
    app.register_blueprint(optimization_bp, url_prefix='/api/v1')
    app.register_blueprint(constraint_bp, url_prefix='/api/v1')
    app.register_blueprint(remainder_bp, url_prefix='/api/v1')
    app.register_blueprint(file_bp, url_prefix='/api/v1')
    app.register_blueprint(export_bp, url_prefix='/api/v1')
    app.register_blueprint(health_bp, url_prefix='/api/v1')
    app.register_blueprint(auth_bp, url_prefix='/api')
    
    # 注册主蓝图
    app.register_blueprint(bp)