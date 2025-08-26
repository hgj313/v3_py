# -*- coding: utf-8 -*-
"""
验证服务
提供数据验证功能，包括钢材数据、余料数据、优化任务等的验证
重构后的模块化版本
"""

import logging
from typing import Dict, List, Any, Optional, Union

# 导入子模块
from .validation import ValidationService as ModularValidationService
from .validation.steel_validation import SteelValidationService
from .validation.remainder_validation import RemainderValidationService
from .validation.task_validation import TaskValidationService
from .validation.constraint_validation import ConstraintValidationService
from .validation.batch_validation import BatchValidationService
from .validation.field_validation import FieldValidationService

logger = logging.getLogger(__name__)


class ValidationService:
    """验证服务类 - 向后兼容接口"""
    
    def __init__(self):
        # 使用新的模块化验证服务
        self._service = ModularValidationService()
        
        # 保持向后兼容的属性
        self.valid_material_grades = self._service.field_validator.valid_material_grades
        self.valid_quality_grades = self._service.field_validator.valid_quality_grades
        self.valid_task_statuses = self._service.task_validator.valid_task_statuses
        self.valid_remainder_statuses = self._service.remainder_validator.valid_remainder_statuses
        
        # 保持向后兼容的正则表达式
        self.steel_spec_pattern = self._service.field_validator.steel_spec_pattern
        self.cross_section_pattern = self._service.field_validator.cross_section_pattern
    
    # ========== 设计钢材验证 ==========
    
    def validate_design_steel(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证设计钢材数据"""
        return self._service.steel_validator.validate_design_steel(data)
    
    def _validate_design_steel_business_rules(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证设计钢材业务规则"""
        return self._service.steel_validator._validate_design_steel_business_rules(data)
    
    # ========== 模块钢材验证 ==========
    
    def validate_module_steel(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证模块钢材数据"""
        return self._service.steel_validator.validate_module_steel(data)
    
    # ========== 余料验证 ==========
    
    def validate_remainder(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证余料数据"""
        return self._service.remainder_validator.validate_remainder(data)
    
    def _validate_remainder_business_rules(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证余料业务规则"""
        return self._service.remainder_validator._validate_remainder_business_rules(data)
    
    def validate_remainder_status_change(self, current_status: str, new_status: str) -> Dict[str, Any]:
        """验证余料状态变更"""
        return self._service.remainder_validator.validate_remainder_status_change(current_status, new_status)
    
    # ========== 优化任务验证 ==========
    
    def validate_optimization_task(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证优化任务数据"""
        return self._service.task_validator.validate_optimization_task(data)
    
    def validate_task_status_change(self, current_status: str, new_status: str) -> Dict[str, Any]:
        """验证任务状态变更"""
        return self._service.task_validator.validate_task_status_change(current_status, new_status)
    
    def validate_task_deadline(self, deadline: str) -> Dict[str, Any]:
        """验证任务截止时间"""
        return self._service.task_validator.validate_task_deadline(deadline)
    
    def validate_task_parameters(self, task_type: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """验证任务参数"""
        return self._service.task_validator.validate_task_parameters(task_type, parameters)
    
    # ========== 约束验证 ==========
    
    def validate_optimization_constraints(self, constraints: Dict[str, Any]) -> Dict[str, Any]:
        """验证优化约束"""
        return self._service.constraint_validator.validate_optimization_constraints(constraints)
    
    def _validate_optimization_constraints(self, constraints: Dict[str, Any]) -> Dict[str, Any]:
        """验证优化约束（内部方法）"""
        return self._service.constraint_validator.validate_optimization_constraints(constraints)
    
    # ========== 字段验证方法 ==========
    
    def _validate_specification(self, spec: str) -> Dict[str, Any]:
        """验证规格"""
        return self._service.field_validator.validate_specification(spec)
    
    def _validate_cross_section(self, cross_section: str) -> Dict[str, Any]:
        """验证截面"""
        return self._service.field_validator.validate_cross_section(cross_section)
    
    def _validate_length(self, length: Union[int, float, str]) -> Dict[str, Any]:
        """验证长度"""
        return self._service.field_validator.validate_length(length)
    
    def _validate_quantity(self, quantity: Union[int, str]) -> Dict[str, Any]:
        """验证数量"""
        return self._service.field_validator.validate_quantity(quantity)
    
    def _validate_material_grade(self, grade: str) -> Dict[str, Any]:
        """验证材质等级"""
        return self._service.field_validator.validate_material_grade(grade)
    
    def _validate_quality_grade(self, grade: str) -> Dict[str, Any]:
        """验证质量等级"""
        return self._service.field_validator.validate_quality_grade(grade)
    
    def _validate_weight(self, weight: Union[int, float, str]) -> Dict[str, Any]:
        """验证重量"""
        return self._service.field_validator.validate_weight(weight)
    
    def _validate_unit_price(self, price: Union[int, float, str]) -> Dict[str, Any]:
        """验证单价"""
        return self._service.field_validator.validate_unit_price(price)
    
    def _validate_location(self, location: str) -> Dict[str, Any]:
        """验证位置"""
        return self._service.field_validator.validate_location(location)
    
    def _validate_supplier(self, supplier: str) -> Dict[str, Any]:
        """验证供应商"""
        return self._service.field_validator.validate_supplier(supplier)
    
    def _validate_date(self, date_str: str) -> Dict[str, Any]:
        """验证日期"""
        return self._service.field_validator.validate_date(date_str)
    
    def _validate_reserved_quantity(self, reserved: Union[int, str], total: Union[int, str]) -> Dict[str, Any]:
        """验证预留数量"""
        return self._service.steel_validator._validate_reserved_quantity(reserved, total)
    
    def _validate_source_type(self, source_type: str) -> Dict[str, Any]:
        """验证来源类型"""
        return self._service.remainder_validator._validate_source_type(source_type)
    
    def _validate_remainder_status(self, status: str) -> Dict[str, Any]:
        """验证余料状态"""
        return self._service.remainder_validator._validate_remainder_status(status)
    
    def _validate_quality_condition(self, condition: str) -> Dict[str, Any]:
        """验证质量状况"""
        return self._service.remainder_validator._validate_quality_condition(condition)
    
    # ========== 辅助方法 ==========
    
    def _parse_cross_section(self, cross_section: str) -> Dict[str, float]:
        """解析截面尺寸"""
        return self._service.field_validator._parse_cross_section(cross_section)
    
    def _estimate_steel_weight(self, spec: str, cross_section: str, length: float, quantity: int = 1) -> float:
        """估算钢材重量"""
        return self._service.steel_validator._estimate_steel_weight(spec, cross_section, length, quantity)
    
    # ========== 批量验证 ==========
    
    def validate_batch_data(self, data_type: str, data_list: List[Dict[str, Any]], 
                          parallel: bool = True) -> Dict[str, Any]:
        """批量验证数据"""
        return self._service.batch_validator.validate_batch_data(data_type, data_list, parallel)
    
    def get_validation_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """获取验证结果摘要"""
        return self._service.batch_validator.get_validation_summary(results)
