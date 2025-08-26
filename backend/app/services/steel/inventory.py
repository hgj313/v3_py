# -*- coding: utf-8 -*-
"""
钢材库存管理模块

处理钢材库存的汇总、分析、报告等功能
"""

from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc, case
from datetime import datetime, timedelta
import logging

from app.models.steel import DesignSteel, ModuleSteel
from app.models.remainder import Remainder
from app.core.database import get_db, get_session
from .utils import SteelUtils

logger = logging.getLogger(__name__)

class SteelInventoryService:
    """钢材库存服务类"""
    
    def __init__(self):
        self.utils = SteelUtils()
    
    def get_inventory_summary(self) -> Dict[str, Any]:
        """
        获取库存汇总信息
        
        Returns:
            库存汇总数据
        """
        try:
            db = get_session()
            
            # 设计钢材统计
            design_stats = self._get_design_steel_summary(db)
            
            # 模块钢材统计
            module_stats = self._get_module_steel_summary(db)
            
            # 余料统计
            remainder_stats = self._get_remainder_summary(db)
            
            # 总体统计
            total_value = (
                design_stats['total_value'] + 
                module_stats['total_value'] + 
                remainder_stats['total_value']
            )
            
            total_weight = (
                design_stats['total_weight'] + 
                module_stats['total_weight'] + 
                remainder_stats['total_weight']
            )
            
            return {
                'success': True,
                'summary': {
                    'design_steels': design_stats,
                    'module_steels': module_stats,
                    'remainders': remainder_stats,
                    'totals': {
                        'total_value': total_value,
                        'total_weight': total_weight,
                        'total_items': (
                            design_stats['count'] + 
                            module_stats['count'] + 
                            remainder_stats['count']
                        )
                    }
                },
                'generated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取库存汇总失败: {str(e)}")
            return {
                'success': False,
                'message': f'获取库存汇总失败: {str(e)}'
            }
    
    def get_material_distribution(self) -> Dict[str, Any]:
        """
        获取材料分布统计
        
        Returns:
            材料分布数据
        """
        try:
            db = get_session()
            
            # 设计钢材材料分布
            design_materials = db.query(
                DesignSteel.material_type,
                func.count(DesignSteel.id).label('count'),
                func.sum(DesignSteel.quantity).label('quantity'),
                func.sum(DesignSteel.unit_price * DesignSteel.quantity).label('value')
            ).filter(
                DesignSteel.deleted_at.is_(None)
            ).group_by(DesignSteel.material_type).all()
            
            # 模块钢材材料分布
            module_materials = db.query(
                ModuleSteel.material_type,
                func.count(ModuleSteel.id).label('count'),
                func.sum(ModuleSteel.quantity).label('quantity'),
                func.sum(ModuleSteel.unit_price * ModuleSteel.quantity).label('value')
            ).filter(
                ModuleSteel.deleted_at.is_(None)
            ).group_by(ModuleSteel.material_type).all()
            
            # 余料材料分布
            remainder_materials = db.query(
                Remainder.material_type,
                func.count(Remainder.id).label('count'),
                func.sum(case((Remainder.is_waste == False, 1), else_=0)).label('usable_count'),
                func.sum(Remainder.estimated_value).label('value')
            ).filter(
                Remainder.deleted_at.is_(None)
            ).group_by(Remainder.material_type).all()
            
            # 合并材料统计
            material_summary = {}
            
            # 处理设计钢材
            for stat in design_materials:
                material = stat.material_type or 'Unknown'
                if material not in material_summary:
                    material_summary[material] = {
                        'material_type': material,
                        'design_count': 0,
                        'module_count': 0,
                        'remainder_count': 0,
                        'total_count': 0,
                        'total_quantity': 0,
                        'total_value': 0.0
                    }
                
                material_summary[material]['design_count'] = stat.count
                material_summary[material]['total_count'] += stat.count
                material_summary[material]['total_quantity'] += stat.quantity or 0
                material_summary[material]['total_value'] += stat.value or 0
            
            # 处理模块钢材
            for stat in module_materials:
                material = stat.material_type or 'Unknown'
                if material not in material_summary:
                    material_summary[material] = {
                        'material_type': material,
                        'design_count': 0,
                        'module_count': 0,
                        'remainder_count': 0,
                        'total_count': 0,
                        'total_quantity': 0,
                        'total_value': 0.0
                    }
                
                material_summary[material]['module_count'] = stat.count
                material_summary[material]['total_count'] += stat.count
                material_summary[material]['total_quantity'] += stat.quantity or 0
                material_summary[material]['total_value'] += stat.value or 0
            
            # 处理余料
            for stat in remainder_materials:
                material = stat.material_type or 'Unknown'
                if material not in material_summary:
                    material_summary[material] = {
                        'material_type': material,
                        'design_count': 0,
                        'module_count': 0,
                        'remainder_count': 0,
                        'total_count': 0,
                        'total_quantity': 0,
                        'total_value': 0.0
                    }
                
                material_summary[material]['remainder_count'] = stat.count
                material_summary[material]['total_count'] += stat.count
                material_summary[material]['total_value'] += stat.value or 0
            
            return {
                'success': True,
                'distribution': list(material_summary.values()),
                'generated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取材料分布失败: {str(e)}")
            return {
                'success': False,
                'message': f'获取材料分布失败: {str(e)}'
            }
    
    def get_inventory_alerts(self) -> Dict[str, Any]:
        """
        获取库存警告信息
        
        Returns:
            库存警告数据
        """
        try:
            db = get_session()
            
            alerts = []
            
            # 低库存警告
            low_stock_steels = db.query(ModuleSteel).filter(
                ModuleSteel.deleted_at.is_(None),
                ModuleSteel.available_quantity <= 5
            ).all()
            
            for steel in low_stock_steels:
                alerts.append({
                    'type': 'low_stock',
                    'severity': 'critical' if steel.available_quantity == 0 else 'warning',
                    'item_type': 'module_steel',
                    'item_id': steel.id,
                    'item_name': steel.name,
                    'message': f'模块钢材 {steel.name} 库存不足，当前可用: {steel.available_quantity}',
                    'current_stock': steel.available_quantity,
                    'recommended_action': '补充库存' if steel.available_quantity == 0 else '关注库存变化'
                })
            
            # 过期余料警告
            old_remainders = db.query(Remainder).filter(
                Remainder.deleted_at.is_(None),
                Remainder.is_waste == False,
                Remainder.created_at < datetime.utcnow() - timedelta(days=90)
            ).all()
            
            for remainder in old_remainders:
                alerts.append({
                    'type': 'aging_remainder',
                    'severity': 'warning',
                    'item_type': 'remainder',
                    'item_id': remainder.id,
                    'item_name': f'{remainder.length}x{remainder.width or "N/A"}x{remainder.thickness or "N/A"}',
                    'message': f'余料已存放{(datetime.utcnow() - remainder.created_at).days}天，建议处理',
                    'age_days': (datetime.utcnow() - remainder.created_at).days,
                    'recommended_action': '考虑使用或标记为废料'
                })
            
            # 高价值未使用钢材警告
            high_value_unused = db.query(ModuleSteel).filter(
                ModuleSteel.deleted_at.is_(None),
                ModuleSteel.unit_price > 1000,
                ModuleSteel.reserved_quantity == 0,
                ModuleSteel.created_at < datetime.utcnow() - timedelta(days=30)
            ).all()
            
            for steel in high_value_unused:
                alerts.append({
                    'type': 'high_value_unused',
                    'severity': 'info',
                    'item_type': 'module_steel',
                    'item_id': steel.id,
                    'item_name': steel.name,
                    'message': f'高价值钢材 {steel.name} (单价: {steel.unit_price}) 长期未使用',
                    'unit_price': steel.unit_price,
                    'unused_days': (datetime.utcnow() - steel.created_at).days,
                    'recommended_action': '检查是否需要调整采购计划'
                })
            
            # 按严重程度排序
            severity_order = {'critical': 0, 'warning': 1, 'info': 2}
            alerts.sort(key=lambda x: severity_order.get(x['severity'], 3))
            
            return {
                'success': True,
                'alerts': alerts,
                'summary': {
                    'total_alerts': len(alerts),
                    'critical_count': len([a for a in alerts if a['severity'] == 'critical']),
                    'warning_count': len([a for a in alerts if a['severity'] == 'warning']),
                    'info_count': len([a for a in alerts if a['severity'] == 'info'])
                },
                'generated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取库存警告失败: {str(e)}")
            return {
                'success': False,
                'message': f'获取库存警告失败: {str(e)}'
            }
    
    def get_inventory_trends(self, days: int = 30) -> Dict[str, Any]:
        """
        获取库存趋势分析
        
        Args:
            days: 分析天数
            
        Returns:
            趋势分析数据
        """
        try:
            db = get_session()
            
            start_date = datetime.utcnow() - timedelta(days=days)
            
            # 每日新增统计
            daily_additions = db.query(
                func.date(ModuleSteel.created_at).label('date'),
                func.count(ModuleSteel.id).label('count'),
                func.sum(ModuleSteel.quantity).label('quantity')
            ).filter(
                ModuleSteel.created_at >= start_date,
                ModuleSteel.deleted_at.is_(None)
            ).group_by(func.date(ModuleSteel.created_at)).all()
            
            # 每日消耗统计（通过预留量变化）
            # 这里简化处理，实际应该记录库存变化日志
            
            # 库存价值趋势
            value_trend = []
            for i in range(days):
                date = datetime.utcnow() - timedelta(days=i)
                
                # 计算该日期的总库存价值
                daily_value = db.query(
                    func.sum(ModuleSteel.unit_price * ModuleSteel.quantity)
                ).filter(
                    ModuleSteel.created_at <= date,
                    or_(
                        ModuleSteel.deleted_at.is_(None),
                        ModuleSteel.deleted_at > date
                    )
                ).scalar() or 0
                
                value_trend.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'total_value': float(daily_value)
                })
            
            value_trend.reverse()  # 按时间正序排列
            
            return {
                'success': True,
                'trends': {
                    'daily_additions': [
                        {
                            'date': str(stat.date),
                            'count': stat.count,
                            'quantity': stat.quantity or 0
                        }
                        for stat in daily_additions
                    ],
                    'value_trend': value_trend,
                    'analysis': {
                        'period_days': days,
                        'total_additions': sum(stat.count for stat in daily_additions),
                        'avg_daily_additions': sum(stat.count for stat in daily_additions) / max(len(daily_additions), 1),
                        'current_value': value_trend[-1]['total_value'] if value_trend else 0,
                        'value_change': (
                            value_trend[-1]['total_value'] - value_trend[0]['total_value']
                            if len(value_trend) >= 2 else 0
                        )
                    }
                },
                'generated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取库存趋势失败: {str(e)}")
            return {
                'success': False,
                'message': f'获取库存趋势失败: {str(e)}'
            }
    
    def get_utilization_report(self) -> Dict[str, Any]:
        """
        获取库存利用率报告
        
        Returns:
            利用率报告数据
        """
        try:
            db = get_session()
            
            # 模块钢材利用率
            module_utilization = db.query(
                func.sum(ModuleSteel.quantity).label('total_quantity'),
                func.sum(ModuleSteel.available_quantity).label('available_quantity'),
                func.sum(ModuleSteel.reserved_quantity).label('reserved_quantity')
            ).filter(
                ModuleSteel.deleted_at.is_(None)
            ).first()
            
            total_qty = module_utilization.total_quantity or 0
            available_qty = module_utilization.available_quantity or 0
            reserved_qty = module_utilization.reserved_quantity or 0
            
            utilization_rate = (reserved_qty / total_qty * 100) if total_qty > 0 else 0
            
            # 按材料类型的利用率
            material_utilization = db.query(
                ModuleSteel.material_type,
                func.sum(ModuleSteel.quantity).label('total_quantity'),
                func.sum(ModuleSteel.reserved_quantity).label('reserved_quantity')
            ).filter(
                ModuleSteel.deleted_at.is_(None)
            ).group_by(ModuleSteel.material_type).all()
            
            material_rates = []
            for stat in material_utilization:
                rate = (
                    (stat.reserved_quantity or 0) / (stat.total_quantity or 1) * 100
                )
                material_rates.append({
                    'material_type': stat.material_type,
                    'total_quantity': stat.total_quantity or 0,
                    'reserved_quantity': stat.reserved_quantity or 0,
                    'utilization_rate': round(rate, 2)
                })
            
            # 余料利用情况
            remainder_stats = db.query(
                func.count(Remainder.id).label('total_count'),
                func.sum(case((Remainder.is_waste == False, 1), else_=0)).label('usable_count'),
            func.sum(case((Remainder.is_waste == True, 1), else_=0)).label('waste_count'),
            ).filter(
                Remainder.deleted_at.is_(None)
            ).first()
            
            total_remainders = remainder_stats.total_count or 0
            usable_remainders = remainder_stats.usable_count or 0
            waste_remainders = remainder_stats.waste_count or 0
            
            remainder_utilization_rate = (
                (total_remainders - usable_remainders) / total_remainders * 100
                if total_remainders > 0 else 0
            )
            
            return {
                'success': True,
                'utilization': {
                    'module_steels': {
                        'total_quantity': total_qty,
                        'available_quantity': available_qty,
                        'reserved_quantity': reserved_qty,
                        'utilization_rate': round(utilization_rate, 2),
                        'by_material': material_rates
                    },
                    'remainders': {
                        'total_count': total_remainders,
                        'usable_count': usable_remainders,
                        'waste_count': waste_remainders,
                        'utilization_rate': round(remainder_utilization_rate, 2)
                    },
                    'overall': {
                        'steel_utilization': round(utilization_rate, 2),
                        'remainder_utilization': round(remainder_utilization_rate, 2),
                        'efficiency_score': round((utilization_rate + remainder_utilization_rate) / 2, 2)
                    }
                },
                'generated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取利用率报告失败: {str(e)}")
            return {
                'success': False,
                'message': f'获取利用率报告失败: {str(e)}'
            }
    
    def _get_design_steel_summary(self, db: Session) -> Dict[str, Any]:
        """
        获取设计钢材汇总
        
        Args:
            db: 数据库会话
            
        Returns:
            设计钢材汇总数据
        """
        stats = db.query(
            func.count(DesignSteel.id).label('count'),
            func.sum(DesignSteel.quantity).label('quantity'),
            func.sum(DesignSteel.total_weight).label('total_weight'),
            func.sum(DesignSteel.unit_price * DesignSteel.quantity).label('total_value')
        ).filter(
            DesignSteel.deleted_at.is_(None)
        ).first()
        
        return {
            'count': stats.count or 0,
            'quantity': stats.quantity or 0,
            'total_weight': stats.total_weight or 0,
            'total_value': stats.total_value or 0
        }
    
    def _get_module_steel_summary(self, db: Session) -> Dict[str, Any]:
        """
        获取模块钢材汇总
        
        Args:
            db: 数据库会话
            
        Returns:
            模块钢材汇总数据
        """
        stats = db.query(
            func.count(ModuleSteel.id).label('count'),
            func.sum(ModuleSteel.quantity).label('quantity'),
            func.sum(ModuleSteel.available_quantity).label('available_quantity'),
            func.sum(ModuleSteel.reserved_quantity).label('reserved_quantity'),
            func.sum(ModuleSteel.total_weight).label('total_weight'),
            func.sum(ModuleSteel.unit_price * ModuleSteel.quantity).label('total_value')
        ).filter(
            ModuleSteel.deleted_at.is_(None)
        ).first()
        
        return {
            'count': stats.count or 0,
            'quantity': stats.quantity or 0,
            'available_quantity': stats.available_quantity or 0,
            'reserved_quantity': stats.reserved_quantity or 0,
            'total_weight': stats.total_weight or 0,
            'total_value': stats.total_value or 0
        }
    
    def _get_remainder_summary(self, db: Session) -> Dict[str, Any]:
        """
        获取余料汇总
        
        Args:
            db: 数据库会话
            
        Returns:
            余料汇总数据
        """
        stats = db.query(
            func.count(Remainder.id).label('count'),
            func.sum(case((Remainder.is_waste == False, 1), else_=0)).label('usable_count'),
            func.sum(case((Remainder.is_waste == True, 1), else_=0)).label('waste_count'),
            func.sum(Remainder.total_weight).label('total_weight'),
            func.sum(Remainder.estimated_value).label('total_value')
        ).filter(
            Remainder.deleted_at.is_(None)
        ).first()
        
        return {
            'count': stats.count or 0,
            'usable_count': stats.usable_count or 0,
            'waste_count': stats.waste_count or 0,
            'total_weight': stats.total_weight or 0,
            'total_value': stats.total_value or 0
        }