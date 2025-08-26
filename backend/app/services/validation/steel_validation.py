# -*- coding: utf-8 -*-
"""
钢材验证服务
提供钢材数据验证功能
"""

import logging
from typing import Dict, List, Any, Optional

from .field_validation import FieldValidationService

logger = logging.getLogger(__name__)


class SteelValidationService:
    """钢材验证服务类"""
    
    def __init__(self):
        self.field_validator = FieldValidationService()
    
    def validate_design_steel(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证设计钢材数据"""
        errors = []
        warnings = []
        
        try:
            # 必填字段验证 - 使用实际API字段名
            required_fields = ['name', 'material_type', 'length', 'width', 'thickness', 'quantity']
            for field in required_fields:
                if field not in data or data[field] is None:
                    errors.append(f"缺少必填字段: {field}")
                elif str(data[field]).strip() == '':
                    errors.append(f"字段不能为空: {field}")
            
            # 材料验证
            if 'material_type' in data and data['material_type']:
                material_result = self.field_validator._validate_material_grade(data['material_type'])
                if not material_result['valid']:
                    errors.extend(material_result['errors'])
                warnings.extend(material_result['warnings'])
            
            # 尺寸验证
            if 'width' in data and data['width'] is not None:
                width_result = self.field_validator._validate_length(data['width'])
                if not width_result['valid']:
                    errors.extend(width_result['errors'])
                warnings.extend(width_result['warnings'])
                    
            if 'thickness' in data and data['thickness'] is not None:
                thickness_result = self.field_validator._validate_length(data['thickness'])
                if not thickness_result['valid']:
                    errors.extend(thickness_result['errors'])
                warnings.extend(thickness_result['warnings'])
            
            # 长度验证
            if 'length' in data and data['length'] is not None:
                length_result = self.field_validator._validate_length(data['length'])
                if not length_result['valid']:
                    errors.extend(length_result['errors'])
                warnings.extend(length_result['warnings'])
            
            # 数量验证
            if 'quantity' in data and data['quantity'] is not None:
                quantity_result = self.field_validator._validate_quantity(data['quantity'])
                if not quantity_result['valid']:
                    errors.extend(quantity_result['errors'])
                warnings.extend(quantity_result['warnings'])
            
            # 材质等级验证
            if 'material_grade' in data and data['material_grade']:
                grade_result = self.field_validator._validate_material_grade(data['material_grade'])
                if not grade_result['valid']:
                    errors.extend(grade_result['errors'])
                warnings.extend(grade_result['warnings'])
            
            # 质量等级验证
            if 'quality_grade' in data and data['quality_grade']:
                quality_result = self.field_validator._validate_quality_grade(data['quality_grade'])
                if not quality_result['valid']:
                    errors.extend(quality_result['errors'])
                warnings.extend(quality_result['warnings'])
            
            # 重量验证
            if 'weight' in data and data['weight'] is not None:
                weight_result = self.field_validator._validate_weight(data['weight'])
                if not weight_result['valid']:
                    errors.extend(weight_result['errors'])
                warnings.extend(weight_result['warnings'])
            
            # 单价验证
            if 'unit_price' in data and data['unit_price'] is not None:
                price_result = self.field_validator._validate_unit_price(data['unit_price'])
                if not price_result['valid']:
                    errors.extend(price_result['errors'])
                warnings.extend(price_result['warnings'])
            
            # 业务逻辑验证
            business_result = self._validate_design_steel_business_rules(data)
            errors.extend(business_result['errors'])
            warnings.extend(business_result['warnings'])
            
            return {
                'valid': len(errors) == 0,
                'errors': errors,
                'warnings': warnings
            }
            
        except Exception as e:
            logger.error(f"验证设计钢材数据失败: {str(e)}")
            return {
                'valid': False,
                'errors': [f"验证过程出错: {str(e)}"],
                'warnings': []
            }
    
    def validate_module_steel(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证模块钢材数据"""
        errors = []
        warnings = []
        
        try:
            # 基础验证（与设计钢材相同）
            base_result = self.validate_design_steel(data)
            errors.extend(base_result['errors'])
            warnings.extend(base_result['warnings'])
            
            # 模块钢材特有字段验证
            if 'location' in data and data['location']:
                location_result = self.field_validator._validate_location(data['location'])
                if not location_result['valid']:
                    errors.extend(location_result['errors'])
                warnings.extend(location_result['warnings'])
            
            if 'supplier' in data and data['supplier']:
                supplier_result = self.field_validator._validate_supplier(data['supplier'])
                if not supplier_result['valid']:
                    errors.extend(supplier_result['errors'])
                warnings.extend(supplier_result['warnings'])
            
            if 'purchase_date' in data and data['purchase_date']:
                date_result = self.field_validator._validate_date(data['purchase_date'])
                if not date_result['valid']:
                    errors.extend(date_result['errors'])
                warnings.extend(date_result['warnings'])
            
            # 库存状态验证
            if 'is_available' in data:
                if not isinstance(data['is_available'], bool):
                    errors.append("is_available 必须是布尔值")
            
            if 'reserved_quantity' in data and data['reserved_quantity'] is not None:
                reserved_result = self._validate_reserved_quantity(
                    data['reserved_quantity'], 
                    data.get('quantity', 0)
                )
                if not reserved_result['valid']:
                    errors.extend(reserved_result['errors'])
                warnings.extend(reserved_result['warnings'])
            
            return {
                'valid': len(errors) == 0,
                'errors': errors,
                'warnings': warnings
            }
            
        except Exception as e:
            logger.error(f"验证模块钢材数据失败: {str(e)}")
            return {
                'valid': False,
                'errors': [f"验证过程出错: {str(e)}"],
                'warnings': []
            }
    
    def _validate_design_steel_business_rules(self, data: Dict[str, Any]) -> Dict[str, List[str]]:
        """验证设计钢材业务规则"""
        errors = []
        warnings = []
        
        try:
            # 检查长度与尺寸的合理性
            if 'length' in data and 'width' in data and 'thickness' in data:
                length = float(data['length'])
                width = float(data['width'])
                thickness = float(data['thickness'])
                
                # 检查长细比
                min_dimension = min(width, thickness)
                if length / min_dimension > 300:  # 长细比过大
                    warnings.append(f"长细比过大: {length / min_dimension:.1f}")
                
                # 估算重量并检查合理性（简化计算）
                if 'weight' in data and data['weight']:
                    # 钢材密度约为7.85 g/cm³
                    estimated_weight = (length * width * thickness * 7.85) / 1000000  # 转换为kg
                    actual_weight = float(data['weight'])
                    weight_diff = abs(actual_weight - estimated_weight) / max(estimated_weight, 1)
                    if weight_diff > 0.2:  # 重量差异超过20%
                        warnings.append(f"重量与估算值差异较大: 实际{actual_weight}kg, 估算{estimated_weight:.1f}kg")
            
            # 检查单价合理性
            if 'unit_price' in data and 'weight' in data and 'quantity' in data:
                try:
                    unit_price = float(data['unit_price'])
                    weight = float(data['weight'])
                    quantity = int(data['quantity'])
                    
                    total_weight = weight * quantity / 1000  # 转换为吨
                    total_value = unit_price * total_weight
                    
                    if total_value > 1000000:  # 100万元
                        warnings.append(f"总价值过高: {total_value:.0f} 元")
                    elif total_value < 100:  # 100元
                        warnings.append(f"总价值过低: {total_value:.0f} 元")
                        
                except (ValueError, TypeError, ZeroDivisionError):
                    pass
            
        except Exception as e:
            logger.warning(f"设计钢材业务规则验证出错: {str(e)}")
        
        return {
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_reserved_quantity(self, reserved, total):
        """验证预留数量"""
        errors = []
        warnings = []
        
        try:
            reserved_val = int(reserved)
            total_val = int(total)
            
            if reserved_val < 0:
                errors.append("预留数量不能为负数")
            elif reserved_val > total_val:
                errors.append("预留数量不能超过总数量")
            elif reserved_val == total_val:
                warnings.append("全部数量已预留")
            
        except (ValueError, TypeError):
            errors.append("预留数量必须是有效整数")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _estimate_steel_weight(self, dimensions: List[float], length: float) -> float:
        """估算钢材重量（简化计算）"""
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