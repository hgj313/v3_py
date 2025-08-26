# -*- coding: utf-8 -*-
"""
余料匹配和推荐服务
提供余料匹配、推荐和评分功能
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy import and_, or_

from app.models.remainder import Remainder
from app.models.steel import DesignSteel
from .validation import RemainderValidationService
from .utils import RemainderUtilsService

logger = logging.getLogger(__name__)


class RemainderMatchingService:
    """余料匹配和推荐服务类"""
    
    def __init__(self):
        self.validation_service = RemainderValidationService()
        self.utils_service = RemainderUtilsService()
    
    def find_suitable_remainders(self, design_steel_id: int, 
                                max_results: int = 10) -> Dict[str, Any]:
        """查找适合的余料"""
        try:
            design_steel = DesignSteel.query.get(design_steel_id)
            if not design_steel:
                return {
                    'success': False,
                    'error': f"设计钢材 {design_steel_id} 不存在"
                }
            
            # 基础查询条件
            query = Remainder.query.filter(
                Remainder.status == 'available',
                Remainder.material_type == design_steel.material_type
            )
            
            # 尺寸筛选
            query = query.filter(
                Remainder.length >= design_steel.length,
                Remainder.width >= design_steel.width,
                Remainder.thickness >= design_steel.thickness
            )
            
            remainders = query.all()
            
            # 计算匹配分数并排序
            scored_remainders = []
            for remainder in remainders:
                score = self._calculate_match_score(design_steel, remainder)
                scored_remainders.append({
                    'remainder': remainder.to_dict(),
                    'match_score': score,
                    'waste_percentage': self._calculate_waste_percentage(
                        design_steel, remainder
                    ),
                    'cost_efficiency': self._calculate_cost_efficiency(
                        design_steel, remainder
                    )
                })
            
            # 按匹配分数排序
            scored_remainders.sort(key=lambda x: x['match_score'], reverse=True)
            
            return {
                'success': True,
                'suitable_remainders': scored_remainders[:max_results],
                'total_found': len(scored_remainders)
            }
            
        except Exception as e:
            logger.error(f"查找适合余料失败: {str(e)}")
            return {
                'success': False,
                'error': f"查找失败: {str(e)}"
            }
    
    def get_remainder_recommendations(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """获取余料推荐"""
        try:
            recommendations = {
                'high_value_unused': self._get_high_value_unused_remainders(),
                'aging_remainders': self._get_aging_remainders(),
                'optimal_matches': self._get_optimal_matches(),
                'recycling_candidates': self._get_recycling_candidates()
            }
            
            return {
                'success': True,
                'recommendations': recommendations
            }
            
        except Exception as e:
            logger.error(f"获取余料推荐失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取推荐失败: {str(e)}"
            }
    
    def batch_find_matches(self, design_steel_ids: List[int]) -> Dict[str, Any]:
        """批量查找匹配余料"""
        try:
            results = {}
            
            for design_steel_id in design_steel_ids:
                match_result = self.find_suitable_remainders(design_steel_id, 5)
                if match_result['success']:
                    results[design_steel_id] = match_result['suitable_remainders']
                else:
                    results[design_steel_id] = []
            
            return {
                'success': True,
                'batch_matches': results
            }
            
        except Exception as e:
            logger.error(f"批量查找匹配失败: {str(e)}")
            return {
                'success': False,
                'error': f"批量查找失败: {str(e)}"
            }
    
    def _calculate_match_score(self, design_steel: DesignSteel, 
                              remainder: Remainder) -> float:
        """计算匹配分数"""
        try:
            score = 0.0
            
            # 材料类型匹配 (30%)
            if design_steel.material_type == remainder.material_type:
                score += 30
            
            # 尺寸匹配度 (40%)
            length_ratio = design_steel.length / remainder.length
            width_ratio = design_steel.width / remainder.width
            thickness_ratio = design_steel.thickness / remainder.thickness
            
            # 尺寸利用率越高分数越高
            size_score = (length_ratio + width_ratio + thickness_ratio) / 3 * 40
            score += min(size_score, 40)  # 最高40分
            
            # 质量等级匹配 (15%)
            if hasattr(design_steel, 'quality_grade') and hasattr(remainder, 'quality_grade'):
                if design_steel.quality_grade == remainder.quality_grade:
                    score += 15
                elif abs(ord(design_steel.quality_grade) - ord(remainder.quality_grade)) <= 1:
                    score += 10
            
            # 位置便利性 (10%)
            if hasattr(design_steel, 'location') and hasattr(remainder, 'location'):
                if design_steel.location == remainder.location:
                    score += 10
                elif design_steel.location and remainder.location:
                    # 简单的位置相似性检查
                    if design_steel.location.split('-')[0] == remainder.location.split('-')[0]:
                        score += 5
            
            # 新鲜度加分 (5%)
            if remainder.created_at:
                days_old = (datetime.now() - remainder.created_at).days
                if days_old < 30:
                    score += 5
                elif days_old < 90:
                    score += 3
            
            return min(score, 100.0)  # 最高100分
            
        except Exception as e:
            logger.error(f"计算匹配分数失败: {str(e)}")
            return 0.0
    
    def _calculate_waste_percentage(self, design_steel: DesignSteel, 
                                   remainder: Remainder) -> float:
        """计算浪费百分比"""
        try:
            design_volume = (design_steel.length * design_steel.width * 
                           design_steel.thickness)
            remainder_volume = (remainder.length * remainder.width * 
                              remainder.thickness)
            
            if remainder_volume == 0:
                return 100.0
            
            waste_volume = remainder_volume - design_volume
            waste_percentage = (waste_volume / remainder_volume) * 100
            
            return max(0.0, waste_percentage)
            
        except Exception as e:
            logger.error(f"计算浪费百分比失败: {str(e)}")
            return 0.0
    
    def _calculate_cost_efficiency(self, design_steel: DesignSteel, 
                                  remainder: Remainder) -> float:
        """计算成本效率"""
        try:
            if not remainder.unit_price or remainder.unit_price == 0:
                return 0.0
            
            # 假设设计钢材有市场价格
            market_price = getattr(design_steel, 'market_price', remainder.unit_price * 1.2)
            
            if market_price == 0:
                return 0.0
            
            cost_efficiency = (market_price - remainder.unit_price) / market_price * 100
            return max(0.0, cost_efficiency)
            
        except Exception as e:
            logger.error(f"计算成本效率失败: {str(e)}")
            return 0.0
    
    def _get_high_value_unused_remainders(self) -> List[Dict[str, Any]]:
        """获取高价值未使用余料"""
        try:
            # 查找价值高且长时间未使用的余料
            threshold_date = datetime.now() - timedelta(days=90)
            
            remainders = Remainder.query.filter(
                Remainder.status == 'available',
                Remainder.created_at < threshold_date,
                Remainder.unit_price > 100  # 假设100为高价值阈值
            ).order_by(Remainder.unit_price.desc()).limit(10).all()
            
            return [{
                'remainder': remainder.to_dict(),
                'value': remainder.unit_price * remainder.quantity,
                'days_unused': (datetime.now() - remainder.created_at).days
            } for remainder in remainders]
            
        except Exception as e:
            logger.error(f"获取高价值未使用余料失败: {str(e)}")
            return []
    
    def _get_aging_remainders(self) -> List[Dict[str, Any]]:
        """获取老化余料"""
        try:
            # 查找超过6个月的余料
            threshold_date = datetime.now() - timedelta(days=180)
            
            remainders = Remainder.query.filter(
                Remainder.status == 'available',
                Remainder.created_at < threshold_date
            ).order_by(Remainder.created_at.asc()).limit(10).all()
            
            return [{
                'remainder': remainder.to_dict(),
                'days_old': (datetime.now() - remainder.created_at).days,
                'recommendation': '建议优先使用或考虑回收'
            } for remainder in remainders]
            
        except Exception as e:
            logger.error(f"获取老化余料失败: {str(e)}")
            return []
    
    def _get_optimal_matches(self) -> List[Dict[str, Any]]:
        """获取最优匹配建议"""
        try:
            # 查找最近的设计钢材需求
            recent_designs = DesignSteel.query.filter(
                DesignSteel.created_at > datetime.now() - timedelta(days=30)
            ).limit(5).all()
            
            optimal_matches = []
            for design in recent_designs:
                match_result = self.find_suitable_remainders(design.id, 1)
                if match_result['success'] and match_result['suitable_remainders']:
                    best_match = match_result['suitable_remainders'][0]
                    optimal_matches.append({
                        'design_steel': design.to_dict(),
                        'best_remainder': best_match['remainder'],
                        'match_score': best_match['match_score'],
                        'waste_percentage': best_match['waste_percentage']
                    })
            
            return optimal_matches
            
        except Exception as e:
            logger.error(f"获取最优匹配失败: {str(e)}")
            return []
    
    def _get_recycling_candidates(self) -> List[Dict[str, Any]]:
        """获取回收候选余料"""
        try:
            # 查找小尺寸、低价值或损坏的余料
            candidates = Remainder.query.filter(
                Remainder.status == 'available',
                or_(
                    and_(Remainder.length < 100, Remainder.width < 100),
                    Remainder.unit_price < 10,
                    Remainder.quality_grade.in_(['D', 'E'])
                )
            ).limit(10).all()
            
            return [{
                'remainder': remainder.to_dict(),
                'reason': self._get_recycling_reason(remainder),
                'estimated_value': remainder.unit_price * remainder.quantity * 0.3  # 回收价值约30%
            } for remainder in candidates]
            
        except Exception as e:
            logger.error(f"获取回收候选余料失败: {str(e)}")
            return []
    
    def _get_recycling_reason(self, remainder: Remainder) -> str:
        """获取回收原因"""
        reasons = []
        
        if remainder.length < 100 or remainder.width < 100:
            reasons.append('尺寸过小')
        
        if remainder.unit_price < 10:
            reasons.append('价值较低')
        
        if hasattr(remainder, 'quality_grade') and remainder.quality_grade in ['D', 'E']:
            reasons.append('质量等级较低')
        
        if remainder.created_at and (datetime.now() - remainder.created_at).days > 365:
            reasons.append('存放时间过长')
        
        return '、'.join(reasons) if reasons else '建议回收'