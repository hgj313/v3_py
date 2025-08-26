# -*- coding: utf-8 -*-
"""
告警报告模块
处理系统告警相关的报告生成
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from sqlalchemy import and_, or_

from app import db
from app.models import AlertRecord, SystemMetric
from app.tasks.celery_app import celery
from .utils import generate_optimization_recommendations

logger = logging.getLogger(__name__)


@celery.task(bind=True)
def generate_alert_report_task(self, period: str = 'daily') -> Dict[str, Any]:
    """
    生成告警报告任务
    
    Args:
        period: 报告周期 ('daily', 'weekly', 'monthly')
        
    Returns:
        Dict: 报告结果
    """
    try:
        logger.info(f"开始生成{period}告警报告")
        
        # 计算时间范围
        end_time = datetime.utcnow()
        if period == 'daily':
            start_time = end_time - timedelta(days=1)
        elif period == 'weekly':
            start_time = end_time - timedelta(weeks=1)
        elif period == 'monthly':
            start_time = end_time - timedelta(days=30)
        else:
            start_time = end_time - timedelta(days=1)
        
        # 获取告警数据
        alerts = AlertRecord.query.filter(
            and_(
                AlertRecord.created_at >= start_time,
                AlertRecord.created_at <= end_time
            )
        ).all()
        
        # 生成报告
        report_data = {
            'report_type': 'alert_report',
            'period': period,
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'generated_at': datetime.utcnow().isoformat(),
            'alert_summary': _generate_alert_summary(alerts),
            'alert_distribution': _get_alert_distribution(alerts),
            'critical_alerts': _get_critical_alerts(alerts),
            'alert_trends': _analyze_alert_trends(alerts, start_time, end_time),
            'recommendations': _generate_alert_recommendations(alerts)
        }
        
        logger.info(f"{period}告警报告生成完成")
        return {
            'status': 'completed',
            'report_data': report_data,
            'message': f'{period}告警报告生成成功'
        }
        
    except Exception as e:
        logger.error(f"生成{period}告警报告失败: {str(e)}")
        return {
            'status': 'failed',
            'error': str(e),
            'message': f'{period}告警报告生成失败'
        }


def _generate_alert_summary(alerts: List[AlertRecord]) -> Dict[str, Any]:
    """
    生成告警摘要
    
    Args:
        alerts: 告警记录列表
        
    Returns:
        Dict: 告警摘要
    """
    if not alerts:
        return {
            'total_alerts': 0,
            'critical_count': 0,
            'warning_count': 0,
            'info_count': 0,
            'resolved_count': 0,
            'unresolved_count': 0,
            'resolution_rate': 0
        }
    
    # 按严重程度统计
    critical_count = len([a for a in alerts if a.severity == 'critical'])
    warning_count = len([a for a in alerts if a.severity == 'warning'])
    info_count = len([a for a in alerts if a.severity == 'info'])
    
    # 按状态统计
    resolved_count = len([a for a in alerts if a.status == 'resolved'])
    unresolved_count = len(alerts) - resolved_count
    
    resolution_rate = (resolved_count / len(alerts)) * 100 if alerts else 0
    
    return {
        'total_alerts': len(alerts),
        'critical_count': critical_count,
        'warning_count': warning_count,
        'info_count': info_count,
        'resolved_count': resolved_count,
        'unresolved_count': unresolved_count,
        'resolution_rate': round(resolution_rate, 2)
    }


def _get_alert_distribution(alerts: List[AlertRecord]) -> Dict[str, Any]:
    """
    获取告警分布统计
    
    Args:
        alerts: 告警记录列表
        
    Returns:
        Dict: 分布统计
    """
    if not alerts:
        return {
            'by_type': {},
            'by_severity': {},
            'by_source': {},
            'by_hour': {}
        }
    
    # 按类型分布
    type_distribution = {}
    for alert in alerts:
        alert_type = alert.alert_type or 'unknown'
        type_distribution[alert_type] = type_distribution.get(alert_type, 0) + 1
    
    # 按严重程度分布
    severity_distribution = {}
    for alert in alerts:
        severity = alert.severity or 'unknown'
        severity_distribution[severity] = severity_distribution.get(severity, 0) + 1
    
    # 按来源分布
    source_distribution = {}
    for alert in alerts:
        source = alert.source or 'unknown'
        source_distribution[source] = source_distribution.get(source, 0) + 1
    
    # 按小时分布
    hour_distribution = {str(i): 0 for i in range(24)}
    for alert in alerts:
        if alert.created_at:
            hour = str(alert.created_at.hour)
            hour_distribution[hour] += 1
    
    return {
        'by_type': type_distribution,
        'by_severity': severity_distribution,
        'by_source': source_distribution,
        'by_hour': hour_distribution
    }


def _get_critical_alerts(alerts: List[AlertRecord]) -> List[Dict[str, Any]]:
    """
    获取关键告警列表
    
    Args:
        alerts: 告警记录列表
        
    Returns:
        List: 关键告警列表
    """
    critical_alerts = [a for a in alerts if a.severity == 'critical']
    
    result = []
    for alert in critical_alerts:
        result.append({
            'id': alert.id,
            'alert_type': alert.alert_type,
            'message': alert.message,
            'source': alert.source,
            'created_at': alert.created_at.isoformat() if alert.created_at else None,
            'status': alert.status,
            'resolved_at': alert.resolved_at.isoformat() if alert.resolved_at else None
        })
    
    # 按创建时间倒序排列
    result.sort(key=lambda x: x['created_at'] or '', reverse=True)
    
    return result[:10]  # 返回最近的10个关键告警


def _analyze_alert_trends(alerts: List[AlertRecord], start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """
    分析告警趋势
    
    Args:
        alerts: 告警记录列表
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        Dict: 趋势分析结果
    """
    if not alerts:
        return {
            'trend_direction': 'stable',
            'daily_average': 0,
            'peak_hour': None,
            'most_common_type': None
        }
    
    # 计算每日平均告警数
    total_days = (end_time - start_time).days or 1
    daily_average = len(alerts) / total_days
    
    # 找出告警高峰时段
    hour_counts = {}
    for alert in alerts:
        if alert.created_at:
            hour = alert.created_at.hour
            hour_counts[hour] = hour_counts.get(hour, 0) + 1
    
    peak_hour = max(hour_counts.items(), key=lambda x: x[1])[0] if hour_counts else None
    
    # 找出最常见的告警类型
    type_counts = {}
    for alert in alerts:
        alert_type = alert.alert_type or 'unknown'
        type_counts[alert_type] = type_counts.get(alert_type, 0) + 1
    
    most_common_type = max(type_counts.items(), key=lambda x: x[1])[0] if type_counts else None
    
    # 简单趋势分析（比较前后两半时间段）
    mid_time = start_time + (end_time - start_time) / 2
    first_half = [a for a in alerts if a.created_at and a.created_at < mid_time]
    second_half = [a for a in alerts if a.created_at and a.created_at >= mid_time]
    
    if len(second_half) > len(first_half) * 1.2:
        trend_direction = 'increasing'
    elif len(second_half) < len(first_half) * 0.8:
        trend_direction = 'decreasing'
    else:
        trend_direction = 'stable'
    
    return {
        'trend_direction': trend_direction,
        'daily_average': round(daily_average, 2),
        'peak_hour': peak_hour,
        'most_common_type': most_common_type,
        'first_half_count': len(first_half),
        'second_half_count': len(second_half)
    }


def _generate_alert_recommendations(alerts: List[AlertRecord]) -> List[str]:
    """
    生成告警建议
    
    Args:
        alerts: 告警记录列表
        
    Returns:
        List: 建议列表
    """
    recommendations = []
    
    if not alerts:
        recommendations.append("系统运行稳定，无告警产生")
        return recommendations
    
    # 分析告警数量
    critical_count = len([a for a in alerts if a.severity == 'critical'])
    warning_count = len([a for a in alerts if a.severity == 'warning'])
    unresolved_count = len([a for a in alerts if a.status != 'resolved'])
    
    # 关键告警建议
    if critical_count > 0:
        recommendations.append(f"发现{critical_count}个关键告警，需要立即处理")
    
    # 未解决告警建议
    if unresolved_count > len(alerts) * 0.3:  # 超过30%未解决
        recommendations.append(f"有{unresolved_count}个未解决告警，建议及时处理以避免问题累积")
    
    # 告警频率建议
    if len(alerts) > 50:  # 告警过多
        recommendations.append("告警数量较多，建议检查系统配置和告警阈值设置")
    
    # 告警类型分析
    type_counts = {}
    for alert in alerts:
        alert_type = alert.alert_type or 'unknown'
        type_counts[alert_type] = type_counts.get(alert_type, 0) + 1
    
    if type_counts:
        most_common = max(type_counts.items(), key=lambda x: x[1])
        if most_common[1] > len(alerts) * 0.4:  # 某类型占比超过40%
            recommendations.append(f"'{most_common[0]}'类型告警频繁出现，建议重点关注和优化")
    
    # 解决率建议
    resolved_count = len([a for a in alerts if a.status == 'resolved'])
    resolution_rate = (resolved_count / len(alerts)) * 100 if alerts else 0
    
    if resolution_rate < 70:
        recommendations.append(f"告警解决率较低({resolution_rate:.1f}%)，建议改进告警处理流程")
    
    return recommendations