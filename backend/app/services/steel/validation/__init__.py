# -*- coding: utf-8 -*-
"""
钢材验证模块

提供钢材数据验证功能，包括：
- 基础字段验证
- 业务规则验证
- 兼容性验证
- 库存验证
"""

from .basic_validator import BasicValidator
from .business_validator import BusinessValidator
from .compatibility_validator import CompatibilityValidator
from .inventory_validator import InventoryValidator
from .steel_validation_service import SteelValidationService

# 为了向后兼容，创建SteelValidator别名
SteelValidator = SteelValidationService

__all__ = [
    'BasicValidator',
    'BusinessValidator', 
    'CompatibilityValidator',
    'InventoryValidator',
    'SteelValidationService',
    'SteelValidator'
]