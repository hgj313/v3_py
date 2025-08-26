# -*- coding: utf-8 -*-
"""
钢材格式化工具模块

提供钢材相关的格式化功能，包括数据格式化、导出、摘要生成等
"""

from typing import Dict, Any, List, Optional, Union
import json
import csv
import io
import logging
from datetime import datetime
from .calculation_utils import CalculationUtils

logger = logging.getLogger(__name__)

class FormattingUtils:
    """钢材格式化工具类"""
    
    @staticmethod
    def format_dimensions(length: Optional[float] = None, 
                         width: Optional[float] = None, 
                         thickness: Optional[float] = None,
                         unit: str = 'mm') -> str:
        """
        格式化尺寸信息
        
        Args:
            length: 长度
            width: 宽度
            thickness: 厚度
            unit: 单位
            
        Returns:
            格式化的尺寸字符串
        """
        try:
            dimensions = []
            
            if length is not None:
                dimensions.append(f"{length:.1f}")
            
            if width is not None:
                dimensions.append(f"{width:.1f}")
            
            if thickness is not None:
                dimensions.append(f"{thickness:.1f}")
            
            if not dimensions:
                return "未指定尺寸"
            
            return f"{' × '.join(dimensions)} {unit}"
            
        except Exception as e:
            logger.error(f"格式化尺寸失败: {str(e)}")
            return "尺寸格式错误"
    
    @staticmethod
    def generate_steel_summary(steel_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成钢材摘要
        
        Args:
            steel_data: 钢材数据
            
        Returns:
            钢材摘要
        """
        try:
            summary = {
                'basic_info': {},
                'physical_properties': {},
                'economic_info': {},
                'status_info': {},
                'material_properties': {}
            }
            
            # 基本信息
            summary['basic_info'] = {
                'name': steel_data.get('name', '未命名'),
                'description': steel_data.get('description', ''),
                'material_type': steel_data.get('material_type', ''),
                'dimensions': FormattingUtils.format_dimensions(
                    steel_data.get('length'),
                    steel_data.get('width'),
                    steel_data.get('thickness')
                ),
                'steel_code': steel_data.get('steel_code', '')
            }
            
            # 物理属性
            length = steel_data.get('length', 0)
            width = steel_data.get('width')
            thickness = steel_data.get('thickness')
            material_type = steel_data.get('material_type', '')
            
            if length and material_type:
                weight = CalculationUtils.calculate_weight(length, width, thickness, material_type)
                volume = CalculationUtils.calculate_volume(length, width, thickness)
                surface_area = CalculationUtils.calculate_surface_area(length, width, thickness)
                
                summary['physical_properties'] = {
                    'weight': f"{weight:.2f} kg" if weight else "未计算",
                    'volume': f"{volume:.2f} mm³" if volume else "未计算",
                    'surface_area': f"{surface_area:.2f} mm²" if surface_area else "未计算",
                    'density': f"{CalculationUtils.STEEL_DENSITIES.get(material_type, 0):.2f} kg/m³"
                }
            
            # 经济信息
            unit_price = steel_data.get('unit_price', 0)
            quantity = steel_data.get('quantity', 0)
            total_value = unit_price * quantity if unit_price and quantity else 0
            
            summary['economic_info'] = {
                'unit_price': f"¥{unit_price:.2f}" if unit_price else "未设定",
                'quantity': f"{quantity:.0f}" if quantity else "0",
                'total_value': f"¥{total_value:.2f}" if total_value else "¥0.00"
            }
            
            # 状态信息
            steel_type = steel_data.get('type', '')
            if steel_type == 'module':
                summary['status_info'] = {
                    'type': '模块钢材',
                    'total_quantity': steel_data.get('total_quantity', 0),
                    'available_quantity': steel_data.get('available_quantity', 0),
                    'reserved_quantity': steel_data.get('reserved_quantity', 0),
                    'location': steel_data.get('location', '未指定')
                }
            elif steel_type == 'design':
                summary['status_info'] = {
                    'type': '设计钢材',
                    'is_optimized': steel_data.get('is_optimized', False),
                    'optimization_task_id': steel_data.get('optimization_task_id', ''),
                    'created_at': steel_data.get('created_at', '')
                }
            
            # 材料属性
            if material_type:
                material_props = CalculationUtils.get_material_properties(material_type)
                summary['material_properties'] = {
                    'category': material_props.get('category', '未知'),
                    'strength': f"{CalculationUtils.MATERIAL_STRENGTH.get(material_type, 0)} MPa",
                    'corrosion_resistance': material_props.get('corrosion_resistance', '未知'),
                    'weldability': material_props.get('weldability', '未知')
                }
            
            return summary
            
        except Exception as e:
            logger.error(f"生成钢材摘要失败: {str(e)}")
            return {
                'error': f'生成摘要失败: {str(e)}',
                'basic_info': {'name': steel_data.get('name', '未知')}
            }
    
    @staticmethod
    def format_steel_data_for_export(steel_data_list: List[Dict[str, Any]], 
                                   export_format: str = 'csv') -> Union[str, Dict[str, Any]]:
        """
        格式化钢材数据用于导出
        
        Args:
            steel_data_list: 钢材数据列表
            export_format: 导出格式 ('csv', 'json', 'txt')
            
        Returns:
            格式化后的数据
        """
        try:
            if not steel_data_list:
                return "" if export_format != 'json' else {}
            
            if export_format.lower() == 'csv':
                return FormattingUtils._format_to_csv(steel_data_list)
            elif export_format.lower() == 'json':
                return FormattingUtils._format_to_json(steel_data_list)
            elif export_format.lower() == 'txt':
                return FormattingUtils._format_to_text(steel_data_list)
            else:
                raise ValueError(f"不支持的导出格式: {export_format}")
                
        except Exception as e:
            logger.error(f"格式化导出数据失败: {str(e)}")
            error_msg = f"导出失败: {str(e)}"
            return error_msg if export_format != 'json' else {'error': error_msg}
    
    @staticmethod
    def _format_to_csv(steel_data_list: List[Dict[str, Any]]) -> str:
        """
        格式化为CSV格式
        """
        try:
            output = io.StringIO()
            
            # 定义CSV字段
            fieldnames = [
                'name', 'description', 'material_type', 'length', 'width', 'thickness',
                'quantity', 'unit_price', 'total_value', 'location', 'steel_code',
                'weight', 'volume', 'surface_area', 'type', 'created_at'
            ]
            
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            
            for steel_data in steel_data_list:
                # 计算物理属性
                length = steel_data.get('length', 0)
                width = steel_data.get('width')
                thickness = steel_data.get('thickness')
                material_type = steel_data.get('material_type', '')
                
                weight = CalculationUtils.calculate_weight(length, width, thickness, material_type) if length and material_type else 0
                volume = CalculationUtils.calculate_volume(length, width, thickness) if length else 0
                surface_area = CalculationUtils.calculate_surface_area(length, width, thickness) if length else 0
                
                # 计算总价值
                unit_price = steel_data.get('unit_price', 0)
                quantity = steel_data.get('quantity', 0)
                total_value = unit_price * quantity if unit_price and quantity else 0
                
                row = {
                    'name': steel_data.get('name', ''),
                    'description': steel_data.get('description', ''),
                    'material_type': material_type,
                    'length': length,
                    'width': width or '',
                    'thickness': thickness or '',
                    'quantity': quantity,
                    'unit_price': unit_price,
                    'total_value': total_value,
                    'location': steel_data.get('location', ''),
                    'steel_code': steel_data.get('steel_code', ''),
                    'weight': f"{weight:.2f}" if weight else '',
                    'volume': f"{volume:.2f}" if volume else '',
                    'surface_area': f"{surface_area:.2f}" if surface_area else '',
                    'type': steel_data.get('type', ''),
                    'created_at': steel_data.get('created_at', '')
                }
                
                writer.writerow(row)
            
            return output.getvalue()
            
        except Exception as e:
            logger.error(f"格式化CSV失败: {str(e)}")
            raise
    
    @staticmethod
    def _format_to_json(steel_data_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        格式化为JSON格式
        """
        try:
            formatted_data = []
            
            for steel_data in steel_data_list:
                # 生成摘要
                summary = FormattingUtils.generate_steel_summary(steel_data)
                
                formatted_item = {
                    'id': steel_data.get('id', ''),
                    'basic_info': summary.get('basic_info', {}),
                    'physical_properties': summary.get('physical_properties', {}),
                    'economic_info': summary.get('economic_info', {}),
                    'status_info': summary.get('status_info', {}),
                    'material_properties': summary.get('material_properties', {}),
                    'raw_data': steel_data
                }
                
                formatted_data.append(formatted_item)
            
            return {
                'export_info': {
                    'timestamp': datetime.now().isoformat(),
                    'total_items': len(steel_data_list),
                    'format': 'json'
                },
                'data': formatted_data
            }
            
        except Exception as e:
            logger.error(f"格式化JSON失败: {str(e)}")
            raise
    
    @staticmethod
    def _format_to_text(steel_data_list: List[Dict[str, Any]]) -> str:
        """
        格式化为文本格式
        """
        try:
            lines = []
            lines.append("钢材数据导出报告")
            lines.append("=" * 50)
            lines.append(f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            lines.append(f"总计项目: {len(steel_data_list)}")
            lines.append("")
            
            for i, steel_data in enumerate(steel_data_list, 1):
                lines.append(f"{i}. {steel_data.get('name', '未命名')}")
                lines.append("-" * 30)
                
                # 基本信息
                lines.append(f"材料类型: {steel_data.get('material_type', '未指定')}")
                lines.append(f"尺寸: {FormattingUtils.format_dimensions(
                    steel_data.get('length'),
                    steel_data.get('width'),
                    steel_data.get('thickness')
                )}")
                
                # 数量和价格
                quantity = steel_data.get('quantity', 0)
                unit_price = steel_data.get('unit_price', 0)
                total_value = quantity * unit_price if quantity and unit_price else 0
                
                lines.append(f"数量: {quantity}")
                lines.append(f"单价: ¥{unit_price:.2f}")
                lines.append(f"总价值: ¥{total_value:.2f}")
                
                # 物理属性
                length = steel_data.get('length', 0)
                width = steel_data.get('width')
                thickness = steel_data.get('thickness')
                material_type = steel_data.get('material_type', '')
                
                if length and material_type:
                    weight = CalculationUtils.calculate_weight(length, width, thickness, material_type)
                    if weight:
                        lines.append(f"重量: {weight:.2f} kg")
                
                # 位置信息
                location = steel_data.get('location')
                if location:
                    lines.append(f"位置: {location}")
                
                # 描述
                description = steel_data.get('description')
                if description:
                    lines.append(f"描述: {description}")
                
                lines.append("")
            
            return "\n".join(lines)
            
        except Exception as e:
            logger.error(f"格式化文本失败: {str(e)}")
            raise
    
    @staticmethod
    def format_optimization_result(optimization_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        格式化优化结果
        
        Args:
            optimization_result: 优化结果
            
        Returns:
            格式化后的优化结果
        """
        try:
            if not optimization_result.get('success', False):
                return {
                    'status': 'failed',
                    'message': optimization_result.get('message', '优化失败'),
                    'formatted_result': None
                }
            
            plans = optimization_result.get('plans', [])
            summary = optimization_result.get('summary', {})
            
            formatted_plans = []
            for plan in plans:
                cuts = plan.get('cuts', [])
                analysis = plan.get('analysis', {})
                
                formatted_plan = {
                    'material_index': plan.get('material_index', 0),
                    'cuts_summary': {
                        'total_cuts': len(cuts),
                        'cut_lengths': cuts,
                        'total_cut_length': sum(cuts) if cuts else 0
                    },
                    'efficiency': {
                        'utilization_rate': f"{analysis.get('utilization_rate', 0):.1f}%",
                        'waste_rate': f"{analysis.get('waste_rate', 0):.1f}%",
                        'remaining_length': f"{analysis.get('remaining_length', 0):.1f} mm"
                    }
                }
                
                formatted_plans.append(formatted_plan)
            
            formatted_summary = {
                'materials_needed': summary.get('total_materials_needed', 0),
                'overall_utilization': f"{summary.get('total_utilization_rate', 0):.1f}%",
                'total_waste': f"{summary.get('total_waste', 0):.1f} mm",
                'required_length': f"{summary.get('total_required_length', 0):.1f} mm",
                'original_length': f"{summary.get('total_original_length', 0):.1f} mm"
            }
            
            return {
                'status': 'success',
                'formatted_result': {
                    'plans': formatted_plans,
                    'summary': formatted_summary,
                    'recommendations': FormattingUtils._generate_optimization_recommendations(
                        summary
                    )
                }
            }
            
        except Exception as e:
            logger.error(f"格式化优化结果失败: {str(e)}")
            return {
                'status': 'error',
                'message': f'格式化失败: {str(e)}',
                'formatted_result': None
            }
    
    @staticmethod
    def _generate_optimization_recommendations(summary: Dict[str, Any]) -> List[str]:
        """
        生成优化建议
        
        Args:
            summary: 优化摘要
            
        Returns:
            建议列表
        """
        try:
            recommendations = []
            
            utilization_rate = summary.get('total_utilization_rate', 0)
            total_waste = summary.get('total_waste', 0)
            materials_needed = summary.get('total_materials_needed', 0)
            
            # 利用率建议
            if utilization_rate < 70:
                recommendations.append("利用率较低，建议重新考虑切割方案或选择更合适的原材料长度")
            elif utilization_rate > 90:
                recommendations.append("利用率很高，当前切割方案效率优秀")
            
            # 浪费建议
            if total_waste > 1000:  # 假设单位是mm
                recommendations.append("浪费量较大，建议优化切割顺序或考虑余料利用")
            
            # 材料数量建议
            if materials_needed > 10:
                recommendations.append("需要较多原材料，建议考虑批量采购以降低成本")
            
            # 通用建议
            if not recommendations:
                recommendations.append("当前优化方案合理，可以执行")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"生成优化建议失败: {str(e)}")
            return ["无法生成建议"]
    
    @staticmethod
    def format_validation_result(validation_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        格式化验证结果
        
        Args:
            validation_result: 验证结果
            
        Returns:
            格式化后的验证结果
        """
        try:
            errors = validation_result.get('errors', {})
            warnings = validation_result.get('warnings', {})
            summary = validation_result.get('summary', {})
            
            formatted_errors = []
            formatted_warnings = []
            
            # 格式化错误
            for field, error_list in errors.items():
                for error in error_list:
                    formatted_errors.append({
                        'field': field,
                        'message': error,
                        'severity': 'error'
                    })
            
            # 格式化警告
            for field, warning_list in warnings.items():
                for warning in warning_list:
                    formatted_warnings.append({
                        'field': field,
                        'message': warning,
                        'severity': 'warning'
                    })
            
            # 生成状态
            is_valid = summary.get('is_valid', False)
            total_errors = summary.get('total_errors', 0)
            total_warnings = summary.get('total_warnings', 0)
            
            status = 'valid' if is_valid else 'invalid'
            if total_warnings > 0 and is_valid:
                status = 'valid_with_warnings'
            
            return {
                'status': status,
                'is_valid': is_valid,
                'summary': {
                    'total_errors': total_errors,
                    'total_warnings': total_warnings,
                    'validation_time': datetime.now().isoformat()
                },
                'issues': formatted_errors + formatted_warnings,
                'errors': formatted_errors,
                'warnings': formatted_warnings
            }
            
        except Exception as e:
            logger.error(f"格式化验证结果失败: {str(e)}")
            return {
                'status': 'error',
                'is_valid': False,
                'message': f'格式化失败: {str(e)}',
                'issues': []
            }
    
    @staticmethod
    def format_currency(amount: float, currency: str = '¥') -> str:
        """
        格式化货币
        
        Args:
            amount: 金额
            currency: 货币符号
            
        Returns:
            格式化的货币字符串
        """
        try:
            if amount is None:
                return f"{currency}0.00"
            
            return f"{currency}{amount:,.2f}"
            
        except Exception as e:
            logger.error(f"格式化货币失败: {str(e)}")
            return f"{currency}0.00"
    
    @staticmethod
    def format_percentage(value: float, decimal_places: int = 1) -> str:
        """
        格式化百分比
        
        Args:
            value: 数值
            decimal_places: 小数位数
            
        Returns:
            格式化的百分比字符串
        """
        try:
            if value is None:
                return "0.0%"
            
            return f"{value:.{decimal_places}f}%"
            
        except Exception as e:
            logger.error(f"格式化百分比失败: {str(e)}")
            return "0.0%"
    
    @staticmethod
    def format_weight(weight: float, unit: str = 'kg') -> str:
        """
        格式化重量
        
        Args:
            weight: 重量
            unit: 单位
            
        Returns:
            格式化的重量字符串
        """
        try:
            if weight is None or weight <= 0:
                return f"0.00 {unit}"
            
            return f"{weight:.2f} {unit}"
            
        except Exception as e:
            logger.error(f"格式化重量失败: {str(e)}")
            return f"0.00 {unit}"