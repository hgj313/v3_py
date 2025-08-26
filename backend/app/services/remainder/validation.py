# -*- coding: utf-8 -*-
"""
余料验证服务
提供余料数据验证和业务规则检查
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import re

from app.models.remainder import Remainder

logger = logging.getLogger(__name__)


class RemainderValidationService:
    """余料验证服务类"""
    
    def __init__(self):
        # 定义验证规则
        self.VALID_STATUSES = ['available', 'reserved', 'used', 'waste', 'recycled']
        self.VALID_MATERIAL_TYPES = [
            'Q235', 'Q345', 'Q390', 'Q420', 'Q460',
            '16Mn', '20#', '45#', '40Cr', '20CrMo',
            '304', '316', '321', '310S', '2205'
        ]
        self.VALID_QUALITY_GRADES = ['A', 'B', 'C', 'D', 'E']
        
        # 尺寸限制
        self.MIN_DIMENSION = 0.1  # 最小尺寸 0.1mm
        self.MAX_DIMENSION = 50000  # 最大尺寸 50m
        
        # 数量和价格限制
        self.MIN_QUANTITY = 0.001  # 最小数量
        self.MAX_QUANTITY = 999999  # 最大数量
        self.MIN_PRICE = 0.01  # 最小单价
        self.MAX_PRICE = 999999  # 最大单价
    
    def validate_remainder_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证余料数据"""
        errors = []
        warnings = []
        
        try:
            # 基础字段验证
            basic_errors = self._validate_basic_fields(data)
            errors.extend(basic_errors)
            
            # 尺寸验证
            dimension_errors = self._validate_dimensions(data)
            errors.extend(dimension_errors)
            
            # 材料类型验证
            material_errors = self._validate_material_type(data)
            errors.extend(material_errors)
            
            # 数量和价格验证
            quantity_errors = self._validate_quantity_and_price(data)
            errors.extend(quantity_errors)
            
            # 状态验证
            status_errors = self._validate_status(data)
            errors.extend(status_errors)
            
            # 位置验证
            location_errors = self._validate_location(data)
            errors.extend(location_errors)
            
            # 业务规则验证
            business_warnings = self._validate_business_rules(data)
            warnings.extend(business_warnings)
            
            return {
                'valid': len(errors) == 0,
                'errors': errors,
                'warnings': warnings
            }
            
        except Exception as e:
            logger.error(f"验证余料数据失败: {str(e)}")
            return {
                'valid': False,
                'errors': [f"验证过程发生错误: {str(e)}"],
                'warnings': []
            }
    
    def validate_batch_data(self, batch_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """验证批量余料数据"""
        try:
            results = []
            total_errors = 0
            
            for i, data in enumerate(batch_data):
                validation_result = self.validate_remainder_data(data)
                validation_result['index'] = i
                results.append(validation_result)
                
                if not validation_result['valid']:
                    total_errors += 1
            
            return {
                'success': True,
                'total_count': len(batch_data),
                'error_count': total_errors,
                'valid_count': len(batch_data) - total_errors,
                'results': results
            }
            
        except Exception as e:
            logger.error(f"批量验证失败: {str(e)}")
            return {
                'success': False,
                'error': f"批量验证失败: {str(e)}"
            }
    
    def validate_status_change(self, remainder_id: int, new_status: str, 
                              operator: str = None) -> Dict[str, Any]:
        """验证状态变更"""
        try:
            remainder = Remainder.query.get(remainder_id)
            if not remainder:
                return {
                    'valid': False,
                    'error': f"余料记录 {remainder_id} 不存在"
                }
            
            # 检查状态是否有效
            if new_status not in self.VALID_STATUSES:
                return {
                    'valid': False,
                    'error': f"无效的状态: {new_status}"
                }
            
            # 检查状态转换是否合法
            current_status = remainder.status
            if not self._is_valid_status_transition(current_status, new_status):
                return {
                    'valid': False,
                    'error': f"不允许从 {current_status} 转换到 {new_status}"
                }
            
            # 检查操作员权限（如果需要）
            if operator and not self._validate_operator_permission(operator, new_status):
                return {
                    'valid': False,
                    'error': f"操作员 {operator} 没有权限执行此状态变更"
                }
            
            return {
                'valid': True,
                'message': '状态变更验证通过'
            }
            
        except Exception as e:
            logger.error(f"验证状态变更失败: {str(e)}")
            return {
                'valid': False,
                'error': f"验证失败: {str(e)}"
            }
    
    def _validate_basic_fields(self, data: Dict[str, Any]) -> List[str]:
        """验证基础字段"""
        errors = []
        
        # 必填字段检查
        required_fields = ['material_type', 'length', 'width', 'thickness', 'quantity']
        for field in required_fields:
            if field not in data or data[field] is None:
                errors.append(f"缺少必填字段: {field}")
            elif isinstance(data[field], str) and not data[field].strip():
                errors.append(f"字段 {field} 不能为空")
        
        return errors
    
    def _validate_dimensions(self, data: Dict[str, Any]) -> List[str]:
        """验证尺寸"""
        errors = []
        
        dimension_fields = ['length', 'width', 'thickness']
        for field in dimension_fields:
            if field in data and data[field] is not None:
                try:
                    value = float(data[field])
                    if value < self.MIN_DIMENSION:
                        errors.append(f"{field} 不能小于 {self.MIN_DIMENSION}mm")
                    elif value > self.MAX_DIMENSION:
                        errors.append(f"{field} 不能大于 {self.MAX_DIMENSION}mm")
                except (ValueError, TypeError):
                    errors.append(f"{field} 必须是有效的数字")
        
        return errors
    
    def _validate_material_type(self, data: Dict[str, Any]) -> List[str]:
        """验证材料类型"""
        errors = []
        
        if 'material_type' in data and data['material_type']:
            material_type = data['material_type'].strip()
            if material_type not in self.VALID_MATERIAL_TYPES:
                errors.append(f"无效的材料类型: {material_type}")
        
        # 验证质量等级（如果提供）
        if 'quality_grade' in data and data['quality_grade']:
            quality_grade = data['quality_grade'].strip().upper()
            if quality_grade not in self.VALID_QUALITY_GRADES:
                errors.append(f"无效的质量等级: {quality_grade}")
        
        return errors
    
    def _validate_quantity_and_price(self, data: Dict[str, Any]) -> List[str]:
        """验证数量和价格"""
        errors = []
        
        # 验证数量
        if 'quantity' in data and data['quantity'] is not None:
            try:
                quantity = float(data['quantity'])
                if quantity < self.MIN_QUANTITY:
                    errors.append(f"数量不能小于 {self.MIN_QUANTITY}")
                elif quantity > self.MAX_QUANTITY:
                    errors.append(f"数量不能大于 {self.MAX_QUANTITY}")
            except (ValueError, TypeError):
                errors.append("数量必须是有效的数字")
        
        # 验证单价
        if 'unit_price' in data and data['unit_price'] is not None:
            try:
                price = float(data['unit_price'])
                if price < 0:
                    errors.append("单价不能为负数")
                elif price > self.MAX_PRICE:
                    errors.append(f"单价不能大于 {self.MAX_PRICE}")
            except (ValueError, TypeError):
                errors.append("单价必须是有效的数字")
        
        return errors
    
    def _validate_status(self, data: Dict[str, Any]) -> List[str]:
        """验证状态"""
        errors = []
        
        if 'status' in data and data['status']:
            status = data['status'].strip().lower()
            if status not in self.VALID_STATUSES:
                errors.append(f"无效的状态: {status}")
        
        return errors
    
    def _validate_location(self, data: Dict[str, Any]) -> List[str]:
        """验证位置"""
        errors = []
        
        if 'location' in data and data['location']:
            location = data['location'].strip()
            # 位置格式验证（例如：A区-1排-3列）
            location_pattern = r'^[A-Z]区-\d+排-\d+列$'
            if not re.match(location_pattern, location):
                errors.append(f"位置格式不正确: {location}，应为：X区-Y排-Z列")
        
        return errors
    
    def _validate_business_rules(self, data: Dict[str, Any]) -> List[str]:
        """验证业务规则"""
        warnings = []
        
        # 检查尺寸合理性
        if all(field in data for field in ['length', 'width', 'thickness']):
            try:
                length = float(data['length'])
                width = float(data['width'])
                thickness = float(data['thickness'])
                
                # 检查是否为异常尺寸
                if thickness > length or thickness > width:
                    warnings.append("厚度大于长度或宽度，请确认尺寸是否正确")
                
                # 检查体积是否过小
                volume = length * width * thickness
                if volume < 1000:  # 小于1立方厘米
                    warnings.append("余料体积过小，可能不具备使用价值")
                
            except (ValueError, TypeError):
                pass  # 尺寸验证已在其他地方处理
        
        # 检查价格合理性
        if 'unit_price' in data and data['unit_price'] is not None:
            try:
                price = float(data['unit_price'])
                if price > 1000:  # 高价值余料
                    warnings.append("单价较高，建议重点关注使用情况")
                elif price < 1:  # 低价值余料
                    warnings.append("单价较低，可能需要考虑回收处理")
            except (ValueError, TypeError):
                pass
        
        return warnings
    
    def _is_valid_status_transition(self, current_status: str, new_status: str) -> bool:
        """检查状态转换是否合法"""
        # 定义允许的状态转换
        valid_transitions = {
            'available': ['reserved', 'used', 'waste', 'recycled'],
            'reserved': ['available', 'used', 'waste'],
            'used': [],  # 已使用的余料不能再转换状态
            'waste': ['recycled'],  # 废料只能回收
            'recycled': []  # 已回收的余料不能再转换状态
        }
        
        return new_status in valid_transitions.get(current_status, [])
    
    def _validate_operator_permission(self, operator: str, operation: str) -> bool:
        """验证操作员权限"""
        # 这里可以根据实际需求实现权限检查
        # 目前简单返回True，实际应用中可以集成权限管理系统
        return True
    
    def validate_search_filters(self, filters: Dict[str, Any]) -> Dict[str, Any]:
        """验证搜索过滤条件"""
        try:
            errors = []
            
            # 验证状态过滤
            if 'status' in filters and filters['status']:
                if filters['status'] not in self.VALID_STATUSES:
                    errors.append(f"无效的状态过滤条件: {filters['status']}")
            
            # 验证材料类型过滤
            if 'material_type' in filters and filters['material_type']:
                if filters['material_type'] not in self.VALID_MATERIAL_TYPES:
                    errors.append(f"无效的材料类型过滤条件: {filters['material_type']}")
            
            # 验证日期范围
            if 'date_from' in filters and filters['date_from']:
                try:
                    datetime.fromisoformat(filters['date_from'])
                except ValueError:
                    errors.append("开始日期格式不正确")
            
            if 'date_to' in filters and filters['date_to']:
                try:
                    datetime.fromisoformat(filters['date_to'])
                except ValueError:
                    errors.append("结束日期格式不正确")
            
            # 验证尺寸范围
            dimension_fields = ['min_length', 'max_length', 'min_width', 'max_width', 
                              'min_thickness', 'max_thickness']
            for field in dimension_fields:
                if field in filters and filters[field] is not None:
                    try:
                        value = float(filters[field])
                        if value < 0:
                            errors.append(f"{field} 不能为负数")
                    except (ValueError, TypeError):
                        errors.append(f"{field} 必须是有效的数字")
            
            return {
                'valid': len(errors) == 0,
                'errors': errors
            }
            
        except Exception as e:
            logger.error(f"验证搜索过滤条件失败: {str(e)}")
            return {
                'valid': False,
                'errors': [f"验证失败: {str(e)}"]
            }