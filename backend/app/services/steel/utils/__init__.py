# -*- coding: utf-8 -*-
"""
钢材工具模块

提供钢材相关的工具功能，包括计算、解析、优化、格式化等
"""

from .calculation_utils import CalculationUtils
from .parsing_utils import ParsingUtils
from .optimization_utils import OptimizationUtils
from .formatting_utils import FormattingUtils

# 为了保持向后兼容性，创建一个包装类
class SteelUtils:
    """钢材工具包装类，保持向后兼容性"""
    
    # 导入所有常量
    STEEL_DENSITIES = CalculationUtils.STEEL_DENSITIES
    MATERIAL_STRENGTH = CalculationUtils.MATERIAL_STRENGTH
    
    # 计算相关方法
    @staticmethod
    def calculate_weight(length, width=None, thickness=None, material_type='Q235'):
        return CalculationUtils.calculate_weight(length, width, thickness, material_type)
    
    @staticmethod
    def calculate_volume(length, width=None, thickness=None):
        return CalculationUtils.calculate_volume(length, width, thickness)
    
    @staticmethod
    def calculate_surface_area(length, width=None, thickness=None):
        return CalculationUtils.calculate_surface_area(length, width, thickness)
    
    @staticmethod
    def estimate_cost(weight, unit_price_per_kg):
        return CalculationUtils.estimate_cost(weight, unit_price_per_kg)
    
    @staticmethod
    def calculate_utilization_rate(used_length, total_length):
        return CalculationUtils.calculate_utilization_rate(used_length, total_length)
    
    @staticmethod
    def calculate_waste_percentage(waste_amount, total_amount):
        return CalculationUtils.calculate_waste_percentage(waste_amount, total_amount)
    
    @staticmethod
    def calculate_cutting_loss(original_length, cut_lengths, kerf_width=3.0):
        return CalculationUtils.calculate_cutting_loss(original_length, cut_lengths, kerf_width)
    
    @staticmethod
    def get_material_properties(material_type):
        return CalculationUtils.get_material_properties(material_type)
    
    @staticmethod
    def validate_dimensions_compatibility(steel1, steel2, tolerance=0.1):
        return CalculationUtils.validate_dimensions_compatibility(steel1, steel2, tolerance)
    
    # 解析相关方法
    @staticmethod
    def generate_steel_code(material_type, length, width=None, thickness=None, name=''):
        return ParsingUtils.generate_steel_code(material_type, length, width, thickness, name)
    
    @staticmethod
    def parse_steel_specification(specification):
        return ParsingUtils.parse_steel_specification(specification)
    
    @staticmethod
    def parse_steel_code(steel_code):
        return ParsingUtils.parse_steel_code(steel_code)
    
    @staticmethod
    def validate_material_type(material_type, fuzzy_match=True):
        return ParsingUtils.validate_material_type(material_type, fuzzy_match)
    
    @staticmethod
    def extract_material_category(material_type):
        return ParsingUtils.extract_material_category(material_type)
    
    @staticmethod
    def extract_dimensions_from_name(name):
        return ParsingUtils.extract_dimensions_from_name(name)
    
    # 优化相关方法
    @staticmethod
    def optimize_cutting_plan(original_length, required_lengths, kerf_width=3.0):
        return OptimizationUtils.optimize_cutting_plan(original_length, required_lengths, kerf_width)
    
    @staticmethod
    def optimize_cutting_plan_advanced(original_length, required_lengths, kerf_width=3.0, max_iterations=1000):
        return OptimizationUtils.optimize_cutting_plan_advanced(original_length, required_lengths, kerf_width, max_iterations)
    
    @staticmethod
    def optimize_material_selection(requirements, available_materials):
        return OptimizationUtils.optimize_material_selection(requirements, available_materials)
    
    @staticmethod
    def generate_optimization_report(optimization_results):
        return OptimizationUtils.generate_optimization_report(optimization_results)
    
    # 格式化相关方法
    @staticmethod
    def format_dimensions(length=None, width=None, thickness=None, unit='mm'):
        return FormattingUtils.format_dimensions(length, width, thickness, unit)
    
    @staticmethod
    def generate_steel_summary(steel_data):
        return FormattingUtils.generate_steel_summary(steel_data)
    
    @staticmethod
    def format_steel_data_for_export(steel_data_list, export_format='csv'):
        return FormattingUtils.format_steel_data_for_export(steel_data_list, export_format)
    
    @staticmethod
    def format_optimization_result(optimization_result):
        return FormattingUtils.format_optimization_result(optimization_result)
    
    @staticmethod
    def format_validation_result(validation_result):
        return FormattingUtils.format_validation_result(validation_result)
    
    @staticmethod
    def format_currency(amount, currency='¥'):
        return FormattingUtils.format_currency(amount, currency)
    
    @staticmethod
    def format_percentage(value, decimal_places=1):
        return FormattingUtils.format_percentage(value, decimal_places)
    
    @staticmethod
    def format_weight(weight, unit='kg'):
        return FormattingUtils.format_weight(weight, unit)

__all__ = [
    'CalculationUtils',
    'ParsingUtils', 
    'OptimizationUtils',
    'FormattingUtils',
    'SteelUtils'  # 向后兼容
]