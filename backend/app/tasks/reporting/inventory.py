# -*- coding: utf-8 -*-
"""
库存报告模块
处理钢材库存相关的报告生成
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
from sqlalchemy import func

from app.celery_app import celery_app
from app.models import db, DesignSteel, ModuleSteel, Remainder
from .utils import generate_inventory_recommendations

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, queue='reporting')
def generate_inventory_report_task(self, report_date: str, period: str = 'daily') -> Dict[str, Any]:
    """
    生成库存报告
    
    Args:
        report_date: 报告日期
        period: 报告周期 ('daily', 'weekly', 'monthly')
        
    Returns:
        Dict: 库存报告数据
    """
    try:
        logger.info(f"开始生成{period}库存报告，日期: {report_date}")
        
        # 计算时间范围
        if isinstance(report_date, str):
            report_date = datetime.fromisoformat(report_date).date()
        
        if period == 'daily':
            start_date = datetime.combine(report_date, datetime.min.time())
            end_date = start_date + timedelta(days=1)
        elif period == 'weekly':
            start_date = datetime.combine(report_date - timedelta(days=7), datetime.min.time())
            end_date = datetime.combine(report_date, datetime.min.time())
        elif period == 'monthly':
            start_date = datetime.combine(report_date - timedelta(days=30), datetime.min.time())
            end_date = datetime.combine(report_date, datetime.min.time())
        else:
            raise ValueError(f"不支持的报告周期: {period}")
        
        # 生成报告数据
        report_data = {
            'report_type': 'inventory',
            'period': period,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'generated_at': datetime.now().isoformat(),
            'design_steel_summary': _get_design_steel_summary(),
            'module_steel_summary': _get_module_steel_summary(),
            'remainder_summary': _get_remainder_summary(),
            'inventory_analysis': _analyze_inventory_status()
        }
        
        # 生成建议
        report_data['recommendations'] = generate_inventory_recommendations(report_data)
        
        logger.info(f"{period}库存报告生成完成")
        return report_data
        
    except Exception as e:
        logger.error(f"生成库存报告失败: {str(e)}")
        raise


def _get_design_steel_summary() -> Dict[str, Any]:
    """
    获取设计钢材摘要
    
    Returns:
        Dict: 设计钢材摘要数据
    """
    try:
        # 统计设计钢材数据
        total_count = DesignSteel.query.count()
        total_weight = db.session.query(func.sum(DesignSteel.weight)).scalar() or 0
        total_length = db.session.query(func.sum(DesignSteel.length)).scalar() or 0
        
        # 按规格统计
        spec_stats = db.session.query(
            DesignSteel.specification,
            func.count(DesignSteel.id).label('count'),
            func.sum(DesignSteel.weight).label('total_weight'),
            func.sum(DesignSteel.length).label('total_length')
        ).group_by(DesignSteel.specification).all()
        
        return {
            'total_count': total_count,
            'total_weight': float(total_weight),
            'total_length': float(total_length),
            'specifications': [
                {
                    'specification': spec.specification,
                    'count': spec.count,
                    'total_weight': float(spec.total_weight or 0),
                    'total_length': float(spec.total_length or 0)
                }
                for spec in spec_stats
            ]
        }
    except Exception as e:
        logger.error(f"获取设计钢材摘要失败: {str(e)}")
        return {'total_count': 0, 'total_weight': 0, 'total_length': 0, 'specifications': []}


def _get_module_steel_summary() -> Dict[str, Any]:
    """
    获取模块钢材摘要
    
    Returns:
        Dict: 模块钢材摘要数据
    """
    try:
        # 统计模块钢材数据
        total_count = ModuleSteel.query.count()
        total_weight = db.session.query(func.sum(ModuleSteel.weight)).scalar() or 0
        total_length = db.session.query(func.sum(ModuleSteel.length)).scalar() or 0
        
        # 按规格统计
        spec_stats = db.session.query(
            ModuleSteel.specification,
            func.count(ModuleSteel.id).label('count'),
            func.sum(ModuleSteel.weight).label('total_weight'),
            func.sum(ModuleSteel.length).label('total_length')
        ).group_by(ModuleSteel.specification).all()
        
        return {
            'total_count': total_count,
            'total_weight': float(total_weight),
            'total_length': float(total_length),
            'specifications': [
                {
                    'specification': spec.specification,
                    'count': spec.count,
                    'total_weight': float(spec.total_weight or 0),
                    'total_length': float(spec.total_length or 0)
                }
                for spec in spec_stats
            ]
        }
    except Exception as e:
        logger.error(f"获取模块钢材摘要失败: {str(e)}")
        return {'total_count': 0, 'total_weight': 0, 'total_length': 0, 'specifications': []}


def _get_remainder_summary() -> Dict[str, Any]:
    """
    获取余料摘要
    
    Returns:
        Dict: 余料摘要数据
    """
    try:
        # 统计余料数据
        total_count = Remainder.query.count()
        total_weight = db.session.query(func.sum(Remainder.weight)).scalar() or 0
        total_length = db.session.query(func.sum(Remainder.length)).scalar() or 0
        
        # 按规格统计
        spec_stats = db.session.query(
            Remainder.specification,
            func.count(Remainder.id).label('count'),
            func.sum(Remainder.weight).label('total_weight'),
            func.sum(Remainder.length).label('total_length')
        ).group_by(Remainder.specification).all()
        
        return {
            'total_count': total_count,
            'total_weight': float(total_weight),
            'total_length': float(total_length),
            'specifications': [
                {
                    'specification': spec.specification,
                    'count': spec.count,
                    'total_weight': float(spec.total_weight or 0),
                    'total_length': float(spec.total_length or 0)
                }
                for spec in spec_stats
            ]
        }
    except Exception as e:
        logger.error(f"获取余料摘要失败: {str(e)}")
        return {'total_count': 0, 'total_weight': 0, 'total_length': 0, 'specifications': []}


def _analyze_inventory_status() -> Dict[str, Any]:
    """
    分析库存状态
    
    Returns:
        Dict: 库存状态分析数据
    """
    try:
        # 计算库存利用率
        design_weight = db.session.query(func.sum(DesignSteel.weight)).scalar() or 0
        module_weight = db.session.query(func.sum(ModuleSteel.weight)).scalar() or 0
        remainder_weight = db.session.query(func.sum(Remainder.weight)).scalar() or 0
        
        total_weight = design_weight + module_weight
        utilization_rate = (total_weight / (total_weight + remainder_weight)) * 100 if (total_weight + remainder_weight) > 0 else 0
        
        return {
            'total_design_weight': float(design_weight),
            'total_module_weight': float(module_weight),
            'total_remainder_weight': float(remainder_weight),
            'total_inventory_weight': float(total_weight + remainder_weight),
            'utilization_rate': round(utilization_rate, 2),
            'waste_rate': round(100 - utilization_rate, 2)
        }
    except Exception as e:
        logger.error(f"分析库存状态失败: {str(e)}")
        return {
            'total_design_weight': 0,
            'total_module_weight': 0,
            'total_remainder_weight': 0,
            'total_inventory_weight': 0,
            'utilization_rate': 0,
            'waste_rate': 0
        }