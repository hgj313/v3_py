# -*- coding: utf-8 -*-
"""
余料管理服务 - 重构版本
提供余料的创建、查询、更新、删除、预留、使用等功能

此文件已重构为模块化架构，原有功能通过子模块实现
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

# 导入重构后的子模块
from .remainder.crud import RemainderCRUDService
from .remainder.status import RemainderStatusService
from .remainder.matching import RemainderMatchingService
from .remainder.analytics import RemainderAnalyticsService
from .remainder.validation import RemainderValidationService
from .remainder.utils import RemainderUtilsService
from .remainder import RemainderService as NewRemainderService

logger = logging.getLogger(__name__)

# 创建服务实例
_crud_service = RemainderCRUDService()
_status_service = RemainderStatusService()
_matching_service = RemainderMatchingService()
_analytics_service = RemainderAnalyticsService()
_validation_service = RemainderValidationService()
_utils_service = RemainderUtilsService()
_remainder_service = NewRemainderService()


class RemainderService:
    """余料管理服务类 - 向后兼容接口"""
    
    def __init__(self):
        self.crud = _crud_service
        self.status = _status_service
        self.matching = _matching_service
        self.analytics = _analytics_service
        self.validation = _validation_service
        self.utils = _utils_service
    
    # ==================== CRUD 操作 ====================
    
    def create_remainder(self, remainder_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建余料记录"""
        return self.crud.create_remainder(remainder_data)
    
    def batch_create_remainders(self, remainders_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """批量创建余料记录"""
        return self.crud.batch_create_remainders(remainders_data)
    
    def get_remainder(self, remainder_id: int) -> Dict[str, Any]:
        """获取余料详情"""
        return self.crud.get_remainder(remainder_id)
    
    def search_remainders(self, filters: Dict[str, Any], 
                         page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """搜索余料"""
        return self.crud.search_remainders(filters, page, per_page)
    
    def update_remainder(self, remainder_id: int, remainder_data: Dict[str, Any]) -> Dict[str, Any]:
        """更新余料信息"""
        return self.crud.update_remainder(remainder_id, remainder_data)
    
    def delete_remainder(self, remainder_id: int) -> Dict[str, Any]:
        """删除余料记录"""
        return self.crud.delete_remainder(remainder_id)
    
    # ==================== 状态管理 ====================
    
    def reserve_remainder(self, remainder_id: int, reserved_by: str, 
                         reserved_for: str = None) -> Dict[str, Any]:
        """预留余料"""
        return self.status.reserve_remainder(remainder_id, reserved_by, reserved_for)
    
    def release_remainder(self, remainder_id: int) -> Dict[str, Any]:
        """释放余料预留"""
        return self.status.release_remainder(remainder_id)
    
    def use_remainder(self, remainder_id: int, used_by: str, 
                     used_for: str = None, usage_notes: str = None) -> Dict[str, Any]:
        """使用余料"""
        return self.status.use_remainder(remainder_id, used_by, used_for, usage_notes)
    
    def mark_as_waste(self, remainder_id: int, waste_reason: str) -> Dict[str, Any]:
        """标记为废料"""
        return self.status.mark_as_waste(remainder_id, waste_reason)
    
    def recycle_remainder(self, remainder_id: int, recycled_by: str) -> Dict[str, Any]:
        """回收余料"""
        return self.status.recycle_remainder(remainder_id, recycled_by)
    
    # ==================== 匹配和推荐 ====================
    
    def find_suitable_remainders(self, design_steel_data: Dict[str, Any], 
                               tolerance: float = 0.1) -> Dict[str, Any]:
        """查找合适的余料"""
        return self.matching.find_suitable_remainders(design_steel_data, tolerance)
    
    def get_remainder_recommendations(self, design_steels: List[Dict[str, Any]]) -> Dict[str, Any]:
        """获取余料推荐"""
        return self.matching.get_remainder_recommendations(design_steels)
    
    # ==================== 统计分析 ====================
    
    def get_remainder_summary(self) -> Dict[str, Any]:
        """获取余料汇总信息"""
        return self.analytics.get_remainder_summary()
    
    def get_aging_analysis(self, days_threshold: int = 30) -> Dict[str, Any]:
        """获取老化分析"""
        return self.analytics.get_aging_analysis(days_threshold)
    
    def get_utilization_report(self, start_date: datetime = None, 
                              end_date: datetime = None) -> Dict[str, Any]:
        """获取利用率报告"""
        return self.analytics.get_utilization_report(start_date, end_date)
    
    def get_service_statistics(self) -> Dict[str, Any]:
        """获取服务统计信息"""
        return self.analytics.get_service_statistics()
    
    # ==================== 内部方法 - 向后兼容 ====================
    
    def _validate_remainder_data(self, remainder_data: Dict[str, Any], 
                               is_update: bool = False) -> Dict[str, Any]:
        """验证余料数据"""
        if is_update:
            return self.validation.validate_remainder_update_data(remainder_data)
        else:
            return self.validation.validate_remainder_data(remainder_data)
    
    def _apply_remainder_filters(self, query, filters: Dict[str, Any]):
        """应用余料过滤条件"""
        return self.utils.apply_remainder_filters(query, filters)
    
    def _calculate_remainder_match_score(self, design_steel: Dict[str, Any], 
                                       remainder: Dict[str, Any]) -> float:
        """计算余料匹配分数"""
        return self.utils.calculate_remainder_match_score(design_steel, remainder)
    
    def _generate_aging_recommendations(self, aging_categories: Dict[str, List]) -> List[str]:
        """生成老化推荐"""
        return self.utils.generate_aging_recommendations(aging_categories)
    
    def _generate_utilization_recommendations(self, utilization_rate: float, 
                                            waste_rate: float) -> List[str]:
        """生成利用率推荐"""
        return self.utils.generate_utilization_recommendations(utilization_rate, waste_rate)


# 创建默认实例供外部使用
remainder_service = RemainderService()

# 向后兼容的函数接口
def create_remainder(remainder_data: Dict[str, Any]) -> Dict[str, Any]:
    """创建余料记录"""
    return remainder_service.create_remainder(remainder_data)

def batch_create_remainders(remainders_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """批量创建余料记录"""
    return remainder_service.batch_create_remainders(remainders_data)

def get_remainder(remainder_id: int) -> Dict[str, Any]:
    """获取余料详情"""
    return remainder_service.get_remainder(remainder_id)

def search_remainders(filters: Dict[str, Any], page: int = 1, per_page: int = 20) -> Dict[str, Any]:
    """搜索余料"""
    return remainder_service.search_remainders(filters, page, per_page)

def update_remainder(remainder_id: int, remainder_data: Dict[str, Any]) -> Dict[str, Any]:
    """更新余料信息"""
    return remainder_service.update_remainder(remainder_id, remainder_data)

def delete_remainder(remainder_id: int) -> Dict[str, Any]:
    """删除余料记录"""
    return remainder_service.delete_remainder(remainder_id)

def reserve_remainder(remainder_id: int, reserved_by: str, reserved_for: str = None) -> Dict[str, Any]:
    """预留余料"""
    return remainder_service.reserve_remainder(remainder_id, reserved_by, reserved_for)

def release_remainder(remainder_id: int) -> Dict[str, Any]:
    """释放余料预留"""
    return remainder_service.release_remainder(remainder_id)

def use_remainder(remainder_id: int, used_by: str, used_for: str = None, usage_notes: str = None) -> Dict[str, Any]:
    """使用余料"""
    return remainder_service.use_remainder(remainder_id, used_by, used_for, usage_notes)

def mark_as_waste(remainder_id: int, waste_reason: str) -> Dict[str, Any]:
    """标记为废料"""
    return remainder_service.mark_as_waste(remainder_id, waste_reason)

def recycle_remainder(remainder_id: int, recycled_by: str) -> Dict[str, Any]:
    """回收余料"""
    return remainder_service.recycle_remainder(remainder_id, recycled_by)

def find_suitable_remainders(design_steel_data: Dict[str, Any], tolerance: float = 0.1) -> Dict[str, Any]:
    """查找合适的余料"""
    return remainder_service.find_suitable_remainders(design_steel_data, tolerance)

def get_remainder_recommendations(design_steels: List[Dict[str, Any]]) -> Dict[str, Any]:
    """获取余料推荐"""
    return remainder_service.get_remainder_recommendations(design_steels)

def get_remainder_summary() -> Dict[str, Any]:
    """获取余料汇总信息"""
    return remainder_service.get_remainder_summary()

def get_aging_analysis(days_threshold: int = 30) -> Dict[str, Any]:
    """获取老化分析"""
    return remainder_service.get_aging_analysis(days_threshold)

def get_utilization_report(start_date: datetime = None, end_date: datetime = None) -> Dict[str, Any]:
    """获取利用率报告"""
    return remainder_service.get_utilization_report(start_date, end_date)

def get_service_statistics() -> Dict[str, Any]:
    """获取服务统计信息"""
    return remainder_service.get_service_statistics()