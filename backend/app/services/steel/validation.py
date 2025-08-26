# -*- coding: utf-8 -*-
"""
钢材验证服务 - 重构版本

使用模块化验证器提供钢材数据验证功能
"""

from typing import Dict, Any, List
import logging

from .validation import SteelValidationService as ModularSteelValidationService

logger = logging.getLogger(__name__)

# 为了保持向后兼容性，创建一个包装类
class SteelValidationService:
    """
    钢材验证服务类 - 兼容性包装器
    
    使用新的模块化验证器，保持原有接口不变
    """
    
    def __init__(self):
        self._service = ModularSteelValidationService()
        
        # 保持原有常量的兼容性
        self.VALID_MATERIAL_TYPES = self._service.basic_validator.VALID_MATERIAL_TYPES
        self.SIZE_LIMITS = {
            'length': {'min': self._service.basic_validator.MIN_LENGTH, 'max': self._service.basic_validator.MAX_LENGTH},
            'width': {'min': self._service.basic_validator.MIN_WIDTH, 'max': self._service.basic_validator.MAX_WIDTH},
            'thickness': {'min': self._service.basic_validator.MIN_THICKNESS, 'max': self._service.basic_validator.MAX_THICKNESS}
        }
        self.WEIGHT_LIMITS = {
            'min': self._service.basic_validator.MIN_WEIGHT,
            'max': self._service.basic_validator.MAX_WEIGHT
        }
        self.PRICE_LIMITS = {
            'min': self._service.basic_validator.MIN_PRICE,
            'max': self._service.basic_validator.MAX_PRICE
        }
    
    def validate_design_steel_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证设计钢材数据
        
        Args:
            data: 设计钢材数据
            
        Returns:
            验证结果
        """
        return self._service.validate_design_steel_data(data)
    
    def validate_module_steel_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证模块钢材数据
        
        Args:
            data: 模块钢材数据
            
        Returns:
            验证结果
        """
        return self._service.validate_module_steel_data(data)
    
    def validate_batch_data(self, data_list: List[Dict[str, Any]], 
                          steel_type: str) -> Dict[str, Any]:
        """
        批量验证钢材数据
        
        Args:
            data_list: 钢材数据列表
            steel_type: 钢材类型 ('design' 或 'module')
            
        Returns:
            批量验证结果
        """
        return self._service.validate_batch_data(data_list, steel_type)
    
    def check_steel_in_use(self, steel_id: int, steel_type: str) -> Dict[str, Any]:
        """
        检查钢材是否正在使用中
        
        Args:
            steel_id: 钢材ID
            steel_type: 钢材类型 ('design' 或 'module')
            
        Returns:
            使用状态检查结果
        """
        return self._service.check_steel_in_use(steel_id, steel_type)
    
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
        return self._service.validate_steel_compatibility(steel1_data, steel2_data)
    
    # 为了保持向后兼容性，保留一些关键的私有方法
    # 这些方法现在委托给新的模块化验证器
    
    def _validate_basic_fields(self, data: Dict[str, Any], steel_type: str) -> Dict[str, Any]:
        """验证基本字段 - 兼容性方法"""
        return self._service.basic_validator.validate_basic_fields(data, steel_type)
    
    def _validate_dimensions(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证尺寸数据 - 兼容性方法"""
        return self._service.basic_validator.validate_dimensions(data)
    
    def _validate_material_type(self, material_type: str) -> Dict[str, Any]:
        """验证材料类型 - 兼容性方法"""
        return self._service.basic_validator.validate_material_type(material_type)
    
    def _validate_quantity(self, quantity: Any) -> Dict[str, Any]:
        """验证数量 - 兼容性方法"""
        return self._service.basic_validator.validate_quantity(quantity)
    
    def _validate_price(self, price: Any) -> Dict[str, Any]:
        """验证价格 - 兼容性方法"""
        return self._service.basic_validator.validate_price(price)