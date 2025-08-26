# -*- coding: utf-8 -*-
"""
余料工具服务
提供余料相关的计算、格式化和数据处理功能
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import math
import json

from app.models.remainder import Remainder

logger = logging.getLogger(__name__)


class RemainderUtilsService:
    """余料工具服务类"""
    
    def __init__(self):
        # 材料密度表 (kg/m³)
        self.MATERIAL_DENSITIES = {
            'Q235': 7850,
            'Q345': 7850,
            'Q390': 7850,
            'Q420': 7850,
            'Q460': 7850,
            '16Mn': 7850,
            '20#': 7850,
            '45#': 7850,
            '40Cr': 7850,
            '20CrMo': 7850,
            '304': 8000,
            '316': 8000,
            '321': 8000,
            '310S': 8000,
            '2205': 7800
        }
        
        # 材料属性
        self.MATERIAL_PROPERTIES = {
            'Q235': {'strength': 235, 'category': 'carbon_steel'},
            'Q345': {'strength': 345, 'category': 'carbon_steel'},
            'Q390': {'strength': 390, 'category': 'carbon_steel'},
            'Q420': {'strength': 420, 'category': 'carbon_steel'},
            'Q460': {'strength': 460, 'category': 'carbon_steel'},
            '304': {'strength': 520, 'category': 'stainless_steel'},
            '316': {'strength': 520, 'category': 'stainless_steel'},
            '321': {'strength': 520, 'category': 'stainless_steel'}
        }
    
    def calculate_weight(self, length: float, width: float, thickness: float, 
                       material_type: str) -> float:
        """计算重量"""
        try:
            # 转换为米
            length_m = length / 1000
            width_m = width / 1000
            thickness_m = thickness / 1000
            
            # 计算体积 (m³)
            volume = length_m * width_m * thickness_m
            
            # 获取密度
            density = self.MATERIAL_DENSITIES.get(material_type, 7850)
            
            # 计算重量 (kg)
            weight = volume * density
            
            return round(weight, 3)
            
        except Exception as e:
            logger.error(f"计算重量失败: {str(e)}")
            return 0.0
    
    def calculate_volume(self, length: float, width: float, thickness: float) -> float:
        """计算体积 (立方厘米)"""
        try:
            volume = length * width * thickness / 1000  # 转换为立方厘米
            return round(volume, 2)
        except Exception as e:
            logger.error(f"计算体积失败: {str(e)}")
            return 0.0
    
    def calculate_surface_area(self, length: float, width: float, thickness: float) -> float:
        """计算表面积 (平方厘米)"""
        try:
            # 计算六个面的面积
            area1 = length * width * 2  # 上下面
            area2 = length * thickness * 2  # 前后面
            area3 = width * thickness * 2  # 左右面
            
            total_area = (area1 + area2 + area3) / 100  # 转换为平方厘米
            return round(total_area, 2)
        except Exception as e:
            logger.error(f"计算表面积失败: {str(e)}")
            return 0.0
    
    def calculate_total_value(self, quantity: float, unit_price: float) -> float:
        """计算总价值"""
        try:
            return round(quantity * unit_price, 2)
        except Exception as e:
            logger.error(f"计算总价值失败: {str(e)}")
            return 0.0
    
    def format_dimensions(self, length: float, width: float, thickness: float) -> str:
        """格式化尺寸显示"""
        try:
            return f"{length}×{width}×{thickness}mm"
        except Exception as e:
            logger.error(f"格式化尺寸失败: {str(e)}")
            return "未知尺寸"
    
    def parse_dimensions(self, dimension_str: str) -> Tuple[float, float, float]:
        """解析尺寸字符串"""
        try:
            # 支持多种分隔符
            dimension_str = dimension_str.replace('×', 'x').replace('*', 'x').replace('X', 'x')
            dimension_str = dimension_str.replace('mm', '').replace('MM', '')
            
            parts = dimension_str.split('x')
            if len(parts) == 3:
                length = float(parts[0].strip())
                width = float(parts[1].strip())
                thickness = float(parts[2].strip())
                return length, width, thickness
            else:
                raise ValueError("尺寸格式不正确")
                
        except Exception as e:
            logger.error(f"解析尺寸失败: {str(e)}")
            return 0.0, 0.0, 0.0
    
    def calculate_utilization_rate(self, used_volume: float, total_volume: float) -> float:
        """计算利用率"""
        try:
            if total_volume == 0:
                return 0.0
            return round((used_volume / total_volume) * 100, 2)
        except Exception as e:
            logger.error(f"计算利用率失败: {str(e)}")
            return 0.0
    
    def calculate_waste_percentage(self, design_volume: float, remainder_volume: float) -> float:
        """计算浪费百分比"""
        try:
            if remainder_volume == 0:
                return 100.0
            
            waste_volume = remainder_volume - design_volume
            waste_percentage = (waste_volume / remainder_volume) * 100
            return max(0.0, round(waste_percentage, 2))
        except Exception as e:
            logger.error(f"计算浪费百分比失败: {str(e)}")
            return 0.0
    
    def get_material_properties(self, material_type: str) -> Dict[str, Any]:
        """获取材料属性"""
        return self.MATERIAL_PROPERTIES.get(material_type, {
            'strength': 0,
            'category': 'unknown'
        })
    
    def calculate_cutting_loss(self, original_length: float, cut_length: float, 
                              kerf_width: float = 3.0) -> float:
        """计算切割损耗"""
        try:
            # 计算切割次数
            cuts_needed = math.ceil(original_length / cut_length) - 1
            
            # 计算总损耗长度
            total_loss = cuts_needed * kerf_width
            
            return round(total_loss, 2)
        except Exception as e:
            logger.error(f"计算切割损耗失败: {str(e)}")
            return 0.0
    
    def optimize_cutting_plan(self, remainder_length: float, required_lengths: List[float]) -> Dict[str, Any]:
        """优化切割方案"""
        try:
            # 简单的一维装箱算法
            required_lengths.sort(reverse=True)  # 从大到小排序
            
            used_length = 0
            cutting_plan = []
            
            for length in required_lengths:
                if used_length + length <= remainder_length:
                    cutting_plan.append(length)
                    used_length += length
            
            waste_length = remainder_length - used_length
            utilization_rate = (used_length / remainder_length) * 100
            
            return {
                'cutting_plan': cutting_plan,
                'used_length': used_length,
                'waste_length': waste_length,
                'utilization_rate': round(utilization_rate, 2),
                'cuts_needed': len(cutting_plan)
            }
            
        except Exception as e:
            logger.error(f"优化切割方案失败: {str(e)}")
            return {
                'cutting_plan': [],
                'used_length': 0,
                'waste_length': remainder_length,
                'utilization_rate': 0,
                'cuts_needed': 0
            }
    
    def generate_remainder_code(self, material_type: str, dimensions: Tuple[float, float, float], 
                               location: str = None) -> str:
        """生成余料编码"""
        try:
            length, width, thickness = dimensions
            
            # 生成基础编码
            code_parts = [
                'R',  # Remainder前缀
                material_type[:3],  # 材料类型前3位
                f"{int(length):04d}",  # 长度4位
                f"{int(width):04d}",  # 宽度4位
                f"{int(thickness):03d}"  # 厚度3位
            ]
            
            # 添加位置编码（如果有）
            if location:
                location_code = location.replace('区', '').replace('排', '').replace('列', '')
                location_code = ''.join(filter(str.isalnum, location_code))
                code_parts.append(location_code[:3])
            
            # 添加时间戳后缀
            timestamp = datetime.now().strftime('%m%d')
            code_parts.append(timestamp)
            
            return '-'.join(code_parts)
            
        except Exception as e:
            logger.error(f"生成余料编码失败: {str(e)}")
            return f"R-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    def calculate_aging_score(self, created_at: datetime) -> float:
        """计算老化分数 (0-100, 分数越高表示越老)"""
        try:
            if not created_at:
                return 0.0
            
            days_old = (datetime.now() - created_at).days
            
            # 分数计算：30天内为0分，365天为100分
            if days_old <= 30:
                return 0.0
            elif days_old >= 365:
                return 100.0
            else:
                # 线性增长
                score = ((days_old - 30) / (365 - 30)) * 100
                return round(score, 2)
                
        except Exception as e:
            logger.error(f"计算老化分数失败: {str(e)}")
            return 0.0
    
    def format_remainder_summary(self, remainder: Remainder) -> Dict[str, Any]:
        """格式化余料摘要"""
        try:
            weight = self.calculate_weight(
                remainder.length, remainder.width, remainder.thickness, 
                remainder.material_type
            )
            
            volume = self.calculate_volume(
                remainder.length, remainder.width, remainder.thickness
            )
            
            total_value = self.calculate_total_value(
                remainder.quantity, remainder.unit_price or 0
            )
            
            aging_score = self.calculate_aging_score(remainder.created_at)
            
            return {
                'id': remainder.id,
                'code': remainder.code,
                'material_type': remainder.material_type,
                'dimensions': self.format_dimensions(
                    remainder.length, remainder.width, remainder.thickness
                ),
                'quantity': remainder.quantity,
                'weight': weight,
                'volume': volume,
                'unit_price': remainder.unit_price or 0,
                'total_value': total_value,
                'status': remainder.status,
                'location': remainder.location,
                'aging_score': aging_score,
                'created_at': remainder.created_at.isoformat() if remainder.created_at else None
            }
            
        except Exception as e:
            logger.error(f"格式化余料摘要失败: {str(e)}")
            return {
                'id': remainder.id if remainder else None,
                'error': f"格式化失败: {str(e)}"
            }
    
    def validate_dimension_compatibility(self, design_dims: Tuple[float, float, float], 
                                       remainder_dims: Tuple[float, float, float]) -> bool:
        """验证尺寸兼容性"""
        try:
            design_length, design_width, design_thickness = design_dims
            remainder_length, remainder_width, remainder_thickness = remainder_dims
            
            # 检查余料是否足够大
            return (remainder_length >= design_length and 
                   remainder_width >= design_width and 
                   remainder_thickness >= design_thickness)
                   
        except Exception as e:
            logger.error(f"验证尺寸兼容性失败: {str(e)}")
            return False
    
    def export_remainder_data(self, remainders: List[Remainder], format_type: str = 'dict') -> Any:
        """导出余料数据"""
        try:
            if format_type == 'dict':
                return [self.format_remainder_summary(remainder) for remainder in remainders]
            elif format_type == 'json':
                data = [self.format_remainder_summary(remainder) for remainder in remainders]
                return json.dumps(data, ensure_ascii=False, indent=2)
            elif format_type == 'csv':
                # 简单的CSV格式
                lines = ['ID,编码,材料类型,尺寸,数量,重量,体积,单价,总价值,状态,位置,老化分数,创建时间']
                for remainder in remainders:
                    summary = self.format_remainder_summary(remainder)
                    line = f"{summary['id']},{summary.get('code', '')},{summary['material_type']}," \
                          f"{summary['dimensions']},{summary['quantity']},{summary['weight']}," \
                          f"{summary['volume']},{summary['unit_price']},{summary['total_value']}," \
                          f"{summary['status']},{summary.get('location', '')},{summary['aging_score']}," \
                          f"{summary.get('created_at', '')}"
                    lines.append(line)
                return '\n'.join(lines)
            else:
                raise ValueError(f"不支持的导出格式: {format_type}")
                
        except Exception as e:
            logger.error(f"导出余料数据失败: {str(e)}")
            return None
    
    def calculate_storage_cost(self, volume: float, days_stored: int, 
                              cost_per_cubic_meter_per_day: float = 0.1) -> float:
        """计算存储成本"""
        try:
            volume_m3 = volume / 1000000  # 转换为立方米
            storage_cost = volume_m3 * days_stored * cost_per_cubic_meter_per_day
            return round(storage_cost, 2)
        except Exception as e:
            logger.error(f"计算存储成本失败: {str(e)}")
            return 0.0