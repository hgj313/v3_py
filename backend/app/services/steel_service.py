# -*- coding: utf-8 -*-
"""
钢材服务模块

提供钢材相关的业务逻辑处理，包括：
- 设计钢材管理
- 模块钢材管理
- 钢材库存管理
- 钢材匹配和推荐

重构后的模块化结构，功能分布在以下子模块中：
- design_steel: 设计钢材管理
- module_steel: 模块钢材管理
- inventory: 库存管理
- matching: 钢材匹配
- validation: 数据验证
- utils: 工具函数
"""

# 导入子模块
from .steel.design_steel import DesignSteelService
from .steel.module_steel import ModuleSteelService
from .steel.inventory import SteelInventoryService
from .steel.matching import SteelMatchingService
from .steel.validation import SteelValidationService
from .steel.utils import SteelUtils
from .steel import SteelService

# 为了向后兼容，保持原有的函数接口
# 创建服务实例
_design_steel_service = DesignSteelService()
_module_steel_service = ModuleSteelService()
_inventory_service = SteelInventoryService()
_matching_service = SteelMatchingService()
_validation_service = SteelValidationService()
_steel_service = SteelService()


# 向后兼容的函数接口
def create_design_steel(steel_data):
    """创建设计钢材"""
    return _design_steel_service.create(steel_data)

def create_module_steel(steel_data):
    """创建模块钢材"""
    return _module_steel_service.create(steel_data)

def batch_create_design_steels(steels_data):
    """批量创建设计钢材"""
    return _design_steel_service.batch_create(steels_data)

def batch_create_module_steels(steels_data):
    """批量创建模块钢材"""
    return _module_steel_service.batch_create(steels_data)

def get_design_steel(steel_id):
    """获取设计钢材"""
    return _design_steel_service.get(steel_id)

def get_module_steel(steel_id):
    """获取模块钢材"""
    return _module_steel_service.get(steel_id)

def search_design_steels(filters, page=1, per_page=20):
    """搜索设计钢材"""
    return _design_steel_service.search(filters, page, per_page)

def search_module_steels(filters, page=1, per_page=20):
    """搜索模块钢材"""
    return _module_steel_service.search(filters, page, per_page)

def update_design_steel(steel_id, steel_data):
    """更新设计钢材"""
    return _design_steel_service.update(steel_id, steel_data)

def update_module_steel(steel_id, steel_data):
    """更新模块钢材"""
    return _module_steel_service.update(steel_id, steel_data)

def delete_design_steel(steel_id):
    """删除设计钢材"""
    return _design_steel_service.delete_design_steel(steel_id)

def delete_module_steel(steel_id):
    """删除模块钢材"""
    return _module_steel_service.delete_module_steel(steel_id)

def reserve_module_steel(steel_id, quantity):
    """预留模块钢材"""
    return _inventory_service.reserve(steel_id, quantity)

def release_module_steel(steel_id, quantity):
    """释放模块钢材预留"""
    return _inventory_service.release(steel_id, quantity)

def get_inventory_summary():
    """获取库存汇总"""
    return _inventory_service.get_summary()

def find_matching_module_steels(design_steel_data, tolerance=0.1):
    """查找匹配的模块钢材"""
    return _matching_service.find_matches(design_steel_data, tolerance)

def get_optimization_recommendations(design_steels):
    """获取优化推荐"""
    return _matching_service.get_recommendations(design_steels)

def get_service_statistics():
    """获取服务统计信息"""
    return _steel_service.get_statistics()

# 导出主要类和函数
__all__ = [
    'SteelService',
    'DesignSteelService',
    'ModuleSteelService', 
    'InventoryService',
    'MatchingService',
    'SteelValidationService',
    'SteelUtils',
    'create_design_steel',
    'create_module_steel',
    'batch_create_design_steels',
    'batch_create_module_steels',
    'get_design_steel',
    'get_module_steel',
    'search_design_steels',
    'search_module_steels',
    'update_design_steel',
    'update_module_steel',
    'delete_design_steel',
    'delete_module_steel',
    'reserve_module_steel',
    'release_module_steel',
    'get_inventory_summary',
    'find_matching_module_steels',
    'get_optimization_recommendations',
    'get_service_statistics'
]