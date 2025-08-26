# -*- coding: utf-8 -*-
"""
钢材匹配模块

处理设计钢材与模块钢材的匹配、推荐等功能
"""

from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from datetime import datetime
import logging
import math

from app.models.steel import DesignSteel, ModuleSteel
from app.models.remainder import Remainder
from app.core.database import get_db, get_session
from .utils import SteelUtils

logger = logging.getLogger(__name__)

class SteelMatchingService:
    """钢材匹配服务类"""
    
    def __init__(self):
        self.utils = SteelUtils()
    
    def find_matching_steels(self, design_steel_id: int, 
                           tolerance: float = 0.1) -> Dict[str, Any]:
        """
        为设计钢材查找匹配的模块钢材
        
        Args:
            design_steel_id: 设计钢材ID
            tolerance: 尺寸容差（比例）
            
        Returns:
            匹配结果
        """
        try:
            db = get_session()
            
            # 获取设计钢材
            design_steel = db.query(DesignSteel).filter(
                DesignSteel.id == design_steel_id,
                DesignSteel.deleted_at.is_(None)
            ).first()
            
            if not design_steel:
                return {
                    'success': False,
                    'message': '设计钢材不存在'
                }
            
            # 查找匹配的模块钢材
            matches = self._find_module_steel_matches(db, design_steel, tolerance)
            
            # 查找可用的余料
            remainder_matches = self._find_remainder_matches(db, design_steel, tolerance)
            
            # 计算匹配度并排序
            all_matches = []
            
            for match in matches:
                score = self._calculate_match_score(design_steel, match['steel'])
                match['match_score'] = score
                match['source_type'] = 'module_steel'
                all_matches.append(match)
            
            for match in remainder_matches:
                score = self._calculate_remainder_match_score(design_steel, match['remainder'])
                match['match_score'] = score
                match['source_type'] = 'remainder'
                all_matches.append(match)
            
            # 按匹配度排序
            all_matches.sort(key=lambda x: x['match_score'], reverse=True)
            
            return {
                'success': True,
                'design_steel': self._format_design_steel_basic(design_steel),
                'matches': all_matches[:20],  # 返回前20个最佳匹配
                'total_matches': len(all_matches),
                'search_params': {
                    'tolerance': tolerance,
                    'generated_at': datetime.utcnow().isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"查找匹配钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'查找匹配失败: {str(e)}'
            }
    
    def batch_find_matches(self, design_steel_ids: List[int], 
                          tolerance: float = 0.1) -> Dict[str, Any]:
        """
        批量查找设计钢材的匹配
        
        Args:
            design_steel_ids: 设计钢材ID列表
            tolerance: 尺寸容差
            
        Returns:
            批量匹配结果
        """
        try:
            results = []
            
            for design_id in design_steel_ids:
                match_result = self.find_matching_steels(design_id, tolerance)
                if match_result['success']:
                    results.append({
                        'design_steel_id': design_id,
                        'matches': match_result['matches'],
                        'match_count': len(match_result['matches'])
                    })
                else:
                    results.append({
                        'design_steel_id': design_id,
                        'matches': [],
                        'match_count': 0,
                        'error': match_result['message']
                    })
            
            return {
                'success': True,
                'results': results,
                'total_designs': len(design_steel_ids),
                'successful_matches': len([r for r in results if r['match_count'] > 0])
            }
            
        except Exception as e:
            logger.error(f"批量查找匹配失败: {str(e)}")
            return {
                'success': False,
                'message': f'批量查找失败: {str(e)}'
            }
    
    def get_optimization_recommendations(self, design_steel_ids: List[int]) -> Dict[str, Any]:
        """
        获取优化推荐
        
        Args:
            design_steel_ids: 设计钢材ID列表
            
        Returns:
            优化推荐结果
        """
        try:
            db = get_session()
            
            recommendations = []
            total_savings = 0.0
            total_waste_reduction = 0.0
            
            for design_id in design_steel_ids:
                design_steel = db.query(DesignSteel).filter(
                    DesignSteel.id == design_id,
                    DesignSteel.deleted_at.is_(None)
                ).first()
                
                if not design_steel:
                    continue
                
                # 查找最佳匹配
                matches = self.find_matching_steels(design_id, tolerance=0.05)
                if not matches['success'] or not matches['matches']:
                    continue
                
                best_match = matches['matches'][0]
                
                # 计算节省和废料减少
                if best_match['source_type'] == 'module_steel':
                    steel = best_match['steel']
                    cost_savings = max(0, design_steel.unit_price - steel['unit_price'])
                    waste_reduction = self._calculate_waste_reduction(design_steel, steel)
                elif best_match['source_type'] == 'remainder':
                    remainder = best_match['remainder']
                    cost_savings = design_steel.unit_price * 0.7  # 假设余料节省70%成本
                    waste_reduction = remainder['weight'] or 0
                
                if cost_savings > 0 or waste_reduction > 0:
                    recommendations.append({
                        'design_steel_id': design_id,
                        'design_steel_name': design_steel.name,
                        'recommendation': best_match,
                        'cost_savings': cost_savings,
                        'waste_reduction': waste_reduction,
                        'match_score': best_match['match_score'],
                        'recommendation_type': self._get_recommendation_type(best_match)
                    })
                    
                    total_savings += cost_savings
                    total_waste_reduction += waste_reduction
            
            # 按节省效果排序
            recommendations.sort(
                key=lambda x: x['cost_savings'] + x['waste_reduction'] * 0.1, 
                reverse=True
            )
            
            return {
                'success': True,
                'recommendations': recommendations,
                'summary': {
                    'total_recommendations': len(recommendations),
                    'total_cost_savings': total_savings,
                    'total_waste_reduction': total_waste_reduction,
                    'average_match_score': (
                        sum(r['match_score'] for r in recommendations) / len(recommendations)
                        if recommendations else 0
                    )
                },
                'generated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取优化推荐失败: {str(e)}")
            return {
                'success': False,
                'message': f'获取推荐失败: {str(e)}'
            }
    
    def find_similar_steels(self, reference_steel: Dict[str, Any], 
                          steel_type: str = 'module') -> Dict[str, Any]:
        """
        查找相似的钢材
        
        Args:
            reference_steel: 参考钢材规格
            steel_type: 钢材类型 ('module' 或 'design')
            
        Returns:
            相似钢材列表
        """
        try:
            db = get_session()
            
            if steel_type == 'module':
                similar_steels = self._find_similar_module_steels(db, reference_steel)
            else:
                similar_steels = self._find_similar_design_steels(db, reference_steel)
            
            return {
                'success': True,
                'reference_steel': reference_steel,
                'similar_steels': similar_steels,
                'total_found': len(similar_steels)
            }
            
        except Exception as e:
            logger.error(f"查找相似钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'查找相似钢材失败: {str(e)}'
            }
    
    def _find_module_steel_matches(self, db: Session, design_steel: DesignSteel, 
                                 tolerance: float) -> List[Dict[str, Any]]:
        """
        查找匹配的模块钢材
        
        Args:
            db: 数据库会话
            design_steel: 设计钢材
            tolerance: 容差
            
        Returns:
            匹配的模块钢材列表
        """
        # 计算尺寸范围
        length_min = design_steel.length * (1 - tolerance)
        length_max = design_steel.length * (1 + tolerance)
        
        query = db.query(ModuleSteel).filter(
            ModuleSteel.deleted_at.is_(None),
            ModuleSteel.available_quantity > 0,
            ModuleSteel.length >= length_min,
            ModuleSteel.length <= length_max
        )
        
        # 材料类型匹配
        if design_steel.material_type:
            query = query.filter(ModuleSteel.material_type == design_steel.material_type)
        
        # 宽度匹配（如果有）
        if design_steel.width:
            width_min = design_steel.width * (1 - tolerance)
            width_max = design_steel.width * (1 + tolerance)
            query = query.filter(
                ModuleSteel.width >= width_min,
                ModuleSteel.width <= width_max
            )
        
        # 厚度匹配（如果有）
        if design_steel.thickness:
            thickness_min = design_steel.thickness * (1 - tolerance)
            thickness_max = design_steel.thickness * (1 + tolerance)
            query = query.filter(
                ModuleSteel.thickness >= thickness_min,
                ModuleSteel.thickness <= thickness_max
            )
        
        module_steels = query.limit(50).all()
        
        matches = []
        for steel in module_steels:
            match_info = {
                'steel': self._format_module_steel_basic(steel),
                'compatibility': self._check_compatibility(design_steel, steel),
                'size_difference': self._calculate_size_difference(design_steel, steel),
                'cost_comparison': self._compare_costs(design_steel, steel)
            }
            matches.append(match_info)
        
        return matches
    
    def _find_remainder_matches(self, db: Session, design_steel: DesignSteel, 
                              tolerance: float) -> List[Dict[str, Any]]:
        """
        查找匹配的余料
        
        Args:
            db: 数据库会话
            design_steel: 设计钢材
            tolerance: 容差
            
        Returns:
            匹配的余料列表
        """
        # 计算尺寸范围
        length_min = design_steel.length * (1 - tolerance)
        length_max = design_steel.length * (1 + tolerance)
        
        query = db.query(Remainder).filter(
            Remainder.deleted_at.is_(None),
            Remainder.is_waste == False,
            Remainder.length >= length_min,
            Remainder.length <= length_max
        )
        
        # 材料类型匹配
        if design_steel.material_type:
            query = query.filter(Remainder.material_type == design_steel.material_type)
        
        # 宽度匹配（如果有）
        if design_steel.width:
            width_min = design_steel.width * (1 - tolerance)
            width_max = design_steel.width * (1 + tolerance)
            query = query.filter(
                Remainder.width >= width_min,
                Remainder.width <= width_max
            )
        
        # 厚度匹配（如果有）
        if design_steel.thickness:
            thickness_min = design_steel.thickness * (1 - tolerance)
            thickness_max = design_steel.thickness * (1 + tolerance)
            query = query.filter(
                Remainder.thickness >= thickness_min,
                Remainder.thickness <= thickness_max
            )
        
        remainders = query.limit(30).all()
        
        matches = []
        for remainder in remainders:
            match_info = {
                'remainder': self._format_remainder_basic(remainder),
                'compatibility': self._check_remainder_compatibility(design_steel, remainder),
                'size_difference': self._calculate_remainder_size_difference(design_steel, remainder),
                'environmental_benefit': self._calculate_environmental_benefit(remainder)
            }
            matches.append(match_info)
        
        return matches
    
    def _calculate_match_score(self, design_steel: DesignSteel, 
                             module_steel: Dict[str, Any]) -> float:
        """
        计算匹配度分数
        
        Args:
            design_steel: 设计钢材
            module_steel: 模块钢材数据
            
        Returns:
            匹配度分数 (0-100)
        """
        score = 0.0
        
        # 尺寸匹配度 (40分)
        length_diff = abs(design_steel.length - module_steel['length']) / design_steel.length
        length_score = max(0, 40 * (1 - length_diff * 2))
        score += length_score
        
        if design_steel.width and module_steel['width']:
            width_diff = abs(design_steel.width - module_steel['width']) / design_steel.width
            width_score = max(0, 20 * (1 - width_diff * 2))
            score += width_score
        else:
            score += 15  # 部分分数，如果没有宽度要求
        
        if design_steel.thickness and module_steel['thickness']:
            thickness_diff = abs(design_steel.thickness - module_steel['thickness']) / design_steel.thickness
            thickness_score = max(0, 20 * (1 - thickness_diff * 2))
            score += thickness_score
        else:
            score += 15  # 部分分数，如果没有厚度要求
        
        # 材料类型匹配 (20分)
        if design_steel.material_type == module_steel['material_type']:
            score += 20
        
        # 库存可用性 (10分)
        if module_steel['available_quantity'] >= design_steel.quantity:
            score += 10
        elif module_steel['available_quantity'] > 0:
            score += 5
        
        # 成本优势 (10分)
        if module_steel['unit_price'] <= design_steel.unit_price:
            cost_advantage = (design_steel.unit_price - module_steel['unit_price']) / design_steel.unit_price
            score += min(10, cost_advantage * 20)
        
        return min(100, max(0, score))
    
    def _calculate_remainder_match_score(self, design_steel: DesignSteel, 
                                       remainder: Dict[str, Any]) -> float:
        """
        计算余料匹配度分数
        
        Args:
            design_steel: 设计钢材
            remainder: 余料数据
            
        Returns:
            匹配度分数 (0-100)
        """
        score = 0.0
        
        # 尺寸匹配度 (50分)
        length_diff = abs(design_steel.length - remainder['length']) / design_steel.length
        length_score = max(0, 50 * (1 - length_diff * 2))
        score += length_score
        
        if design_steel.width and remainder['width']:
            width_diff = abs(design_steel.width - remainder['width']) / design_steel.width
            width_score = max(0, 25 * (1 - width_diff * 2))
            score += width_score
        else:
            score += 20
        
        if design_steel.thickness and remainder['thickness']:
            thickness_diff = abs(design_steel.thickness - remainder['thickness']) / design_steel.thickness
            thickness_score = max(0, 25 * (1 - thickness_diff * 2))
            score += thickness_score
        else:
            score += 20
        
        # 材料类型匹配 (20分)
        if design_steel.material_type == remainder['material_type']:
            score += 20
        
        # 环保加分 (10分) - 使用余料有环保价值
        score += 10
        
        return min(100, max(0, score))
    
    def _check_compatibility(self, design_steel: DesignSteel, 
                           module_steel: ModuleSteel) -> Dict[str, Any]:
        """
        检查兼容性
        
        Args:
            design_steel: 设计钢材
            module_steel: 模块钢材
            
        Returns:
            兼容性信息
        """
        issues = []
        
        # 检查尺寸
        if module_steel.length < design_steel.length:
            issues.append(f"长度不足: 需要{design_steel.length}, 可用{module_steel.length}")
        
        if design_steel.width and module_steel.width and module_steel.width < design_steel.width:
            issues.append(f"宽度不足: 需要{design_steel.width}, 可用{module_steel.width}")
        
        if design_steel.thickness and module_steel.thickness and module_steel.thickness < design_steel.thickness:
            issues.append(f"厚度不足: 需要{design_steel.thickness}, 可用{module_steel.thickness}")
        
        # 检查材料
        if design_steel.material_type != module_steel.material_type:
            issues.append(f"材料类型不同: 需要{design_steel.material_type}, 可用{module_steel.material_type}")
        
        # 检查库存
        if module_steel.available_quantity < design_steel.quantity:
            issues.append(f"库存不足: 需要{design_steel.quantity}, 可用{module_steel.available_quantity}")
        
        return {
            'is_compatible': len(issues) == 0,
            'issues': issues,
            'compatibility_level': 'high' if len(issues) == 0 else 'medium' if len(issues) <= 2 else 'low'
        }
    
    def _check_remainder_compatibility(self, design_steel: DesignSteel, 
                                     remainder: Remainder) -> Dict[str, Any]:
        """
        检查余料兼容性
        
        Args:
            design_steel: 设计钢材
            remainder: 余料
            
        Returns:
            兼容性信息
        """
        issues = []
        
        # 检查尺寸
        if remainder.length < design_steel.length:
            issues.append(f"长度不足: 需要{design_steel.length}, 可用{remainder.length}")
        
        if design_steel.width and remainder.width and remainder.width < design_steel.width:
            issues.append(f"宽度不足: 需要{design_steel.width}, 可用{remainder.width}")
        
        if design_steel.thickness and remainder.thickness and remainder.thickness < design_steel.thickness:
            issues.append(f"厚度不足: 需要{design_steel.thickness}, 可用{remainder.thickness}")
        
        # 检查材料
        if design_steel.material_type != remainder.material_type:
            issues.append(f"材料类型不同: 需要{design_steel.material_type}, 可用{remainder.material_type}")
        
        # 检查状态
        if remainder.is_waste:
            issues.append("余料已标记为废料")
        
        return {
            'is_compatible': len(issues) == 0,
            'issues': issues,
            'compatibility_level': 'high' if len(issues) == 0 else 'medium' if len(issues) <= 2 else 'low'
        }
    
    def _calculate_size_difference(self, design_steel: DesignSteel, 
                                 module_steel: ModuleSteel) -> Dict[str, Any]:
        """
        计算尺寸差异
        
        Args:
            design_steel: 设计钢材
            module_steel: 模块钢材
            
        Returns:
            尺寸差异信息
        """
        return {
            'length_diff': module_steel.length - design_steel.length,
            'length_diff_percent': (module_steel.length - design_steel.length) / design_steel.length * 100,
            'width_diff': (module_steel.width - design_steel.width) if design_steel.width and module_steel.width else None,
            'thickness_diff': (module_steel.thickness - design_steel.thickness) if design_steel.thickness and module_steel.thickness else None
        }
    
    def _calculate_remainder_size_difference(self, design_steel: DesignSteel, 
                                           remainder: Remainder) -> Dict[str, Any]:
        """
        计算余料尺寸差异
        
        Args:
            design_steel: 设计钢材
            remainder: 余料
            
        Returns:
            尺寸差异信息
        """
        return {
            'length_diff': remainder.length - design_steel.length,
            'length_diff_percent': (remainder.length - design_steel.length) / design_steel.length * 100,
            'width_diff': (remainder.width - design_steel.width) if design_steel.width and remainder.width else None,
            'thickness_diff': (remainder.thickness - design_steel.thickness) if design_steel.thickness and remainder.thickness else None
        }
    
    def _compare_costs(self, design_steel: DesignSteel, 
                     module_steel: ModuleSteel) -> Dict[str, Any]:
        """
        比较成本
        
        Args:
            design_steel: 设计钢材
            module_steel: 模块钢材
            
        Returns:
            成本比较信息
        """
        cost_diff = module_steel.unit_price - design_steel.unit_price
        cost_diff_percent = cost_diff / design_steel.unit_price * 100 if design_steel.unit_price > 0 else 0
        
        return {
            'design_unit_price': design_steel.unit_price,
            'module_unit_price': module_steel.unit_price,
            'cost_difference': cost_diff,
            'cost_difference_percent': cost_diff_percent,
            'is_cheaper': cost_diff < 0,
            'savings_per_unit': abs(cost_diff) if cost_diff < 0 else 0
        }
    
    def _calculate_waste_reduction(self, design_steel: DesignSteel, 
                                 module_steel: Dict[str, Any]) -> float:
        """
        计算废料减少量
        
        Args:
            design_steel: 设计钢材
            module_steel: 模块钢材数据
            
        Returns:
            废料减少量（重量）
        """
        # 简化计算：基于尺寸差异估算废料减少
        if module_steel['length'] <= design_steel.length:
            return 0
        
        excess_length = module_steel['length'] - design_steel.length
        width = module_steel['width'] or design_steel.width or 1
        thickness = module_steel['thickness'] or design_steel.thickness or 1
        
        # 估算废料重量（简化计算）
        waste_volume = excess_length * width * thickness
        steel_density = 7.85  # kg/dm³
        
        return waste_volume * steel_density / 1000  # 转换为kg
    
    def _calculate_environmental_benefit(self, remainder: Remainder) -> Dict[str, Any]:
        """
        计算环保效益
        
        Args:
            remainder: 余料
            
        Returns:
            环保效益信息
        """
        # 使用余料的环保效益
        weight = remainder.weight or 0
        co2_reduction = weight * 2.3  # 每kg钢材约减少2.3kg CO2排放
        
        return {
            'weight_reused': weight,
            'co2_reduction_kg': co2_reduction,
            'resource_conservation': 'high',
            'waste_diversion': True
        }
    
    def _get_recommendation_type(self, match: Dict[str, Any]) -> str:
        """
        获取推荐类型
        
        Args:
            match: 匹配信息
            
        Returns:
            推荐类型
        """
        if match['source_type'] == 'remainder':
            return 'waste_reduction'
        elif match['match_score'] >= 90:
            return 'perfect_match'
        elif match['match_score'] >= 70:
            return 'good_match'
        else:
            return 'acceptable_match'
    
    def _find_similar_module_steels(self, db: Session, 
                                  reference: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        查找相似的模块钢材
        
        Args:
            db: 数据库会话
            reference: 参考规格
            
        Returns:
            相似钢材列表
        """
        # 实现相似钢材查找逻辑
        # 这里简化实现
        return []
    
    def _find_similar_design_steels(self, db: Session, 
                                  reference: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        查找相似的设计钢材
        
        Args:
            db: 数据库会话
            reference: 参考规格
            
        Returns:
            相似钢材列表
        """
        # 实现相似钢材查找逻辑
        # 这里简化实现
        return []
    
    def _format_design_steel_basic(self, design_steel: DesignSteel) -> Dict[str, Any]:
        """
        格式化设计钢材基本信息
        
        Args:
            design_steel: 设计钢材对象
            
        Returns:
            格式化后的数据
        """
        return {
            'id': design_steel.id,
            'name': design_steel.name,
            'length': design_steel.length,
            'width': design_steel.width,
            'thickness': design_steel.thickness,
            'material_type': design_steel.material_type,
            'quantity': design_steel.quantity,
            'unit_price': design_steel.unit_price
        }
    
    def _format_module_steel_basic(self, module_steel: ModuleSteel) -> Dict[str, Any]:
        """
        格式化模块钢材基本信息
        
        Args:
            module_steel: 模块钢材对象
            
        Returns:
            格式化后的数据
        """
        return {
            'id': module_steel.id,
            'name': module_steel.name,
            'length': module_steel.length,
            'width': module_steel.width,
            'thickness': module_steel.thickness,
            'material_type': module_steel.material_type,
            'available_quantity': module_steel.available_quantity,
            'unit_price': module_steel.unit_price,
            'location': module_steel.location
        }
    
    def _format_remainder_basic(self, remainder: Remainder) -> Dict[str, Any]:
        """
        格式化余料基本信息
        
        Args:
            remainder: 余料对象
            
        Returns:
            格式化后的数据
        """
        return {
            'id': remainder.id,
            'length': remainder.length,
            'width': remainder.width,
            'thickness': remainder.thickness,
            'material_type': remainder.material_type,
            'weight': remainder.weight,
            'estimated_value': remainder.estimated_value,
            'location': remainder.location,
            'created_at': remainder.created_at.isoformat() if remainder.created_at else None
        }