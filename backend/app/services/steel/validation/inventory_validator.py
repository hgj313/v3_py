# -*- coding: utf-8 -*-
"""
库存验证器

负责钢材库存数据的验证，包括：
- 库存数量验证
- 位置信息验证
- 库存一致性检查
"""

from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

class InventoryValidator:
    """
    库存验证器类
    """
    
    def validate_inventory_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证库存数据
        
        Args:
            data: 数据
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        # 总数量验证
        total_quantity = data.get('total_quantity')
        if total_quantity is None:
            errors.append({
                'field': 'total_quantity',
                'message': '总数量不能为空',
                'severity': 'critical'
            })
        elif not isinstance(total_quantity, (int, float)) or total_quantity < 0:
            errors.append({
                'field': 'total_quantity',
                'message': '总数量不能为负数',
                'severity': 'critical'
            })
        
        # 可用数量验证
        available_quantity = data.get('available_quantity')
        if available_quantity is None:
            errors.append({
                'field': 'available_quantity',
                'message': '可用数量不能为空',
                'severity': 'critical'
            })
        elif not isinstance(available_quantity, (int, float)) or available_quantity < 0:
            errors.append({
                'field': 'available_quantity',
                'message': '可用数量不能为负数',
                'severity': 'critical'
            })
        elif total_quantity is not None and available_quantity > total_quantity:
            errors.append({
                'field': 'available_quantity',
                'message': '可用数量不能大于总数量',
                'severity': 'high'
            })
        
        # 预留数量验证
        reserved_quantity = data.get('reserved_quantity', 0)
        if reserved_quantity < 0:
            errors.append({
                'field': 'reserved_quantity',
                'message': '预留数量不能为负数',
                'severity': 'high'
            })
        
        # 库存一致性检查
        if (total_quantity is not None and available_quantity is not None and 
            reserved_quantity is not None):
            expected_available = total_quantity - reserved_quantity
            if abs(available_quantity - expected_available) > 0.001:
                warnings.append({
                    'field': 'inventory_consistency',
                    'message': '库存数量不一致，请检查总数量、可用数量和预留数量的关系',
                    'severity': 'medium'
                })
        
        return {'errors': errors, 'warnings': warnings}
    
    def validate_location(self, location: str) -> Dict[str, Any]:
        """
        验证位置信息
        
        Args:
            location: 位置
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        if not location:
            warnings.append({
                'field': 'location',
                'message': '未设置存储位置',
                'severity': 'low'
            })
        elif len(location) > 100:
            errors.append({
                'field': 'location',
                'message': '位置信息过长，不能超过100个字符',
                'severity': 'medium'
            })
        
        return {'errors': errors, 'warnings': warnings}
    
    def validate_stock_levels(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证库存水平
        
        Args:
            data: 库存数据
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        available_quantity = data.get('available_quantity', 0)
        total_quantity = data.get('total_quantity', 0)
        
        # 库存不足警告
        if available_quantity == 0:
            warnings.append({
                'field': 'available_quantity',
                'message': '库存已耗尽',
                'severity': 'high'
            })
        elif total_quantity > 0 and available_quantity / total_quantity < 0.1:
            warnings.append({
                'field': 'available_quantity',
                'message': '库存水平较低，建议及时补充',
                'severity': 'medium'
            })
        
        return {'errors': errors, 'warnings': warnings}
    
    def validate_reservation_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证预留数据
        
        Args:
            data: 预留数据
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        reserved_quantity = data.get('reserved_quantity', 0)
        available_quantity = data.get('available_quantity', 0)
        total_quantity = data.get('total_quantity', 0)
        
        # 预留数量合理性检查
        if reserved_quantity > total_quantity:
            errors.append({
                'field': 'reserved_quantity',
                'message': '预留数量不能超过总数量',
                'severity': 'critical'
            })
        
        if reserved_quantity > available_quantity + reserved_quantity:
            errors.append({
                'field': 'reserved_quantity',
                'message': '预留数量设置异常',
                'severity': 'high'
            })
        
        # 预留比例检查
        if total_quantity > 0 and reserved_quantity / total_quantity > 0.8:
            warnings.append({
                'field': 'reserved_quantity',
                'message': '预留比例过高，可能影响正常使用',
                'severity': 'medium'
            })
        
        return {'errors': errors, 'warnings': warnings}