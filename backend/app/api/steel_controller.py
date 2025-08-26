# -*- coding: utf-8 -*-
"""
钢材管理API控制器 - 兼容性包装器

注意：此文件已重构为模块化结构，所有功能已迁移到以下子模块：
- app.api.controllers.design_steel_controller: 设计钢材控制器
- app.api.controllers.module_steel_controller: 模块钢材控制器  
- app.api.controllers.steel_business_controller: 钢材业务控制器
- app.api.controllers.steel_schemas: 数据验证模式

为保持向后兼容性，此文件导入并重新导出新的模块化组件。
"""

from flask import Blueprint
from app.api.controllers import (
    create_design_steel_blueprint,
    create_module_steel_blueprint, 
    create_steel_business_blueprint
)
from app.api.controllers.design_steel_controller import create_upload_design_steel_blueprint

# 创建主蓝图
steel_bp = Blueprint('steel', __name__, url_prefix='/api')

# 注册子蓝图
def register_steel_blueprints(app):
    """注册所有钢材相关的蓝图"""
    app.register_blueprint(create_design_steel_blueprint())
    app.register_blueprint(create_module_steel_blueprint())
    app.register_blueprint(create_steel_business_blueprint())
    app.register_blueprint(create_upload_design_steel_blueprint())
    
    # 注册主蓝图（保持兼容性）
    app.register_blueprint(steel_bp)


# 为保持向后兼容性，导入原有的数据模式和路由函数
from app.api.controllers.steel_schemas import (
    DesignSteelSchema,
    ModuleSteelSchema,
    SteelQuerySchema,
    ReserveSchema,
    BatchOperationSchema
)

# 导入路由函数（如果需要直接访问）
from app.api.controllers.design_steel_controller import (
    create_design_steel,
    get_design_steel,
    list_design_steels,
    update_design_steel,
    delete_design_steel,
    batch_create_design_steels
)

from app.api.controllers.module_steel_controller import (
    create_module_steel,
    get_module_steel,
    list_module_steels,
    update_module_steel,
    delete_module_steel,
    batch_create_module_steels,
    reserve_module_steel,
    release_module_steel
)

from app.api.controllers.steel_business_controller import (
    get_inventory_summary,
    find_matching_steels,
    get_optimization_recommendations,
    batch_operation
)

# 兼容性路由（如果需要在主蓝图上注册路由）
@steel_bp.route('/health', methods=['GET'])
def health_check():
    """健康检查接口"""
    return {'status': 'ok', 'message': '钢材管理服务运行正常'}