# -*- coding: utf-8 -*-
"""
数据验证工具函数
"""

from typing import Dict, List, Any, Optional


def validate_required_fields(data: Dict[str, Any], required_fields: List[str]) -> Dict[str, str]:
    """
    验证必需字段
    
    Args:
        data: 要验证的数据字典
        required_fields: 必需字段列表
    
    Returns:
        Dict[str, str]: 验证错误字典，如果没有错误则返回空字典
    """
    errors = {}
    
    for field in required_fields:
        if field not in data or data[field] is None or data[field] == '':
            errors[field] = f'{field} 是必需字段'
    
    return errors


def validate_numeric_fields(data: Dict[str, Any], numeric_fields: List[str]) -> Dict[str, str]:
    """
    验证数值字段
    
    Args:
        data: 要验证的数据字典
        numeric_fields: 数值字段列表
    
    Returns:
        Dict[str, str]: 验证错误字典
    """
    errors = {}
    
    for field in numeric_fields:
        if field in data:
            try:
                float(data[field])
            except (ValueError, TypeError):
                errors[field] = f'{field} 必须是有效的数值'
    
    return errors


def validate_positive_fields(data: Dict[str, Any], positive_fields: List[str]) -> Dict[str, str]:
    """
    验证正数字段
    
    Args:
        data: 要验证的数据字典
        positive_fields: 正数字段列表
    
    Returns:
        Dict[str, str]: 验证错误字典
    """
    errors = {}
    
    for field in positive_fields:
        if field in data:
            try:
                value = float(data[field])
                if value <= 0:
                    errors[field] = f'{field} 必须是正数'
            except (ValueError, TypeError):
                pass  # 数值验证在其他地方处理
    
    return errors


def validate_string_length(data: Dict[str, Any], field: str, min_length: int = 0, max_length: Optional[int] = None) -> Optional[str]:
    """
    验证字符串长度
    
    Args:
        data: 要验证的数据字典
        field: 字段名
        min_length: 最小长度
        max_length: 最大长度
    
    Returns:
        Optional[str]: 错误消息，如果验证通过则返回None
    """
    if field not in data:
        return None
    
    value = str(data[field])
    
    if len(value) < min_length:
        return f'{field} 长度不能少于 {min_length} 个字符'
    
    if max_length and len(value) > max_length:
        return f'{field} 长度不能超过 {max_length} 个字符'
    
    return None