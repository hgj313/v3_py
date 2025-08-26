# -*- coding: utf-8 -*-
"""
余料分析统计服务
提供余料数据分析和统计功能
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy import func, and_, or_
from collections import defaultdict

from app import db
from app.models.remainder import Remainder

logger = logging.getLogger(__name__)


class RemainderAnalyticsService:
    """余料分析统计服务类"""
    
    def __init__(self):
        pass
    
    def get_remainder_summary(self, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """获取余料汇总信息"""
        try:
            query = Remainder.query
            
            # 应用过滤条件
            if filters:
                query = self._apply_filters(query, filters)
            
            # 基础统计
            total_count = query.count()
            
            # 按状态统计
            status_stats = db.session.query(
                Remainder.status,
                func.count(Remainder.id).label('count'),
                func.sum(Remainder.quantity).label('total_quantity'),
                func.sum(Remainder.unit_price * Remainder.quantity).label('total_value')
            ).group_by(Remainder.status).all()
            
            status_summary = {}
            for stat in status_stats:
                status_summary[stat.status] = {
                    'count': stat.count,
                    'total_quantity': float(stat.total_quantity or 0),
                    'total_value': float(stat.total_value or 0)
                }
            
            # 按材料类型统计
            material_stats = db.session.query(
                Remainder.material_type,
                func.count(Remainder.id).label('count'),
                func.sum(Remainder.quantity).label('total_quantity'),
                func.avg(Remainder.unit_price).label('avg_price')
            ).group_by(Remainder.material_type).all()
            
            material_summary = {}
            for stat in material_stats:
                material_summary[stat.material_type] = {
                    'count': stat.count,
                    'total_quantity': float(stat.total_quantity or 0),
                    'avg_price': float(stat.avg_price or 0)
                }
            
            # 总价值统计
            total_value = db.session.query(
                func.sum(Remainder.unit_price * Remainder.quantity)
            ).scalar() or 0
            
            return {
                'success': True,
                'summary': {
                    'total_count': total_count,
                    'total_value': float(total_value),
                    'status_breakdown': status_summary,
                    'material_breakdown': material_summary,
                    'generated_at': datetime.now().isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"获取余料汇总失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取汇总失败: {str(e)}"
            }
    
    def get_aging_analysis(self, days_threshold: int = 90) -> Dict[str, Any]:
        """获取老化分析"""
        try:
            threshold_date = datetime.now() - timedelta(days=days_threshold)
            
            # 老化余料统计
            aging_remainders = Remainder.query.filter(
                Remainder.status == 'available',
                Remainder.created_at < threshold_date
            ).all()
            
            # 按老化程度分类
            aging_categories = {
                'slightly_aged': [],  # 90-180天
                'moderately_aged': [],  # 180-365天
                'heavily_aged': []  # 365天以上
            }
            
            total_aging_value = 0
            
            for remainder in aging_remainders:
                days_old = (datetime.now() - remainder.created_at).days
                value = remainder.unit_price * remainder.quantity
                total_aging_value += value
                
                remainder_info = {
                    'id': remainder.id,
                    'material_type': remainder.material_type,
                    'dimensions': f"{remainder.length}x{remainder.width}x{remainder.thickness}",
                    'quantity': remainder.quantity,
                    'value': value,
                    'days_old': days_old,
                    'location': remainder.location
                }
                
                if days_old < 180:
                    aging_categories['slightly_aged'].append(remainder_info)
                elif days_old < 365:
                    aging_categories['moderately_aged'].append(remainder_info)
                else:
                    aging_categories['heavily_aged'].append(remainder_info)
            
            # 生成老化建议
            recommendations = self._generate_aging_recommendations(aging_categories)
            
            return {
                'success': True,
                'aging_analysis': {
                    'threshold_days': days_threshold,
                    'total_aging_count': len(aging_remainders),
                    'total_aging_value': total_aging_value,
                    'categories': {
                        'slightly_aged': {
                            'count': len(aging_categories['slightly_aged']),
                            'items': aging_categories['slightly_aged']
                        },
                        'moderately_aged': {
                            'count': len(aging_categories['moderately_aged']),
                            'items': aging_categories['moderately_aged']
                        },
                        'heavily_aged': {
                            'count': len(aging_categories['heavily_aged']),
                            'items': aging_categories['heavily_aged']
                        }
                    },
                    'recommendations': recommendations,
                    'generated_at': datetime.now().isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"获取老化分析失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取老化分析失败: {str(e)}"
            }
    
    def get_utilization_report(self, period_days: int = 30) -> Dict[str, Any]:
        """获取利用率报告"""
        try:
            start_date = datetime.now() - timedelta(days=period_days)
            
            # 期间内的余料使用情况
            used_remainders = Remainder.query.filter(
                Remainder.status == 'used',
                Remainder.updated_at >= start_date
            ).all()
            
            # 期间内新增的余料
            new_remainders = Remainder.query.filter(
                Remainder.created_at >= start_date
            ).all()
            
            # 计算利用率
            total_new_quantity = sum(r.quantity for r in new_remainders)
            total_used_quantity = sum(r.quantity for r in used_remainders)
            
            utilization_rate = 0
            if total_new_quantity > 0:
                utilization_rate = (total_used_quantity / total_new_quantity) * 100
            
            # 按材料类型分析利用率
            material_utilization = defaultdict(lambda: {'new': 0, 'used': 0})
            
            for remainder in new_remainders:
                material_utilization[remainder.material_type]['new'] += remainder.quantity
            
            for remainder in used_remainders:
                material_utilization[remainder.material_type]['used'] += remainder.quantity
            
            material_rates = {}
            for material, data in material_utilization.items():
                if data['new'] > 0:
                    rate = (data['used'] / data['new']) * 100
                else:
                    rate = 0
                material_rates[material] = {
                    'new_quantity': data['new'],
                    'used_quantity': data['used'],
                    'utilization_rate': rate
                }
            
            # 浪费分析
            waste_remainders = Remainder.query.filter(
                Remainder.status == 'waste',
                Remainder.updated_at >= start_date
            ).all()
            
            total_waste_quantity = sum(r.quantity for r in waste_remainders)
            total_waste_value = sum(r.unit_price * r.quantity for r in waste_remainders)
            
            # 生成利用率建议
            utilization_recommendations = self._generate_utilization_recommendations(
                utilization_rate, material_rates, total_waste_value
            )
            
            return {
                'success': True,
                'utilization_report': {
                    'period_days': period_days,
                    'overall_utilization_rate': utilization_rate,
                    'total_new_quantity': total_new_quantity,
                    'total_used_quantity': total_used_quantity,
                    'total_waste_quantity': total_waste_quantity,
                    'total_waste_value': total_waste_value,
                    'material_utilization': material_rates,
                    'recommendations': utilization_recommendations,
                    'generated_at': datetime.now().isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"获取利用率报告失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取利用率报告失败: {str(e)}"
            }
    
    def get_trend_analysis(self, months: int = 6) -> Dict[str, Any]:
        """获取趋势分析"""
        try:
            trends = []
            
            for i in range(months):
                month_start = datetime.now().replace(day=1) - timedelta(days=30*i)
                month_end = month_start + timedelta(days=30)
                
                # 当月统计
                month_remainders = Remainder.query.filter(
                    Remainder.created_at >= month_start,
                    Remainder.created_at < month_end
                ).all()
                
                month_used = Remainder.query.filter(
                    Remainder.status == 'used',
                    Remainder.updated_at >= month_start,
                    Remainder.updated_at < month_end
                ).count()
                
                month_waste = Remainder.query.filter(
                    Remainder.status == 'waste',
                    Remainder.updated_at >= month_start,
                    Remainder.updated_at < month_end
                ).count()
                
                trends.append({
                    'month': month_start.strftime('%Y-%m'),
                    'new_count': len(month_remainders),
                    'used_count': month_used,
                    'waste_count': month_waste,
                    'total_value': sum(r.unit_price * r.quantity for r in month_remainders)
                })
            
            trends.reverse()  # 按时间正序排列
            
            return {
                'success': True,
                'trend_analysis': {
                    'months': months,
                    'trends': trends,
                    'generated_at': datetime.now().isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"获取趋势分析失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取趋势分析失败: {str(e)}"
            }
    
    def _apply_filters(self, query, filters: Dict[str, Any]):
        """应用过滤条件"""
        if 'status' in filters:
            query = query.filter(Remainder.status == filters['status'])
        
        if 'material_type' in filters:
            query = query.filter(Remainder.material_type == filters['material_type'])
        
        if 'location' in filters:
            query = query.filter(Remainder.location == filters['location'])
        
        if 'date_from' in filters:
            query = query.filter(Remainder.created_at >= filters['date_from'])
        
        if 'date_to' in filters:
            query = query.filter(Remainder.created_at <= filters['date_to'])
        
        return query
    
    def _generate_aging_recommendations(self, aging_categories: Dict) -> List[str]:
        """生成老化建议"""
        recommendations = []
        
        if aging_categories['heavily_aged']:
            recommendations.append(
                f"发现 {len(aging_categories['heavily_aged'])} 件严重老化余料（超过1年），建议立即处理或回收"
            )
        
        if aging_categories['moderately_aged']:
            recommendations.append(
                f"发现 {len(aging_categories['moderately_aged'])} 件中度老化余料（6个月-1年），建议优先使用"
            )
        
        if aging_categories['slightly_aged']:
            recommendations.append(
                f"发现 {len(aging_categories['slightly_aged'])} 件轻度老化余料（3-6个月），建议加强推广使用"
            )
        
        return recommendations
    
    def _generate_utilization_recommendations(self, utilization_rate: float, 
                                            material_rates: Dict, 
                                            waste_value: float) -> List[str]:
        """生成利用率建议"""
        recommendations = []
        
        if utilization_rate < 50:
            recommendations.append("整体利用率偏低，建议加强余料推广和匹配")
        elif utilization_rate > 80:
            recommendations.append("利用率良好，继续保持当前管理水平")
        
        # 找出利用率最低的材料类型
        low_utilization_materials = [
            material for material, data in material_rates.items() 
            if data['utilization_rate'] < 30
        ]
        
        if low_utilization_materials:
            recommendations.append(
                f"以下材料类型利用率较低：{', '.join(low_utilization_materials)}，建议重点关注"
            )
        
        if waste_value > 10000:  # 假设10000为高浪费阈值
            recommendations.append(f"浪费价值较高（{waste_value:.2f}），建议分析浪费原因并改进")
        
        return recommendations