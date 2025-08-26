# -*- coding: utf-8 -*-
"""
钢材工具模块 - 兼容性包装器

此文件保持向后兼容性，实际功能已迁移到utils子模块中
"""

# 导入新的模块化工具类
from .utils import (
    CalculationUtils,
    ParsingUtils,
    OptimizationUtils,
    FormattingUtils,
    SteelUtils as NewSteelUtils
)

# 为了完全向后兼容，直接使用新的SteelUtils类
class SteelUtils(NewSteelUtils):
    """钢材工具类 - 兼容性包装器
    
    所有功能已迁移到utils子模块中，此类仅保持向后兼容性
    """
    pass