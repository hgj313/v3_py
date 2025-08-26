# -*- coding: utf-8 -*-
"""
钢材计算工具模块

提供钢材相关的计算功能，包括重量、体积、表面积、成本等计算
"""

from typing import Dict, Any, List, Optional
import math
import logging

logger = logging.getLogger(__name__)

class CalculationUtils:
    """钢材计算工具类"""
    
    # 钢材密度表 (kg/dm³)
    STEEL_DENSITIES = {
        'Q235': 7.85,
        'Q345': 7.85,
        'Q390': 7.85,
        'Q420': 7.85,
        'Q460': 7.85,
        '16Mn': 7.85,
        '20#': 7.85,
        '45#': 7.85,
        '40Cr': 7.85,
        '20CrMo': 7.85,
        '304': 7.93,
        '316': 7.98,
        '316L': 7.98,
        '321': 7.90,
        '310S': 7.98,
        'A36': 7.85,
        'A572': 7.85,
        'A992': 7.85,
        'A588': 7.85
    }
    
    # 材料强度等级
    MATERIAL_STRENGTH = {
        'Q235': {'yield': 235, 'tensile': 375},
        'Q345': {'yield': 345, 'tensile': 470},
        'Q390': {'yield': 390, 'tensile': 490},
        'Q420': {'yield': 420, 'tensile': 520},
        'Q460': {'yield': 460, 'tensile': 550}
    }
    
    @staticmethod
    def calculate_weight(length: float, width: Optional[float] = None, 
                       thickness: Optional[float] = None, 
                       material_type: str = 'Q235') -> float:
        """
        计算钢材重量
        
        Args:
            length: 长度 (mm)
            width: 宽度 (mm)
            thickness: 厚度 (mm)
            material_type: 材料类型
            
        Returns:
            重量 (kg)
        """
        try:
            if not length or length <= 0:
                return 0.0
            
            # 获取材料密度
            density = CalculationUtils.STEEL_DENSITIES.get(material_type, 7.85)
            
            if width and thickness:
                # 板材：长×宽×厚×密度
                volume_dm3 = (length * width * thickness) / 1000000  # mm³ to dm³
                weight = volume_dm3 * density
            elif width:
                # 假设为扁钢，厚度默认为10mm
                default_thickness = 10
                volume_dm3 = (length * width * default_thickness) / 1000000
                weight = volume_dm3 * density
            else:
                # 假设为圆钢，直径为length的1/100
                diameter = max(10, length / 100)  # 最小直径10mm
                radius = diameter / 2
                volume_dm3 = (math.pi * radius * radius * length) / 1000000
                weight = volume_dm3 * density
            
            return round(weight, 3)
            
        except Exception as e:
            logger.error(f"计算重量失败: {str(e)}")
            return 0.0
    
    @staticmethod
    def calculate_volume(length: float, width: Optional[float] = None, 
                        thickness: Optional[float] = None) -> float:
        """
        计算钢材体积
        
        Args:
            length: 长度 (mm)
            width: 宽度 (mm)
            thickness: 厚度 (mm)
            
        Returns:
            体积 (dm³)
        """
        try:
            if not length or length <= 0:
                return 0.0
            
            if width and thickness:
                volume = (length * width * thickness) / 1000000  # mm³ to dm³
            elif width:
                # 假设厚度为10mm
                volume = (length * width * 10) / 1000000
            else:
                # 假设为圆钢
                diameter = max(10, length / 100)
                radius = diameter / 2
                volume = (math.pi * radius * radius * length) / 1000000
            
            return round(volume, 6)
            
        except Exception as e:
            logger.error(f"计算体积失败: {str(e)}")
            return 0.0
    
    @staticmethod
    def calculate_surface_area(length: float, width: Optional[float] = None, 
                             thickness: Optional[float] = None) -> float:
        """
        计算钢材表面积
        
        Args:
            length: 长度 (mm)
            width: 宽度 (mm)
            thickness: 厚度 (mm)
            
        Returns:
            表面积 (m²)
        """
        try:
            if not length or length <= 0:
                return 0.0
            
            if width and thickness:
                # 长方体表面积
                area = 2 * (length * width + length * thickness + width * thickness)
                area = area / 1000000  # mm² to m²
            elif width:
                # 假设厚度为10mm
                thickness = 10
                area = 2 * (length * width + length * thickness + width * thickness)
                area = area / 1000000
            else:
                # 假设为圆柱体
                diameter = max(10, length / 100)
                radius = diameter / 2
                area = 2 * math.pi * radius * (radius + length)
                area = area / 1000000
            
            return round(area, 6)
            
        except Exception as e:
            logger.error(f"计算表面积失败: {str(e)}")
            return 0.0
    
    @staticmethod
    def estimate_cost(length: float, width: Optional[float] = None, 
                     thickness: Optional[float] = None, 
                     material_type: str = 'Q235',
                     unit_price_per_kg: float = 5.0) -> float:
        """
        估算钢材成本
        
        Args:
            length: 长度 (mm)
            width: 宽度 (mm)
            thickness: 厚度 (mm)
            material_type: 材料类型
            unit_price_per_kg: 每公斤单价
            
        Returns:
            估算成本
        """
        try:
            weight = CalculationUtils.calculate_weight(length, width, thickness, material_type)
            cost = weight * unit_price_per_kg
            return round(cost, 2)
            
        except Exception as e:
            logger.error(f"估算成本失败: {str(e)}")
            return 0.0
    
    @staticmethod
    def calculate_utilization_rate(used_length: float, total_length: float) -> float:
        """
        计算利用率
        
        Args:
            used_length: 已使用长度
            total_length: 总长度
            
        Returns:
            利用率 (0-100)
        """
        try:
            if total_length <= 0:
                return 0.0
            
            rate = (used_length / total_length) * 100
            return round(min(100, max(0, rate)), 2)
            
        except Exception as e:
            logger.error(f"计算利用率失败: {str(e)}")
            return 0.0
    
    @staticmethod
    def calculate_waste_percentage(waste_weight: float, total_weight: float) -> float:
        """
        计算废料率
        
        Args:
            waste_weight: 废料重量
            total_weight: 总重量
            
        Returns:
            废料率 (0-100)
        """
        try:
            if total_weight <= 0:
                return 0.0
            
            rate = (waste_weight / total_weight) * 100
            return round(min(100, max(0, rate)), 2)
            
        except Exception as e:
            logger.error(f"计算废料率失败: {str(e)}")
            return 0.0
    
    @staticmethod
    def calculate_cutting_loss(original_length: float, cut_lengths: List[float], 
                             kerf_width: float = 3.0) -> Dict[str, Any]:
        """
        计算切割损耗
        
        Args:
            original_length: 原始长度 (mm)
            cut_lengths: 切割长度列表 (mm)
            kerf_width: 切缝宽度 (mm)
            
        Returns:
            切割损耗分析
        """
        try:
            if not cut_lengths:
                return {
                    'total_used': 0,
                    'total_waste': original_length,
                    'cutting_loss': 0,
                    'utilization_rate': 0,
                    'waste_rate': 100
                }
            
            # 计算总的切割长度
            total_cut_length = sum(cut_lengths)
            
            # 计算切缝损耗（每次切割产生一个切缝）
            cutting_loss = len(cut_lengths) * kerf_width
            
            # 计算总使用长度（包括切缝损耗）
            total_used = total_cut_length + cutting_loss
            
            # 计算剩余长度
            remaining_length = max(0, original_length - total_used)
            
            # 计算利用率
            utilization_rate = CalculationUtils.calculate_utilization_rate(total_cut_length, original_length)
            
            # 计算废料率
            waste_rate = (remaining_length + cutting_loss) / original_length * 100
            
            return {
                'original_length': original_length,
                'total_cut_length': total_cut_length,
                'cutting_loss': cutting_loss,
                'total_used': total_used,
                'remaining_length': remaining_length,
                'utilization_rate': utilization_rate,
                'waste_rate': round(waste_rate, 2),
                'cut_count': len(cut_lengths),
                'average_cut_length': round(total_cut_length / len(cut_lengths), 2) if cut_lengths else 0
            }
            
        except Exception as e:
            logger.error(f"计算切割损耗失败: {str(e)}")
            return {
                'total_used': 0,
                'total_waste': original_length,
                'cutting_loss': 0,
                'utilization_rate': 0,
                'waste_rate': 100,
                'error': str(e)
            }
    
    @staticmethod
    def validate_dimensions_compatibility(dim1: Dict[str, float], 
                                        dim2: Dict[str, float], 
                                        tolerance: float = 0.1) -> Dict[str, Any]:
        """
        验证尺寸兼容性
        
        Args:
            dim1: 第一个尺寸
            dim2: 第二个尺寸
            tolerance: 容差比例
            
        Returns:
            兼容性结果
        """
        try:
            compatibility = {
                'is_compatible': True,
                'issues': [],
                'compatibility_score': 100
            }
            
            # 检查长度
            length1 = dim1.get('length', 0)
            length2 = dim2.get('length', 0)
            
            if length1 > 0 and length2 > 0:
                length_diff = abs(length1 - length2) / max(length1, length2)
                if length_diff > tolerance:
                    compatibility['issues'].append(f"长度差异过大: {length_diff:.1%}")
                    compatibility['compatibility_score'] -= 30
            
            # 检查宽度
            width1 = dim1.get('width')
            width2 = dim2.get('width')
            
            if width1 and width2:
                width_diff = abs(width1 - width2) / max(width1, width2)
                if width_diff > tolerance:
                    compatibility['issues'].append(f"宽度差异过大: {width_diff:.1%}")
                    compatibility['compatibility_score'] -= 20
            
            # 检查厚度
            thickness1 = dim1.get('thickness')
            thickness2 = dim2.get('thickness')
            
            if thickness1 and thickness2:
                thickness_diff = abs(thickness1 - thickness2) / max(thickness1, thickness2)
                if thickness_diff > tolerance:
                    compatibility['issues'].append(f"厚度差异过大: {thickness_diff:.1%}")
                    compatibility['compatibility_score'] -= 20
            
            compatibility['is_compatible'] = len(compatibility['issues']) == 0
            compatibility['compatibility_score'] = max(0, compatibility['compatibility_score'])
            
            return compatibility
            
        except Exception as e:
            logger.error(f"验证尺寸兼容性失败: {str(e)}")
            return {
                'is_compatible': False,
                'issues': [f'验证失败: {str(e)}'],
                'compatibility_score': 0
            }
    
    @staticmethod
    def get_material_properties(material_type: str) -> Dict[str, Any]:
        """
        获取材料属性
        
        Args:
            material_type: 材料类型
            
        Returns:
            材料属性
        """
        try:
            properties = {
                'density': CalculationUtils.STEEL_DENSITIES.get(material_type, 7.85),
                'strength': CalculationUtils.MATERIAL_STRENGTH.get(material_type, {}),
                'category': CalculationUtils._get_material_category(material_type),
                'corrosion_resistance': CalculationUtils._get_corrosion_resistance(material_type),
                'weldability': CalculationUtils._get_weldability(material_type)
            }
            
            return properties
            
        except Exception as e:
            logger.error(f"获取材料属性失败: {str(e)}")
            return {
                'density': 7.85,
                'strength': {},
                'category': 'unknown',
                'corrosion_resistance': 'medium',
                'weldability': 'good'
            }
    
    @staticmethod
    def _get_material_category(material_type: str) -> str:
        """
        获取材料分类
        
        Args:
            material_type: 材料类型
            
        Returns:
            材料分类
        """
        if material_type.startswith('Q'):
            return 'carbon_steel'
        elif material_type in ['304', '316', '316L', '321', '310S']:
            return 'stainless_steel'
        elif material_type.startswith('A'):
            return 'structural_steel'
        elif material_type in ['16Mn', '20#', '45#', '40Cr', '20CrMo']:
            return 'alloy_steel'
        else:
            return 'other'
    
    @staticmethod
    def _get_corrosion_resistance(material_type: str) -> str:
        """
        获取耐腐蚀性
        
        Args:
            material_type: 材料类型
            
        Returns:
            耐腐蚀性等级
        """
        if material_type in ['304', '316', '316L', '321', '310S']:
            return 'excellent'
        elif material_type in ['Q420', 'Q460', 'A588']:
            return 'good'
        elif material_type in ['Q345', 'Q390', '40Cr', '20CrMo']:
            return 'medium'
        else:
            return 'low'
    
    @staticmethod
    def _get_weldability(material_type: str) -> str:
        """
        获取可焊性
        
        Args:
            material_type: 材料类型
            
        Returns:
            可焊性等级
        """
        if material_type in ['Q235', 'Q345', '16Mn', '20#']:
            return 'excellent'
        elif material_type in ['Q390', 'Q420', '304', '316']:
            return 'good'
        elif material_type in ['Q460', '45#', '40Cr']:
            return 'medium'
        else:
            return 'fair'