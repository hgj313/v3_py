# -*- coding: utf-8 -*-
"""
钢材优化工具模块

提供钢材相关的优化功能，包括切割优化、方案生成等
"""

from typing import Dict, Any, List, Optional, Tuple
import logging
from .calculation_utils import CalculationUtils

logger = logging.getLogger(__name__)

class OptimizationUtils:
    """钢材优化工具类"""
    
    @staticmethod
    def optimize_cutting_plan(original_length: float, required_lengths: List[float], 
                            kerf_width: float = 3.0) -> Dict[str, Any]:
        """
        优化切割方案
        
        Args:
            original_length: 原始长度 (mm)
            required_lengths: 需要的长度列表 (mm)
            kerf_width: 切缝宽度 (mm)
            
        Returns:
            优化的切割方案
        """
        try:
            if not required_lengths:
                return {
                    'plans': [],
                    'total_waste': 0,
                    'utilization_rate': 0
                }
            
            # 简单的贪心算法优化
            sorted_lengths = sorted(required_lengths, reverse=True)
            plans = []
            remaining_materials = [original_length]
            
            for length in sorted_lengths:
                placed = False
                
                for i, remaining in enumerate(remaining_materials):
                    # 检查是否能放入（考虑切缝）
                    needed_space = length + kerf_width if plans else length
                    
                    if remaining >= needed_space:
                        # 放入这个材料
                        if not plans or i >= len(plans):
                            plans.append([])
                        
                        plans[i].append(length)
                        remaining_materials[i] -= needed_space
                        placed = True
                        break
                
                if not placed:
                    # 需要新的原材料
                    if original_length >= length:
                        plans.append([length])
                        remaining_materials.append(original_length - length)
                    else:
                        # 长度超出，无法切割
                        continue
            
            # 计算总体统计
            total_used_materials = len(plans)
            total_waste = sum(remaining_materials)
            total_original = total_used_materials * original_length
            total_required = sum(required_lengths)
            
            utilization_rate = (total_required / total_original * 100) if total_original > 0 else 0
            
            # 格式化方案
            formatted_plans = []
            for i, plan in enumerate(plans):
                cutting_analysis = CalculationUtils.calculate_cutting_loss(
                    original_length, plan, kerf_width
                )
                
                formatted_plans.append({
                    'material_index': i + 1,
                    'cuts': plan,
                    'analysis': cutting_analysis
                })
            
            return {
                'success': True,
                'plans': formatted_plans,
                'summary': {
                    'total_materials_needed': total_used_materials,
                    'total_waste': round(total_waste, 2),
                    'total_utilization_rate': round(utilization_rate, 2),
                    'total_required_length': total_required,
                    'total_original_length': total_original
                }
            }
            
        except Exception as e:
            logger.error(f"优化切割方案失败: {str(e)}")
            return {
                'success': False,
                'message': f'优化失败: {str(e)}',
                'plans': [],
                'summary': {
                    'total_materials_needed': 0,
                    'total_waste': 0,
                    'total_utilization_rate': 0
                }
            }
    
    @staticmethod
    def optimize_cutting_plan_advanced(original_length: float, required_lengths: List[float], 
                                     kerf_width: float = 3.0, 
                                     max_iterations: int = 1000) -> Dict[str, Any]:
        """
        高级切割方案优化（使用动态规划）
        
        Args:
            original_length: 原始长度 (mm)
            required_lengths: 需要的长度列表 (mm)
            kerf_width: 切缝宽度 (mm)
            max_iterations: 最大迭代次数
            
        Returns:
            优化的切割方案
        """
        try:
            if not required_lengths:
                return OptimizationUtils.optimize_cutting_plan(original_length, required_lengths, kerf_width)
            
            # 对于复杂情况，使用多种算法并选择最优结果
            algorithms = [
                OptimizationUtils._greedy_algorithm,
                OptimizationUtils._first_fit_algorithm,
                OptimizationUtils._best_fit_algorithm
            ]
            
            best_result = None
            best_utilization = 0
            
            for algorithm in algorithms:
                try:
                    result = algorithm(original_length, required_lengths, kerf_width)
                    if result['success']:
                        utilization = result['summary']['total_utilization_rate']
                        if utilization > best_utilization:
                            best_utilization = utilization
                            best_result = result
                except Exception as e:
                    logger.warning(f"算法执行失败: {str(e)}")
                    continue
            
            return best_result or OptimizationUtils.optimize_cutting_plan(original_length, required_lengths, kerf_width)
            
        except Exception as e:
            logger.error(f"高级切割优化失败: {str(e)}")
            return OptimizationUtils.optimize_cutting_plan(original_length, required_lengths, kerf_width)
    
    @staticmethod
    def _greedy_algorithm(original_length: float, required_lengths: List[float], 
                         kerf_width: float) -> Dict[str, Any]:
        """
        贪心算法
        """
        return OptimizationUtils.optimize_cutting_plan(original_length, required_lengths, kerf_width)
    
    @staticmethod
    def _first_fit_algorithm(original_length: float, required_lengths: List[float], 
                           kerf_width: float) -> Dict[str, Any]:
        """
        首次适应算法
        """
        try:
            plans = []
            remaining_materials = []
            
            for length in required_lengths:
                placed = False
                
                # 尝试放入现有材料
                for i, remaining in enumerate(remaining_materials):
                    needed_space = length + (kerf_width if plans[i] else 0)
                    if remaining >= needed_space:
                        plans[i].append(length)
                        remaining_materials[i] -= needed_space
                        placed = True
                        break
                
                # 如果无法放入，使用新材料
                if not placed:
                    if original_length >= length:
                        plans.append([length])
                        remaining_materials.append(original_length - length)
            
            # 格式化结果
            return OptimizationUtils._format_optimization_result(
                plans, remaining_materials, original_length, required_lengths, kerf_width
            )
            
        except Exception as e:
            logger.error(f"首次适应算法失败: {str(e)}")
            raise
    
    @staticmethod
    def _best_fit_algorithm(original_length: float, required_lengths: List[float], 
                          kerf_width: float) -> Dict[str, Any]:
        """
        最佳适应算法
        """
        try:
            plans = []
            remaining_materials = []
            
            for length in required_lengths:
                best_fit_index = -1
                best_fit_remaining = float('inf')
                
                # 找到最适合的材料
                for i, remaining in enumerate(remaining_materials):
                    needed_space = length + (kerf_width if plans[i] else 0)
                    if remaining >= needed_space and remaining < best_fit_remaining:
                        best_fit_index = i
                        best_fit_remaining = remaining
                
                if best_fit_index >= 0:
                    # 放入最适合的材料
                    needed_space = length + (kerf_width if plans[best_fit_index] else 0)
                    plans[best_fit_index].append(length)
                    remaining_materials[best_fit_index] -= needed_space
                else:
                    # 使用新材料
                    if original_length >= length:
                        plans.append([length])
                        remaining_materials.append(original_length - length)
            
            # 格式化结果
            return OptimizationUtils._format_optimization_result(
                plans, remaining_materials, original_length, required_lengths, kerf_width
            )
            
        except Exception as e:
            logger.error(f"最佳适应算法失败: {str(e)}")
            raise
    
    @staticmethod
    def _format_optimization_result(plans: List[List[float]], remaining_materials: List[float],
                                  original_length: float, required_lengths: List[float],
                                  kerf_width: float) -> Dict[str, Any]:
        """
        格式化优化结果
        """
        try:
            total_used_materials = len(plans)
            total_waste = sum(remaining_materials)
            total_original = total_used_materials * original_length
            total_required = sum(required_lengths)
            
            utilization_rate = (total_required / total_original * 100) if total_original > 0 else 0
            
            formatted_plans = []
            for i, plan in enumerate(plans):
                cutting_analysis = CalculationUtils.calculate_cutting_loss(
                    original_length, plan, kerf_width
                )
                
                formatted_plans.append({
                    'material_index': i + 1,
                    'cuts': plan,
                    'analysis': cutting_analysis
                })
            
            return {
                'success': True,
                'plans': formatted_plans,
                'summary': {
                    'total_materials_needed': total_used_materials,
                    'total_waste': round(total_waste, 2),
                    'total_utilization_rate': round(utilization_rate, 2),
                    'total_required_length': total_required,
                    'total_original_length': total_original
                }
            }
            
        except Exception as e:
            logger.error(f"格式化优化结果失败: {str(e)}")
            raise
    
    @staticmethod
    def optimize_material_selection(requirements: List[Dict[str, Any]], 
                                  available_materials: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        优化材料选择
        
        Args:
            requirements: 需求列表
            available_materials: 可用材料列表
            
        Returns:
            优化的材料选择方案
        """
        try:
            if not requirements or not available_materials:
                return {
                    'success': False,
                    'message': '需求或材料列表为空',
                    'selections': []
                }
            
            selections = []
            unmatched_requirements = []
            
            for req in requirements:
                best_match = None
                best_score = 0
                
                req_length = req.get('length', 0)
                req_width = req.get('width')
                req_thickness = req.get('thickness')
                req_material = req.get('material_type', '')
                req_quantity = req.get('quantity', 1)
                
                for material in available_materials:
                    # 检查可用数量
                    available_qty = material.get('available_quantity', 0)
                    if available_qty < req_quantity:
                        continue
                    
                    # 计算匹配分数
                    score = OptimizationUtils._calculate_material_match_score(
                        req, material
                    )
                    
                    if score > best_score:
                        best_score = score
                        best_match = material
                
                if best_match and best_score > 0.5:  # 最低匹配阈值
                    selections.append({
                        'requirement': req,
                        'selected_material': best_match,
                        'match_score': best_score,
                        'quantity_needed': req_quantity
                    })
                    
                    # 更新可用数量
                    best_match['available_quantity'] -= req_quantity
                else:
                    unmatched_requirements.append(req)
            
            return {
                'success': True,
                'selections': selections,
                'unmatched_requirements': unmatched_requirements,
                'summary': {
                    'total_requirements': len(requirements),
                    'matched_count': len(selections),
                    'unmatched_count': len(unmatched_requirements),
                    'match_rate': len(selections) / len(requirements) * 100 if requirements else 0
                }
            }
            
        except Exception as e:
            logger.error(f"优化材料选择失败: {str(e)}")
            return {
                'success': False,
                'message': f'优化失败: {str(e)}',
                'selections': []
            }
    
    @staticmethod
    def _calculate_material_match_score(requirement: Dict[str, Any], 
                                      material: Dict[str, Any]) -> float:
        """
        计算材料匹配分数
        
        Args:
            requirement: 需求
            material: 材料
            
        Returns:
            匹配分数 (0-1)
        """
        try:
            score = 0.0
            total_weight = 0.0
            
            # 材料类型匹配 (权重: 40%)
            req_material = requirement.get('material_type', '')
            mat_material = material.get('material_type', '')
            if req_material == mat_material:
                score += 0.4
            total_weight += 0.4
            
            # 尺寸匹配 (权重: 50%)
            req_length = requirement.get('length', 0)
            mat_length = material.get('length', 0)
            
            if req_length > 0 and mat_length > 0:
                if mat_length >= req_length:
                    # 材料长度足够
                    length_score = min(1.0, req_length / mat_length)
                    score += 0.3 * length_score
                total_weight += 0.3
            
            # 宽度匹配 (权重: 10%)
            req_width = requirement.get('width')
            mat_width = material.get('width')
            
            if req_width and mat_width:
                if abs(req_width - mat_width) / max(req_width, mat_width) <= 0.1:
                    score += 0.1
                total_weight += 0.1
            
            # 厚度匹配 (权重: 10%)
            req_thickness = requirement.get('thickness')
            mat_thickness = material.get('thickness')
            
            if req_thickness and mat_thickness:
                if abs(req_thickness - mat_thickness) / max(req_thickness, mat_thickness) <= 0.1:
                    score += 0.1
                total_weight += 0.1
            
            return score / total_weight if total_weight > 0 else 0.0
            
        except Exception as e:
            logger.error(f"计算材料匹配分数失败: {str(e)}")
            return 0.0
    
    @staticmethod
    def generate_optimization_report(optimization_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        生成优化报告
        
        Args:
            optimization_results: 优化结果列表
            
        Returns:
            优化报告
        """
        try:
            if not optimization_results:
                return {
                    'summary': {
                        'total_optimizations': 0,
                        'average_utilization': 0,
                        'total_waste': 0
                    },
                    'details': []
                }
            
            total_utilization = 0
            total_waste = 0
            successful_optimizations = 0
            
            details = []
            
            for i, result in enumerate(optimization_results):
                if result.get('success', False):
                    summary = result.get('summary', {})
                    utilization = summary.get('total_utilization_rate', 0)
                    waste = summary.get('total_waste', 0)
                    
                    total_utilization += utilization
                    total_waste += waste
                    successful_optimizations += 1
                    
                    details.append({
                        'optimization_index': i + 1,
                        'utilization_rate': utilization,
                        'waste_amount': waste,
                        'materials_needed': summary.get('total_materials_needed', 0),
                        'status': 'success'
                    })
                else:
                    details.append({
                        'optimization_index': i + 1,
                        'status': 'failed',
                        'error': result.get('message', '未知错误')
                    })
            
            average_utilization = (
                total_utilization / successful_optimizations 
                if successful_optimizations > 0 else 0
            )
            
            return {
                'summary': {
                    'total_optimizations': len(optimization_results),
                    'successful_optimizations': successful_optimizations,
                    'failed_optimizations': len(optimization_results) - successful_optimizations,
                    'average_utilization': round(average_utilization, 2),
                    'total_waste': round(total_waste, 2),
                    'success_rate': successful_optimizations / len(optimization_results) * 100
                },
                'details': details
            }
            
        except Exception as e:
            logger.error(f"生成优化报告失败: {str(e)}")
            return {
                'summary': {
                    'total_optimizations': 0,
                    'average_utilization': 0,
                    'total_waste': 0,
                    'error': str(e)
                },
                'details': []
            }