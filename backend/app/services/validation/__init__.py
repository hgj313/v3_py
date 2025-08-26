# -*- coding: utf-8 -*-
"""
验证服务模块
提供数据验证和业务规则检查功能
"""

from .steel_validation import SteelValidationService
from .remainder_validation import RemainderValidationService
from .task_validation import TaskValidationService
from .constraint_validation import ConstraintValidationService
from .batch_validation import BatchValidationService
from .field_validation import FieldValidationService


class ValidationService:
    """验证服务主类"""
    
    def __init__(self):
        self.steel_validator = SteelValidationService()
        self.remainder_validator = RemainderValidationService()
        self.task_validator = TaskValidationService()
        self.constraint_validator = ConstraintValidationService()
        self.batch_validator = BatchValidationService()
        self.field_validator = FieldValidationService()
    
    # ========== 设计钢材验证 ==========
    
    def validate_design_steel(self, data):
        """验证设计钢材数据"""
        return self.steel_validator.validate_design_steel(data)
    
    # ========== 模块钢材验证 ==========
    
    def validate_module_steel(self, data):
        """验证模块钢材数据"""
        return self.steel_validator.validate_module_steel(data)
    
    # ========== 余料验证 ==========
    
    def validate_remainder(self, data):
        """验证余料数据"""
        return self.remainder_validator.validate_remainder(data)
    
    # ========== 优化任务验证 ==========
    
    def validate_optimization_task(self, data):
        """验证优化任务数据"""
        return self.task_validator.validate_optimization_task(data)
    
    # ========== 约束条件验证 ==========
    
    def validate_constraints(self, data):
        """验证约束条件数据"""
        return self.constraint_validator.validate_constraints(data)
    
    # ========== 批量验证 ==========
    
    def validate_batch_data(self, data_list, data_type):
        """批量验证数据"""
        return self.batch_validator.validate_batch_data(data_list, data_type)
    
    def get_validation_summary(self, results):
        """获取验证结果摘要"""
        return self.batch_validator.get_validation_summary(results)


__all__ = [
    'ValidationService',
    'SteelValidationService',
    'RemainderValidationService', 
    'TaskValidationService',
    'ConstraintValidationService',
    'BatchValidationService',
    'FieldValidationService'
]