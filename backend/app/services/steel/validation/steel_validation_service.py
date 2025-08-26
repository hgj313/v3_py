# -*- coding: utf-8 -*-
"""
钢材验证服务

整合所有验证器，提供统一的钢材数据验证接口
"""

from typing import Dict, Any, List
import logging

from .basic_validator import BasicValidator
from .inventory_validator import InventoryValidator
from .business_validator import BusinessValidator
from .compatibility_validator import CompatibilityValidator

logger = logging.getLogger(__name__)

class SteelValidationService:
    """
    钢材验证服务类
    
    整合基础验证、库存验证、业务规则验证和兼容性验证
    """
    
    def __init__(self):
        self.basic_validator = BasicValidator()
        self.inventory_validator = InventoryValidator()
        self.business_validator = BusinessValidator()
        self.compatibility_validator = CompatibilityValidator()
    
    def validate_design_steel_data(self, steel_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证设计钢材数据
        
        Args:
            steel_data: 钢材数据
            
        Returns:
            验证结果
        """
        try:
            errors = []
            warnings = []
            
            # 基础字段验证
            basic_result = self.basic_validator.validate_basic_fields(steel_data, 'design')
            errors.extend(basic_result['errors'])
            warnings.extend(basic_result['warnings'])
            
            # 尺寸验证
            dimension_result = self.basic_validator.validate_dimensions(steel_data)
            errors.extend(dimension_result['errors'])
            warnings.extend(dimension_result['warnings'])
            
            # 材料类型验证
            material_result = self.basic_validator.validate_material_type(steel_data)
            errors.extend(material_result['errors'])
            warnings.extend(material_result['warnings'])
            
            # 数量验证
            quantity_result = self.basic_validator.validate_quantity(steel_data)
            errors.extend(quantity_result['errors'])
            warnings.extend(quantity_result['warnings'])
            
            # 价格验证
            price_result = self.basic_validator.validate_price(steel_data)
            errors.extend(price_result['errors'])
            warnings.extend(price_result['warnings'])
            
            # 设计钢材不需要库存验证，只进行位置验证（可选）
            # 位置验证（可选，仅作为警告）
            location_result = self.inventory_validator.validate_location(steel_data.get('location', ''))
            # 对于设计钢材，位置信息只作为警告，不作为错误
            warnings.extend(location_result['errors'])  # 将位置错误降级为警告
            warnings.extend(location_result['warnings'])
            
            # 设计钢材业务规则验证
            business_result = self.business_validator.validate_design_steel_business_rules(steel_data)
            errors.extend(business_result['errors'])
            warnings.extend(business_result['warnings'])
            
            # 生成验证摘要
            is_valid = len(errors) == 0
            
            return {
                'is_valid': is_valid,
                'errors': errors,
                'warnings': warnings,
                'summary': {
                    'total_errors': len(errors),
                    'total_warnings': len(warnings),
                    'validation_status': 'passed' if is_valid else 'failed'
                }
            }
            
        except Exception as e:
            logger.error(f"验证设计钢材数据失败: {str(e)}")
            return {
                'is_valid': False,
                'errors': {'validation_error': f'验证过程出错: {str(e)}'},
                'warnings': {},
                'summary': {
                    'total_errors': 1,
                    'total_warnings': 0,
                    'validation_status': 'error'
                }
            }
    
    def validate_module_steel_data(self, steel_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证模块钢材数据
        
        Args:
            steel_data: 钢材数据
            
        Returns:
            验证结果
        """
        try:
            errors = []
            warnings = []
            
            # 基础字段验证
            basic_result = self.basic_validator.validate_basic_fields(steel_data, 'module')
            errors.extend(basic_result['errors'])
            warnings.extend(basic_result['warnings'])
            
            # 尺寸验证
            dimension_result = self.basic_validator.validate_dimensions(steel_data)
            errors.extend(dimension_result['errors'])
            warnings.extend(dimension_result['warnings'])
            
            # 材料类型验证
            material_result = self.basic_validator.validate_material_type(steel_data)
            errors.extend(material_result['errors'])
            warnings.extend(material_result['warnings'])
            
            # 数量验证
            quantity_result = self.basic_validator.validate_quantity(steel_data)
            errors.extend(quantity_result['errors'])
            warnings.extend(quantity_result['warnings'])
            
            # 价格验证
            price_result = self.basic_validator.validate_price(steel_data)
            errors.extend(price_result['errors'])
            warnings.extend(price_result['warnings'])
            
            # 库存数据验证
            inventory_result = self.inventory_validator.validate_inventory_data(steel_data)
            errors.extend(inventory_result['errors'])
            warnings.extend(inventory_result['warnings'])
            
            # 位置验证
            location_result = self.inventory_validator.validate_location(steel_data.get('location', ''))
            errors.extend(location_result['errors'])
            warnings.extend(location_result['warnings'])
            
            # 模块钢材业务规则验证
            business_result = self.business_validator.validate_module_steel_business_rules(steel_data)
            errors.extend(business_result['errors'])
            warnings.extend(business_result['warnings'])
            
            # 生成验证摘要
            is_valid = len(errors) == 0
            
            return {
                'is_valid': is_valid,
                'errors': errors,
                'warnings': warnings,
                'summary': {
                    'total_errors': len(errors),
                    'total_warnings': len(warnings),
                    'validation_status': 'passed' if is_valid else 'failed'
                }
            }
            
        except Exception as e:
            logger.error(f"验证模块钢材数据失败: {str(e)}")
            return {
                'is_valid': False,
                'errors': {'validation_error': f'验证过程出错: {str(e)}'},
                'warnings': {},
                'summary': {
                    'total_errors': 1,
                    'total_warnings': 0,
                    'validation_status': 'error'
                }
            }
    
    def validate_batch_data(self, batch_data: List[Dict[str, Any]], 
                          steel_type: str = 'design') -> Dict[str, Any]:
        """
        批量验证钢材数据
        
        Args:
            batch_data: 钢材数据列表
            steel_type: 钢材类型 ('design' 或 'module')
            
        Returns:
            批量验证结果
        """
        try:
            results = []
            total_errors = 0
            total_warnings = 0
            
            for i, steel_data in enumerate(batch_data):
                if steel_type == 'design':
                    result = self.validate_design_steel_data(steel_data)
                else:
                    result = self.validate_module_steel_data(steel_data)
                
                result['index'] = i
                result['steel_name'] = steel_data.get('name', f'钢材{i+1}')
                results.append(result)
                
                total_errors += result['summary']['total_errors']
                total_warnings += result['summary']['total_warnings']
            
            # 兼容性检查
            compatibility_result = self.compatibility_validator.batch_compatibility_check(batch_data)
            
            return {
                'batch_valid': total_errors == 0,
                'individual_results': results,
                'compatibility_check': compatibility_result,
                'summary': {
                    'total_steels': len(batch_data),
                    'valid_steels': sum(1 for r in results if r['is_valid']),
                    'total_errors': total_errors,
                    'total_warnings': total_warnings,
                    'overall_compatible': compatibility_result['overall_compatible']
                }
            }
            
        except Exception as e:
            logger.error(f"批量验证钢材数据失败: {str(e)}")
            return {
                'batch_valid': False,
                'individual_results': [],
                'compatibility_check': {'overall_compatible': False},
                'summary': {
                    'total_steels': len(batch_data) if batch_data else 0,
                    'valid_steels': 0,
                    'total_errors': 1,
                    'total_warnings': 0,
                    'overall_compatible': False
                },
                'error': f'批量验证过程出错: {str(e)}'
            }
    
    def check_steel_usage(self, steel_id: str) -> Dict[str, Any]:
        """
        检查钢材使用状态
        
        Args:
            steel_id: 钢材ID
            
        Returns:
            使用状态检查结果
        """
        return self.business_validator.check_steel_usage(steel_id)
    
    def validate_steel_compatibility(self, steel1_data: Dict[str, Any], 
                                   steel2_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证两个钢材的兼容性
        
        Args:
            steel1_data: 第一个钢材数据
            steel2_data: 第二个钢材数据
            
        Returns:
            兼容性验证结果
        """
        return self.compatibility_validator.validate_steel_compatibility(steel1_data, steel2_data)
    
    def get_validation_rules(self) -> Dict[str, Any]:
        """
        获取验证规则信息
        
        Returns:
            验证规则信息
        """
        return {
            'material_types': self.basic_validator.VALID_MATERIAL_TYPES,
            'size_limits': {
                'min_length': self.basic_validator.MIN_LENGTH,
                'max_length': self.basic_validator.MAX_LENGTH,
                'min_width': self.basic_validator.MIN_WIDTH,
                'max_width': self.basic_validator.MAX_WIDTH,
                'min_thickness': self.basic_validator.MIN_THICKNESS,
                'max_thickness': self.basic_validator.MAX_THICKNESS
            },
            'weight_limits': {
                'min_weight': self.basic_validator.MIN_WEIGHT,
                'max_weight': self.basic_validator.MAX_WEIGHT
            },
            'price_limits': {
                'min_price': self.basic_validator.MIN_PRICE,
                'max_price': self.basic_validator.MAX_PRICE
            },
            'material_compatibility': self.compatibility_validator.MATERIAL_COMPATIBILITY
        }
    
    def validate_design_steel(self, steel_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证设计钢材数据 (为了向后兼容)
        
        Args:
            steel_data: 钢材数据
            
        Returns:
            验证结果
        """
        result = self.validate_design_steel_data(steel_data)
        # 转换字段名以保持兼容性
        return {
            'valid': result['is_valid'],
            'errors': result['errors'],
            'warnings': result['warnings'],
            'summary': result['summary']
        }
    
    def validate_steel_for_optimization(self, steel_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证钢材是否适合优化
        
        Args:
            steel_data: 钢材数据
            
        Returns:
            优化适用性验证结果
        """
        try:
            # 基础验证
            if steel_data.get('type') == 'design':
                basic_result = self.validate_design_steel_data(steel_data)
            else:
                basic_result = self.validate_module_steel_data(steel_data)
            
            if not basic_result['is_valid']:
                return {
                    'suitable_for_optimization': False,
                    'reason': '基础数据验证失败',
                    'validation_result': basic_result
                }
            
            # 检查使用状态
            steel_id = steel_data.get('id')
            if steel_id:
                usage_result = self.check_steel_usage(steel_id)
                if usage_result.get('in_use', False):
                    return {
                        'suitable_for_optimization': False,
                        'reason': '钢材正在使用中',
                        'usage_details': usage_result
                    }
            
            # 检查库存状态
            available_quantity = steel_data.get('available_quantity', 0)
            if available_quantity <= 0:
                return {
                    'suitable_for_optimization': False,
                    'reason': '可用库存不足',
                    'available_quantity': available_quantity
                }
            
            return {
                'suitable_for_optimization': True,
                'validation_result': basic_result,
                'available_quantity': available_quantity
            }
            
        except Exception as e:
            logger.error(f"验证钢材优化适用性失败: {str(e)}")
            return {
                'suitable_for_optimization': False,
                'reason': f'验证过程出错: {str(e)}'
            }