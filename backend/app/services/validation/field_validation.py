# -*- coding: utf-8 -*-
"""
字段验证服务
提供基础字段验证功能
"""

import re
import logging
from typing import Dict, List, Any, Optional, Union
from decimal import Decimal, InvalidOperation
from datetime import datetime

logger = logging.getLogger(__name__)


class FieldValidationService:
    """字段验证服务类"""
    
    def __init__(self):
        # 钢材规格正则表达式
        self.steel_spec_pattern = re.compile(r'^[A-Z]\d+[a-z]?$')
        
        # 截面规格正则表达式
        self.cross_section_pattern = re.compile(r'^\d+x\d+(x\d+)?$')
        
        # 材质等级列表
        self.valid_material_grades = [
            'Q235', 'Q345', 'Q390', 'Q420', 'Q460',
            'Q235A', 'Q235B', 'Q235C', 'Q235D',
            'Q345A', 'Q345B', 'Q345C', 'Q345D', 'Q345E',
            'SS400', 'SS490', 'SS540',
            'S235JR', 'S275JR', 'S355JR'
        ]
        
        # 质量等级列表
        self.valid_quality_grades = ['A', 'B', 'C', 'D', 'E']
        
        # 状态列表
        self.valid_task_statuses = ['pending', 'running', 'completed', 'failed', 'cancelled']
        self.valid_remainder_statuses = ['available', 'reserved', 'used', 'waste']
    
    def _validate_specification(self, spec: str) -> Dict[str, Any]:
        """验证钢材规格"""
        errors = []
        warnings = []
        
        if not isinstance(spec, str):
            errors.append("规格必须是字符串")
            return {'valid': False, 'errors': errors, 'warnings': warnings}
        
        spec = spec.strip().upper()
        
        if len(spec) < 2:
            errors.append("规格长度过短")
        elif len(spec) > 20:
            errors.append("规格长度过长")
        elif not self.steel_spec_pattern.match(spec):
            warnings.append(f"规格格式可能不标准: {spec}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_cross_section(self, cross_section: str) -> Dict[str, Any]:
        """验证截面规格"""
        errors = []
        warnings = []
        
        if not isinstance(cross_section, str):
            errors.append("截面规格必须是字符串")
            return {'valid': False, 'errors': errors, 'warnings': warnings}
        
        cross_section = cross_section.strip()
        
        if not cross_section:
            errors.append("截面规格不能为空")
            return {'valid': False, 'errors': errors, 'warnings': warnings}
        
        # 检查格式
        if not self.cross_section_pattern.match(cross_section):
            errors.append(f"截面规格格式不正确: {cross_section}，应为 '长x宽' 或 '长x宽x厚'")
        else:
            # 解析尺寸并检查合理性
            dimensions = self._parse_cross_section(cross_section)
            if dimensions:
                for i, dim in enumerate(dimensions):
                    if dim <= 0:
                        errors.append(f"截面尺寸必须大于0: {dim}")
                    elif dim > 2000:  # 2米
                        warnings.append(f"截面尺寸过大: {dim} mm")
                    elif dim < 1:  # 1mm
                        warnings.append(f"截面尺寸过小: {dim} mm")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_length(self, length: Union[int, float, str]) -> Dict[str, Any]:
        """验证长度"""
        errors = []
        warnings = []
        
        try:
            length_val = float(length)
            
            if length_val <= 0:
                errors.append("长度必须大于0")
            elif length_val > 20000:  # 20米
                warnings.append(f"长度过长: {length_val} mm")
            elif length_val < 100:  # 10cm
                warnings.append(f"长度过短: {length_val} mm")
            
        except (ValueError, TypeError):
            errors.append("长度必须是有效数字")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_quantity(self, quantity: Union[int, str]) -> Dict[str, Any]:
        """验证数量"""
        errors = []
        warnings = []
        
        try:
            quantity_val = int(quantity)
            
            if quantity_val <= 0:
                errors.append("数量必须大于0")
            elif quantity_val > 10000:
                warnings.append(f"数量过大: {quantity_val}")
            
        except (ValueError, TypeError):
            errors.append("数量必须是有效整数")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_material_grade(self, grade: str) -> Dict[str, Any]:
        """验证材质等级"""
        errors = []
        warnings = []
        
        if not isinstance(grade, str):
            errors.append("材质等级必须是字符串")
            return {'valid': False, 'errors': errors, 'warnings': warnings}
        
        grade = grade.strip().upper()
        
        if grade not in self.valid_material_grades:
            warnings.append(f"材质等级可能不标准: {grade}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_quality_grade(self, grade: str) -> Dict[str, Any]:
        """验证质量等级"""
        errors = []
        warnings = []
        
        if not isinstance(grade, str):
            errors.append("质量等级必须是字符串")
            return {'valid': False, 'errors': errors, 'warnings': warnings}
        
        grade = grade.strip().upper()
        
        if grade not in self.valid_quality_grades:
            errors.append(f"无效的质量等级: {grade}，有效值: {self.valid_quality_grades}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_weight(self, weight: Union[int, float, str]) -> Dict[str, Any]:
        """验证重量"""
        errors = []
        warnings = []
        
        try:
            weight_val = float(weight)
            
            if weight_val <= 0:
                errors.append("重量必须大于0")
            elif weight_val > 50000:  # 50吨
                warnings.append(f"重量过大: {weight_val} kg")
            
        except (ValueError, TypeError):
            errors.append("重量必须是有效数字")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_unit_price(self, price: Union[int, float, str]) -> Dict[str, Any]:
        """验证单价"""
        errors = []
        warnings = []
        
        try:
            price_val = float(price)
            
            if price_val < 0:
                errors.append("单价不能为负数")
            elif price_val == 0:
                warnings.append("单价为零，请确认")
            elif price_val > 20000:  # 元/吨
                warnings.append(f"单价过高: {price_val} 元/吨")
            
        except (ValueError, TypeError):
            errors.append("单价必须是有效数字")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_location(self, location: str) -> Dict[str, Any]:
        """验证存储位置"""
        errors = []
        warnings = []
        
        if not isinstance(location, str):
            errors.append("存储位置必须是字符串")
            return {'valid': False, 'errors': errors, 'warnings': warnings}
        
        location = location.strip()
        
        if len(location) < 1:
            errors.append("存储位置不能为空")
        elif len(location) > 100:
            errors.append("存储位置长度过长")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_supplier(self, supplier: str) -> Dict[str, Any]:
        """验证供应商"""
        errors = []
        warnings = []
        
        if not isinstance(supplier, str):
            errors.append("供应商必须是字符串")
            return {'valid': False, 'errors': errors, 'warnings': warnings}
        
        supplier = supplier.strip()
        
        if len(supplier) < 1:
            errors.append("供应商不能为空")
        elif len(supplier) > 100:
            errors.append("供应商名称长度过长")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_date(self, date_value: Union[str, datetime]) -> Dict[str, Any]:
        """验证日期"""
        errors = []
        warnings = []
        
        try:
            if isinstance(date_value, str):
                # 尝试解析日期字符串
                parsed_date = datetime.fromisoformat(date_value.replace('Z', '+00:00'))
            elif isinstance(date_value, datetime):
                parsed_date = date_value
            else:
                errors.append("日期格式不正确")
                return {'valid': False, 'errors': errors, 'warnings': warnings}
            
            # 检查日期合理性
            now = datetime.now()
            if parsed_date > now:
                warnings.append("日期在未来")
            elif (now - parsed_date).days > 3650:  # 10年前
                warnings.append("日期过于久远")
            
        except (ValueError, TypeError) as e:
            errors.append(f"日期解析失败: {str(e)}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _parse_cross_section(self, cross_section: str) -> Optional[List[float]]:
        """解析截面尺寸"""
        try:
            # 移除空格并分割
            parts = cross_section.replace(' ', '').split('x')
            dimensions = [float(part) for part in parts if part]
            return dimensions if dimensions else None
        except (ValueError, AttributeError):
            return None