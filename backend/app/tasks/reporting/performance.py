# -*- coding: utf-8 -*-
"""
性能报告模块
处理系统性能相关的报告生成
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any

from app.celery_app import celery_app
from app.models import db, SystemMetric
from .utils import analyze_performance_trends, generate_performance_recommendations

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, queue='reporting')
def generate_performance_report_task(self, report_date: str, period: str = 'daily') -> Dict[str, Any]:
    """
    生成性能报告
    
    Args:
        report_date: 报告日期
        period: 报告周期 ('daily', 'weekly', 'monthly')
        
    Returns:
        Dict: 性能报告数据
    """
    try:
        logger.info(f"开始生成{period}性能报告，日期: {report_date}")
        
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
        
        # 查询性能指标
        metrics = SystemMetric.query.filter(
            SystemMetric.timestamp >= start_date,
            SystemMetric.timestamp < end_date
        ).order_by(SystemMetric.timestamp.desc()).all()
        
        # 生成报告数据
        report_data = {
            'report_type': 'performance',
            'period': period,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'generated_at': datetime.now().isoformat(),
            'summary': _generate_performance_summary(metrics),
            'trends': analyze_performance_trends(metrics),
            'metrics_count': len(metrics)
        }
        
        # 生成建议
        report_data['recommendations'] = generate_performance_recommendations(report_data['summary'])
        
        logger.info(f"{period}性能报告生成完成，包含 {len(metrics)} 个指标")
        return report_data
        
    except Exception as e:
        logger.error(f"生成性能报告失败: {str(e)}")
        raise


def _generate_performance_summary(metrics: List[SystemMetric]) -> Dict[str, Any]:
    """
    生成性能摘要
    
    Args:
        metrics: 性能指标列表
        
    Returns:
        Dict: 性能摘要数据
    """
    if not metrics:
        return {
            'cpu_usage': {'avg': 0, 'max': 0, 'min': 0},
            'memory_usage': {'avg': 0, 'max': 0, 'min': 0},
            'disk_usage': {'avg': 0, 'max': 0, 'min': 0},
            'response_time': {'avg': 0, 'max': 0, 'min': 0},
            'throughput': {'avg': 0, 'max': 0, 'min': 0},
            'error_rate': {'avg': 0, 'max': 0, 'min': 0}
        }
    
    # 计算各项指标的统计数据
    cpu_values = [m.cpu_usage for m in metrics if m.cpu_usage is not None]
    memory_values = [m.memory_usage for m in metrics if m.memory_usage is not None]
    disk_values = [m.disk_usage for m in metrics if m.disk_usage is not None]
    response_values = [m.response_time for m in metrics if m.response_time is not None]
    throughput_values = [m.throughput for m in metrics if m.throughput is not None]
    error_values = [m.error_rate for m in metrics if m.error_rate is not None]
    
    def calc_stats(values):
        if not values:
            return {'avg': 0, 'max': 0, 'min': 0}
        return {
            'avg': sum(values) / len(values),
            'max': max(values),
            'min': min(values)
        }
    
    return {
        'cpu_usage': calc_stats(cpu_values),
        'memory_usage': calc_stats(memory_values),
        'disk_usage': calc_stats(disk_values),
        'response_time': calc_stats(response_values),
        'throughput': calc_stats(throughput_values),
        'error_rate': calc_stats(error_values),
        'total_metrics': len(metrics),
        'time_span_hours': (metrics[0].timestamp - metrics[-1].timestamp).total_seconds() / 3600 if len(metrics) > 1 else 0
    }