# -*- coding: utf-8 -*-
"""
钢材服务模块
提供钢材数据的管理和处理功能

重构说明：
原始steel_service.py文件已被拆分为多个子模块以提高可维护性：
- design_steel: 设计钢材管理
- module_steel: 模块钢材管理
- inventory: 库存管理和统计
- matching: 钢材匹配算法
- validation: 钢材数据验证
- utils: 工具函数
"""

# 导入所有钢材服务以保持向后兼容性
from .design_steel import DesignSteelService
from .module_steel import ModuleSteelService
from .inventory import SteelInventoryService
from .matching import SteelMatchingService
from .validation import SteelValidator
from .utils import SteelUtils

# 为了向后兼容，创建别名
DesignSteelManager = DesignSteelService
ModuleSteelManager = ModuleSteelService
InventoryManager = SteelInventoryService
SteelMatchingEngine = SteelMatchingService

# 主服务类，整合所有子模块
class SteelService:
    """钢材服务类 - 整合所有钢材相关功能"""
    
    def __init__(self):
        self.design_steel_manager = DesignSteelService()
        self.module_steel_manager = ModuleSteelService()
        self.inventory_manager = SteelInventoryService()
        self.matching_engine = SteelMatchingService()
        self.validator = SteelValidator()
        self.utils = SteelUtils()
    
    # ========== 设计钢材管理 ==========
    
    def create_design_steel(self, steel_data):
        """创建设计钢材"""
        return self.design_steel_manager.create_design_steel(steel_data)
    
    def get_design_steel(self, steel_id):
        """获取设计钢材"""
        return self.design_steel_manager.get(steel_id)
    
    def search_design_steels(self, filters, page=1, per_page=20):
        """搜索设计钢材"""
        return self.design_steel_manager.search(filters, page, per_page)
    
    def update_design_steel(self, steel_id, steel_data):
        """更新设计钢材"""
        return self.design_steel_manager.update(steel_id, steel_data)
    
    def delete_design_steel(self, steel_id):
        """删除设计钢材"""
        return self.design_steel_manager.delete_design_steel(steel_id)
    
    def batch_create_design_steels(self, steels_data):
        """批量创建设计钢材"""
        return self.design_steel_manager.batch_create_design_steels(steels_data)
    
    # ========== 模块钢材管理 ==========
    
    def create_module_steel(self, steel_data):
        """创建模块钢材"""
        return self.module_steel_manager.create(steel_data)
    
    def get_module_steel(self, steel_id):
        """获取模块钢材"""
        return self.module_steel_manager.get(steel_id)
    
    def search_module_steels(self, filters, page=1, per_page=20):
        """搜索模块钢材"""
        return self.module_steel_manager.search(filters, page, per_page)
    
    def update_module_steel(self, steel_id, steel_data):
        """更新模块钢材"""
        return self.module_steel_manager.update(steel_id, steel_data)
    
    def delete_module_steel(self, steel_id):
        """删除模块钢材"""
        return self.module_steel_manager.delete_module_steel(steel_id)
    
    def batch_create_module_steels(self, steels_data):
        """批量创建模块钢材"""
        return self.module_steel_manager.batch_create_module_steels(steels_data)
    
    def get_design_steels(self, page=1, per_page=20, filters=None, sort_by=None, sort_order='asc'):
        """获取设计钢材列表"""
        result = self.design_steel_manager.search_design_steels(filters or {}, page, per_page)
        
        if result['success']:
            # 转换为控制器期望的格式
            return {
                'success': True,
                'data': result['steels'],
                'pagination': {
                    'page': result['page'],
                    'per_page': result['per_page'],
                    'total': result['total'],
                    'total_pages': result['total_pages']
                }
            }
        else:
            return result
    
    def get_module_steels(self, page=1, per_page=20, filters=None, sort_by=None, sort_order='asc'):
        """获取模块钢材列表"""
        result = self.module_steel_manager.search_module_steels(filters or {}, page, per_page)
        
        if result['success']:
            # 转换为控制器期望的格式
            return {
                'success': True,
                'data': result['steels'],
                'pagination': {
                    'page': result['page'],
                    'per_page': result['per_page'],
                    'total': result['total'],
                    'total_pages': result['total_pages']
                }
            }
        else:
            return result
    
    def reserve_module_steel(self, steel_id, quantity):
        """预留模块钢材"""
        return self.module_steel_manager.reserve(steel_id, quantity)
    
    def release_module_steel(self, steel_id, quantity):
        """释放模块钢材"""
        return self.module_steel_manager.release(steel_id, quantity)
    
    # ========== 库存管理 ==========
    
    def get_inventory_summary(self):
        """获取库存摘要"""
        return self.inventory_manager.get_summary()
    
    def get_service_statistics(self):
        """获取服务统计"""
        return self.inventory_manager.get_inventory_summary()
    
    def get_steel_statistics(self):
        """获取钢材统计信息（为了兼容性）"""
        return self.get_service_statistics()
    
    # ========== 钢材匹配 ==========
    
    def find_matching_module_steels(self, design_steel_data, tolerance=0.1):
        """查找匹配的模块钢材"""
        return self.matching_engine.find_matching_module_steels(design_steel_data, tolerance)
    
    def get_optimization_recommendations(self, design_steels):
        """获取优化建议"""
        return self.matching_engine.get_optimization_recommendations(design_steels)

# 定义公开的API
__all__ = [
    'SteelService',
    'DesignSteelManager',
    'ModuleSteelManager', 
    'InventoryManager',
    'SteelMatchingEngine',
    'SteelValidator',
    'SteelUtils'
]