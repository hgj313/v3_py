# -*- coding: utf-8 -*-
"""
余料服务模块
提供钢材余料的管理和处理功能
"""

from .crud import RemainderCRUDService
from .status import RemainderStatusService
from .matching import RemainderMatchingService
from .analytics import RemainderAnalyticsService
from .validation import RemainderValidationService
from .utils import RemainderUtilsService


class RemainderService:
    """余料服务主类"""
    
    def __init__(self):
        self.crud = RemainderCRUDService()
        self.status = RemainderStatusService()
        self.matching = RemainderMatchingService()
        self.analytics = RemainderAnalyticsService()
        self.validation = RemainderValidationService()
        self.utils = RemainderUtilsService()
    
    # ========== 余料管理 ==========
    
    def create_remainder(self, remainder_data):
        """创建余料记录"""
        return self.crud.create_remainder(remainder_data)
    
    def batch_create_remainders(self, remainders_data):
        """批量创建余料记录"""
        return self.crud.batch_create_remainders(remainders_data)
    
    def get_remainder(self, remainder_id):
        """获取余料记录"""
        return self.crud.get_remainder(remainder_id)
    
    def search_remainders(self, filters, page=1, per_page=20):
        """搜索余料记录"""
        return self.crud.search_remainders(filters, page, per_page)
    
    def update_remainder(self, remainder_id, remainder_data):
        """更新余料记录"""
        return self.crud.update_remainder(remainder_id, remainder_data)
    
    def delete_remainder(self, remainder_id):
        """删除余料记录"""
        return self.crud.delete_remainder(remainder_id)
    
    # ========== 余料状态管理 ==========
    
    def reserve_remainder(self, remainder_id, reserved_by, reserved_for=None):
        """预留余料"""
        return self.status.reserve_remainder(remainder_id, reserved_by, reserved_for)
    
    def release_remainder(self, remainder_id):
        """释放余料预留"""
        return self.status.release_remainder(remainder_id)
    
    def use_remainder(self, remainder_id, used_by, used_for=None, usage_notes=None):
        """使用余料"""
        return self.status.use_remainder(remainder_id, used_by, used_for, usage_notes)
    
    def mark_as_waste(self, remainder_id, waste_reason):
        """标记为废料"""
        return self.status.mark_as_waste(remainder_id, waste_reason)
    
    def recycle_remainder(self, remainder_id, recycled_by):
        """回收余料"""
        return self.status.recycle_remainder(remainder_id, recycled_by)
    
    # ========== 余料匹配和推荐 ==========
    
    def find_suitable_remainders(self, design_steel_data, tolerance=0.1):
        """查找合适的余料"""
        return self.matching.find_suitable_remainders(design_steel_data, tolerance)
    
    def get_remainder_recommendations(self, design_steels):
        """获取余料使用推荐"""
        return self.matching.get_remainder_recommendations(design_steels)
    
    # ========== 余料统计和分析 ==========
    
    def get_remainder_summary(self):
        """获取余料汇总"""
        return self.analytics.get_remainder_summary()
    
    def get_aging_analysis(self, days_threshold=30):
        """获取余料老化分析"""
        return self.analytics.get_aging_analysis(days_threshold)
    
    def get_utilization_report(self, start_date=None, end_date=None):
        """获取余料利用率报告"""
        return self.analytics.get_utilization_report(start_date, end_date)
    
    def get_service_statistics(self):
        """获取服务统计信息"""
        return self.analytics.get_service_statistics()


# 导出所有服务类
__all__ = [
    'RemainderService',
    'RemainderCRUDService',
    'RemainderStatusService', 
    'RemainderMatchingService',
    'RemainderAnalyticsService',
    'RemainderValidationService',
    'RemainderUtilsService'
]