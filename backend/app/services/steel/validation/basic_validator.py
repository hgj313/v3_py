# -*- coding: utf-8 -*-
"""
基础验证器

负责钢材数据的基础字段验证，包括：
- 基本字段验证（名称、描述等）
- 尺寸验证（长度、宽度、厚度）
- 材料类型验证
- 数量验证
- 价格验证
"""

from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

class BasicValidator:
    """
    基础验证器类
    """
    
    # 有效材料类型
    VALID_MATERIAL_TYPES = {
        'Q235', 'Q345', 'Q390', 'Q420', 'Q460',
        '16Mn', '20#', '45#', '40Cr', '20CrMo',
        '304', '316', '316L', '321', '310S',
        'A36', 'A572', 'A992', 'A588'
    }
    
    # 尺寸限制
    SIZE_LIMITS = {
        'length': {'min': 0.1, 'max': 20000},  # mm
        'width': {'min': 0.1, 'max': 5000},    # mm
        'thickness': {'min': 0.1, 'max': 500}  # mm
    }
    
    # 重量限制
    WEIGHT_LIMITS = {
        'min': 0.001,  # kg
        'max': 50000   # kg
    }
    
    # 价格限制
    PRICE_LIMITS = {
        'min': 0.01,   # 元
        'max': 100000  # 元
    }
    
    def validate_basic_fields(self, data: Dict[str, Any], steel_type: str) -> Dict[str, Any]:
        """
        验证基本字段
        
        Args:
            data: 数据
            steel_type: 钢材类型
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        # 名称验证
        name = data.get('name')
        if not name:
            errors.append({
                'field': 'name',
                'message': '名称不能为空',
                'severity': 'critical'
            })
        elif len(name.strip()) < 2:
            errors.append({
                'field': 'name',
                'message': '名称长度不能少于2个字符',
                'severity': 'high'
            })
        elif len(name) > 100:
            errors.append({
                'field': 'name',
                'message': '名称长度不能超过100个字符',
                'severity': 'high'
            })
        
        # 描述验证（可选）
        description = data.get('description')
        if description and len(description) > 500:
            warnings.append({
                'field': 'description',
                'message': '描述过长，建议控制在500字符以内',
                'severity': 'low'
            })
        
        return {'errors': errors, 'warnings': warnings}
    
    def validate_dimensions(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证尺寸数据
        
        Args:
            data: 数据
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        # 长度验证
        length = data.get('length')
        if length is None:
            errors.append({
                'field': 'length',
                'message': '长度不能为空',
                'severity': 'critical'
            })
        elif not isinstance(length, (int, float)) or length <= 0:
            errors.append({
                'field': 'length',
                'message': '长度必须为正数',
                'severity': 'critical'
            })
        elif length < self.SIZE_LIMITS['length']['min']:
            errors.append({
                'field': 'length',
                'message': f'长度不能小于{self.SIZE_LIMITS["length"]["min"]}mm',
                'severity': 'high'
            })
        elif length > self.SIZE_LIMITS['length']['max']:
            errors.append({
                'field': 'length',
                'message': f'长度不能大于{self.SIZE_LIMITS["length"]["max"]}mm',
                'severity': 'high'
            })
        
        # 宽度验证（可选）
        width = data.get('width')
        if width is not None:
            if not isinstance(width, (int, float)) or width <= 0:
                errors.append({
                    'field': 'width',
                    'message': '宽度必须为正数',
                    'severity': 'high'
                })
            elif width < self.SIZE_LIMITS['width']['min']:
                errors.append({
                    'field': 'width',
                    'message': f'宽度不能小于{self.SIZE_LIMITS["width"]["min"]}mm',
                    'severity': 'high'
                })
            elif width > self.SIZE_LIMITS['width']['max']:
                errors.append({
                    'field': 'width',
                    'message': f'宽度不能大于{self.SIZE_LIMITS["width"]["max"]}mm',
                    'severity': 'high'
                })
        
        # 厚度验证（可选）
        thickness = data.get('thickness')
        if thickness is not None:
            if not isinstance(thickness, (int, float)) or thickness <= 0:
                errors.append({
                    'field': 'thickness',
                    'message': '厚度必须为正数',
                    'severity': 'high'
                })
            elif thickness < self.SIZE_LIMITS['thickness']['min']:
                errors.append({
                    'field': 'thickness',
                    'message': f'厚度不能小于{self.SIZE_LIMITS["thickness"]["min"]}mm',
                    'severity': 'high'
                })
            elif thickness > self.SIZE_LIMITS['thickness']['max']:
                errors.append({
                    'field': 'thickness',
                    'message': f'厚度不能大于{self.SIZE_LIMITS["thickness"]["max"]}mm',
                    'severity': 'high'
                })
        
        # 尺寸合理性检查
        if length and width and thickness:
            volume = length * width * thickness  # mm³
            if volume > 1e12:  # 1m³
                warnings.append({
                    'field': 'dimensions',
                    'message': '钢材体积过大，请确认尺寸是否正确',
                    'severity': 'medium'
                })
        
        return {'errors': errors, 'warnings': warnings}
    
    def validate_material_type(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证材料类型
        
        Args:
            data: 数据字典
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        material_type = data.get('material_grade') or data.get('material_type')
        
        if not material_type:
            errors.append({
                'field': 'material_type',
                'message': '材料类型不能为空',
                'severity': 'critical'
            })
        elif material_type not in self.VALID_MATERIAL_TYPES:
            warnings.append({
                'field': 'material_type',
                'message': f'材料类型 "{material_type}" 不在标准列表中，请确认是否正确',
                'severity': 'medium'
            })
        
        return {'errors': errors, 'warnings': warnings}
    
    def validate_quantity(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证数量
        
        Args:
            data: 数据字典
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        quantity = data.get('quantity')
        
        if quantity is None:
            errors.append({
                'field': 'quantity',
                'message': '数量不能为空',
                'severity': 'critical'
            })
        elif not isinstance(quantity, (int, float)) or quantity <= 0:
            errors.append({
                'field': 'quantity',
                'message': '数量必须为正数',
                'severity': 'critical'
            })
        elif quantity > 10000:
            warnings.append({
                'field': 'quantity',
                'message': '数量过大，请确认是否正确',
                'severity': 'medium'
            })
        
        return {'errors': errors, 'warnings': warnings}
    
    def validate_price(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证价格
        
        Args:
            data: 数据字典
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        price = data.get('unit_price')
        
        if price is None:
            warnings.append({
                'field': 'unit_price',
                'message': '未设置单价',
                'severity': 'low'
            })
        elif not isinstance(price, (int, float)) or price < 0:
            errors.append({
                'field': 'unit_price',
                'message': '单价不能为负数',
                'severity': 'high'
            })
        elif price < self.PRICE_LIMITS['min']:
            warnings.append({
                'field': 'unit_price',
                'message': f'单价过低（{price}元），请确认是否正确',
                'severity': 'medium'
            })
        elif price > self.PRICE_LIMITS['max']:
            warnings.append({
                'field': 'unit_price',
                'message': f'单价过高（{price}元），请确认是否正确',
                'severity': 'medium'
            })
        
        return {'errors': errors, 'warnings': warnings}