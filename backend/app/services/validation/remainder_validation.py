# -*- coding: utf-8 -*-
"""
余料验证服务
提供余料数据验证功能
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

from .field_validation import FieldValidationService

logger = logging.getLogger(__name__)


class RemainderValidationService:
    """余料验证服务类"""
    
    def __init__(self):
        self.field_validator = FieldValidationService()
        self.valid_remainder_statuses = ['available', 'reserved', 'used', 'waste', 'recycled']
        self.valid_source_types = ['cutting', 'processing', 'purchase', 'return']
        self.valid_quality_conditions = ['excellent', 'good', 'fair', 'poor']
    
    def validate_remainder(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证余料数据"""
        errors = []
        warnings = []
        
        try:
            # 必填字段验证
            required_fields = ['specification', 'cross_section', 'length', 'quantity']
            for field in required_fields:
                if field not in data or data[field] is None:
                    errors.append(f"缺少必填字段: {field}")
                elif str(data[field]).strip() == '':
                    errors.append(f"字段不能为空: {field}")
            
            # 基础字段验证
            if 'specification' in data and data['specification']:
                spec_result = self.field_validator._validate_specification(data['specification'])
                if not spec_result['valid']:
                    errors.extend(spec_result['errors'])
                warnings.extend(spec_result['warnings'])
            
            if 'cross_section' in data and data['cross_section']:
                cross_result = self.field_validator._validate_cross_section(data['cross_section'])
                if not cross_result['valid']:
                    errors.extend(cross_result['errors'])
                warnings.extend(cross_result['warnings'])
            
            if 'length' in data and data['length'] is not None:
                length_result = self.field_validator._validate_length(data['length'])
                if not length_result['valid']:
                    errors.extend(length_result['errors'])
                warnings.extend(length_result['warnings'])
            
            if 'quantity' in data and data['quantity'] is not None:
                quantity_result = self.field_validator._validate_quantity(data['quantity'])
                if not quantity_result['valid']:
                    errors.extend(quantity_result['errors'])
                warnings.extend(quantity_result['warnings'])
            
            # 余料特有字段验证
            if 'source_type' in data and data['source_type']:
                source_result = self._validate_source_type(data['source_type'])
                if not source_result['valid']:
                    errors.extend(source_result['errors'])
                warnings.extend(source_result['warnings'])
            
            if 'status' in data and data['status']:
                status_result = self._validate_remainder_status(data['status'])
                if not status_result['valid']:
                    errors.extend(status_result['errors'])
                warnings.extend(status_result['warnings'])
            
            if 'quality_condition' in data and data['quality_condition']:
                quality_result = self._validate_quality_condition(data['quality_condition'])
                if not quality_result['valid']:
                    errors.extend(quality_result['errors'])
                warnings.extend(quality_result['warnings'])
            
            if 'location' in data and data['location']:
                location_result = self.field_validator._validate_location(data['location'])
                if not location_result['valid']:
                    errors.extend(location_result['errors'])
                warnings.extend(location_result['warnings'])
            
            if 'created_date' in data and data['created_date']:
                date_result = self.field_validator._validate_date(data['created_date'])
                if not date_result['valid']:
                    errors.extend(date_result['errors'])
                warnings.extend(date_result['warnings'])
            
            # 业务逻辑验证
            business_result = self._validate_remainder_business_rules(data)
            errors.extend(business_result['errors'])
            warnings.extend(business_result['warnings'])
            
            return {
                'valid': len(errors) == 0,
                'errors': errors,
                'warnings': warnings
            }
            
        except Exception as e:
            logger.error(f"验证余料数据失败: {str(e)}")
            return {
                'valid': False,
                'errors': [f"验证过程出错: {str(e)}"],
                'warnings': []
            }
    
    def validate_status_change(self, current_status: str, new_status: str) -> Dict[str, Any]:
        """验证状态变更"""
        errors = []
        warnings = []
        
        try:
            # 验证状态值有效性
            if current_status not in self.valid_remainder_statuses:
                errors.append(f"当前状态无效: {current_status}")
            
            if new_status not in self.valid_remainder_statuses:
                errors.append(f"新状态无效: {new_status}")
            
            if errors:
                return {
                    'valid': False,
                    'errors': errors,
                    'warnings': warnings
                }
            
            # 状态转换规则
            valid_transitions = {
                'available': ['reserved', 'used', 'waste'],
                'reserved': ['available', 'used', 'waste'],
                'used': ['recycled'],
                'waste': ['recycled'],
                'recycled': []  # 回收后不能再转换
            }
            
            if new_status not in valid_transitions.get(current_status, []):
                errors.append(f"不允许从 {current_status} 转换到 {new_status}")
            
            # 特殊情况警告
            if current_status == 'available' and new_status == 'waste':
                warnings.append("直接将可用余料标记为废料，请确认操作")
            
            if current_status == 'reserved' and new_status == 'available':
                warnings.append("释放预留余料，请确认相关任务已处理")
            
            return {
                'valid': len(errors) == 0,
                'errors': errors,
                'warnings': warnings
            }
            
        except Exception as e:
            logger.error(f"验证状态变更失败: {str(e)}")
            return {
                'valid': False,
                'errors': [f"验证过程出错: {str(e)}"],
                'warnings': []
            }
    
    def _validate_source_type(self, source_type: str) -> Dict[str, Any]:
        """验证来源类型"""
        errors = []
        warnings = []
        
        if not isinstance(source_type, str):
            errors.append("来源类型必须是字符串")
        elif source_type.strip() == '':
            errors.append("来源类型不能为空")
        elif source_type not in self.valid_source_types:
            errors.append(f"无效的来源类型: {source_type}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_remainder_status(self, status: str) -> Dict[str, Any]:
        """验证余料状态"""
        errors = []
        warnings = []
        
        if not isinstance(status, str):
            errors.append("状态必须是字符串")
        elif status.strip() == '':
            errors.append("状态不能为空")
        elif status not in self.valid_remainder_statuses:
            errors.append(f"无效的余料状态: {status}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_quality_condition(self, condition: str) -> Dict[str, Any]:
        """验证质量状况"""
        errors = []
        warnings = []
        
        if not isinstance(condition, str):
            errors.append("质量状况必须是字符串")
        elif condition.strip() == '':
            errors.append("质量状况不能为空")
        elif condition not in self.valid_quality_conditions:
            errors.append(f"无效的质量状况: {condition}")
        
        # 质量状况警告
        if condition == 'poor':
            warnings.append("质量状况较差，建议谨慎使用")
        elif condition == 'fair':
            warnings.append("质量状况一般，使用前请检查")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_remainder_business_rules(self, data: Dict[str, Any]) -> Dict[str, List[str]]:
        """验证余料业务规则"""
        errors = []
        warnings = []
        
        try:
            # 检查余料长度合理性
            if 'length' in data and data['length']:
                length = float(data['length'])
                if length < 100:  # 小于10cm
                    warnings.append(f"余料长度过短: {length}mm，可能不适合使用")
                elif length > 20000:  # 大于20m
                    warnings.append(f"余料长度过长: {length}mm，请确认测量准确")
            
            # 检查质量状况与存储时间的关系
            if 'quality_condition' in data and 'created_date' in data:
                try:
                    created_date = datetime.fromisoformat(str(data['created_date']).replace('Z', '+00:00'))
                    storage_days = (datetime.now() - created_date).days
                    
                    if storage_days > 365:  # 存储超过1年
                        if data['quality_condition'] in ['excellent', 'good']:
                            warnings.append(f"存储时间过长({storage_days}天)，建议重新检查质量状况")
                    
                    if storage_days > 1095:  # 存储超过3年
                        warnings.append(f"存储时间过长({storage_days}天)，建议进行质量检测")
                        
                except (ValueError, TypeError):
                    pass
            
            # 检查估算价值
            if all(k in data and data[k] for k in ['length', 'cross_section', 'quantity']):
                try:
                    # 简化的价值估算
                    dimensions = self.field_validator._parse_cross_section(data['cross_section'])
                    if dimensions:
                        estimated_weight = self._estimate_remainder_weight(dimensions, float(data['length']))
                        total_weight = estimated_weight * int(data['quantity']) / 1000  # 转换为吨
                        
                        # 假设余料价值为新钢材的70%
                        estimated_value = total_weight * 4000 * 0.7  # 4000元/吨 * 70%
                        
                        if estimated_value > 50000:  # 5万元
                            warnings.append(f"余料估算价值较高: {estimated_value:.0f}元，建议妥善保管")
                        elif estimated_value < 50:  # 50元
                            warnings.append(f"余料估算价值较低: {estimated_value:.0f}元，可考虑回收")
                            
                except (ValueError, TypeError, ZeroDivisionError):
                    pass
            
        except Exception as e:
            logger.warning(f"余料业务规则验证出错: {str(e)}")
        
        return {
            'errors': errors,
            'warnings': warnings
        }
    
    def _estimate_remainder_weight(self, dimensions: List[float], length: float) -> float:
        """估算余料重量"""
        try:
            # 钢材密度 7.85 g/cm³ = 7850 kg/m³
            density = 7850  # kg/m³
            
            # 计算截面积（假设为矩形）
            if len(dimensions) >= 2:
                area = dimensions[0] * dimensions[1]  # mm²
                if len(dimensions) >= 3:
                    # 如果有第三个尺寸，假设为壁厚（空心截面）
                    thickness = dimensions[2]
                    # 简化计算：外截面积 - 内截面积
                    inner_area = max(0, (dimensions[0] - 2*thickness) * (dimensions[1] - 2*thickness))
                    area = area - inner_area
                
                # 转换单位：mm² -> m²，mm -> m
                area_m2 = area / 1000000
                length_m = length / 1000
                
                # 计算重量：体积 × 密度
                volume_m3 = area_m2 * length_m
                weight_kg = volume_m3 * density
                
                return weight_kg
            
            return 0.0
            
        except Exception:
            return 0.0