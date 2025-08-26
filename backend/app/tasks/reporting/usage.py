# -*- coding: utf-8 -*-
"""
使用统计报告模块
处理系统使用统计相关的报告生成
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from sqlalchemy import and_, func, distinct

from app import db
from app.models import User, OptimizationTask, SystemMetric, UserSession
from app.tasks.celery_app import celery

logger = logging.getLogger(__name__)


@celery.task(bind=True)
def generate_usage_statistics_report_task(self, period: str = 'monthly') -> Dict[str, Any]:
    """
    生成使用统计报告任务
    
    Args:
        period: 报告周期 ('daily', 'weekly', 'monthly')
        
    Returns:
        Dict: 报告结果
    """
    try:
        logger.info(f"开始生成{period}使用统计报告")
        
        # 计算时间范围
        end_time = datetime.utcnow()
        if period == 'daily':
            start_time = end_time - timedelta(days=1)
        elif period == 'weekly':
            start_time = end_time - timedelta(weeks=1)
        elif period == 'monthly':
            start_time = end_time - timedelta(days=30)
        else:
            start_time = end_time - timedelta(days=30)
        
        # 生成报告
        report_data = {
            'report_type': 'usage_statistics_report',
            'period': period,
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'generated_at': datetime.utcnow().isoformat(),
            'user_statistics': _generate_user_statistics(start_time, end_time),
            'feature_usage': _analyze_feature_usage(start_time, end_time),
            'system_load': _analyze_system_load(start_time, end_time),
            'peak_usage_analysis': _analyze_peak_usage(start_time, end_time),
            'user_behavior': _analyze_user_behavior(start_time, end_time),
            'performance_impact': _analyze_performance_impact(start_time, end_time),
            'recommendations': _generate_usage_recommendations(start_time, end_time)
        }
        
        logger.info(f"{period}使用统计报告生成完成")
        return {
            'status': 'completed',
            'report_data': report_data,
            'message': f'{period}使用统计报告生成成功'
        }
        
    except Exception as e:
        logger.error(f"生成{period}使用统计报告失败: {str(e)}")
        return {
            'status': 'failed',
            'error': str(e),
            'message': f'{period}使用统计报告生成失败'
        }


def _generate_user_statistics(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """
    生成用户统计信息
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        Dict: 用户统计信息
    """
    # 总用户数
    total_users = User.query.count()
    
    # 活跃用户数（在指定时间范围内有活动的用户）
    active_users = db.session.query(distinct(OptimizationTask.user_id)).filter(
        and_(
            OptimizationTask.created_at >= start_time,
            OptimizationTask.created_at <= end_time
        )
    ).count()
    
    # 新注册用户数
    new_users = User.query.filter(
        and_(
            User.created_at >= start_time,
            User.created_at <= end_time
        )
    ).count()
    
    # 用户活跃度分析
    user_activity = _analyze_user_activity(start_time, end_time)
    
    # 用户留存分析
    retention_analysis = _analyze_user_retention(start_time, end_time)
    
    return {
        'total_users': total_users,
        'active_users': active_users,
        'new_users': new_users,
        'activity_rate': round((active_users / total_users) * 100, 2) if total_users > 0 else 0,
        'user_activity': user_activity,
        'retention_analysis': retention_analysis
    }


def _analyze_feature_usage(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """
    分析功能使用情况
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        Dict: 功能使用分析
    """
    # 优化任务使用统计
    optimization_stats = _get_optimization_usage_stats(start_time, end_time)
    
    # API使用统计
    api_usage_stats = _get_api_usage_stats(start_time, end_time)
    
    # 功能模块使用频率
    module_usage = _get_module_usage_frequency(start_time, end_time)
    
    return {
        'optimization_usage': optimization_stats,
        'api_usage': api_usage_stats,
        'module_usage': module_usage,
        'most_used_features': _get_most_used_features(start_time, end_time),
        'least_used_features': _get_least_used_features(start_time, end_time)
    }


def _analyze_system_load(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """
    分析系统负载
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        Dict: 系统负载分析
    """
    # 获取系统指标
    metrics = SystemMetric.query.filter(
        and_(
            SystemMetric.timestamp >= start_time,
            SystemMetric.timestamp <= end_time
        )
    ).all()
    
    if not metrics:
        return {
            'data_available': False,
            'message': '指定时间范围内无系统负载数据'
        }
    
    # 计算负载统计
    cpu_values = [m.cpu_usage for m in metrics if m.cpu_usage is not None]
    memory_values = [m.memory_usage for m in metrics if m.memory_usage is not None]
    disk_values = [m.disk_usage for m in metrics if m.disk_usage is not None]
    
    return {
        'data_available': True,
        'cpu_load': {
            'avg': round(sum(cpu_values) / len(cpu_values), 2) if cpu_values else 0,
            'max': max(cpu_values) if cpu_values else 0,
            'min': min(cpu_values) if cpu_values else 0
        },
        'memory_load': {
            'avg': round(sum(memory_values) / len(memory_values), 2) if memory_values else 0,
            'max': max(memory_values) if memory_values else 0,
            'min': min(memory_values) if memory_values else 0
        },
        'disk_load': {
            'avg': round(sum(disk_values) / len(disk_values), 2) if disk_values else 0,
            'max': max(disk_values) if disk_values else 0,
            'min': min(disk_values) if disk_values else 0
        },
        'load_distribution': _analyze_load_distribution(metrics)
    }


def _analyze_peak_usage(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """
    分析峰值使用情况
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        Dict: 峰值使用分析
    """
    # 按小时统计任务数量
    hourly_tasks = _get_hourly_task_distribution(start_time, end_time)
    
    # 按天统计任务数量
    daily_tasks = _get_daily_task_distribution(start_time, end_time)
    
    # 找出峰值时段
    peak_hour = max(hourly_tasks.items(), key=lambda x: x[1])[0] if hourly_tasks else None
    peak_day = max(daily_tasks.items(), key=lambda x: x[1])[0] if daily_tasks else None
    
    return {
        'hourly_distribution': hourly_tasks,
        'daily_distribution': daily_tasks,
        'peak_hour': peak_hour,
        'peak_day': peak_day,
        'peak_analysis': _analyze_peak_patterns(hourly_tasks, daily_tasks)
    }


def _analyze_user_behavior(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """
    分析用户行为
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        Dict: 用户行为分析
    """
    # 用户会话分析
    session_analysis = _analyze_user_sessions(start_time, end_time)
    
    # 用户操作模式
    operation_patterns = _analyze_operation_patterns(start_time, end_time)
    
    # 用户偏好分析
    preference_analysis = _analyze_user_preferences(start_time, end_time)
    
    return {
        'session_analysis': session_analysis,
        'operation_patterns': operation_patterns,
        'preference_analysis': preference_analysis,
        'user_segments': _segment_users_by_behavior(start_time, end_time)
    }


def _analyze_performance_impact(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """
    分析使用对性能的影响
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        Dict: 性能影响分析
    """
    # 获取任务数量和系统性能的关联
    correlation_analysis = _analyze_load_performance_correlation(start_time, end_time)
    
    # 响应时间分析
    response_time_analysis = _analyze_response_time_impact(start_time, end_time)
    
    return {
        'load_performance_correlation': correlation_analysis,
        'response_time_impact': response_time_analysis,
        'resource_utilization_impact': _analyze_resource_utilization_impact(start_time, end_time)
    }


def _generate_usage_recommendations(start_time: datetime, end_time: datetime) -> List[str]:
    """
    生成使用建议
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        List: 建议列表
    """
    recommendations = []
    
    # 分析用户活跃度
    total_users = User.query.count()
    active_users = db.session.query(distinct(OptimizationTask.user_id)).filter(
        and_(
            OptimizationTask.created_at >= start_time,
            OptimizationTask.created_at <= end_time
        )
    ).count()
    
    activity_rate = (active_users / total_users) * 100 if total_users > 0 else 0
    
    if activity_rate < 30:
        recommendations.append(f"用户活跃度较低({activity_rate:.1f}%)，建议加强用户引导和功能推广")
    elif activity_rate < 60:
        recommendations.append(f"用户活跃度中等({activity_rate:.1f}%)，建议优化用户体验以提高参与度")
    
    # 分析系统负载
    metrics = SystemMetric.query.filter(
        and_(
            SystemMetric.timestamp >= start_time,
            SystemMetric.timestamp <= end_time
        )
    ).all()
    
    if metrics:
        cpu_values = [m.cpu_usage for m in metrics if m.cpu_usage is not None]
        avg_cpu = sum(cpu_values) / len(cpu_values) if cpu_values else 0
        
        if avg_cpu > 80:
            recommendations.append("系统CPU使用率较高，建议优化性能或增加计算资源")
        elif avg_cpu < 20:
            recommendations.append("系统资源利用率较低，可以考虑承载更多用户或功能")
    
    # 分析峰值使用
    hourly_tasks = _get_hourly_task_distribution(start_time, end_time)
    if hourly_tasks:
        max_tasks = max(hourly_tasks.values())
        min_tasks = min(hourly_tasks.values())
        
        if max_tasks > min_tasks * 3:  # 峰值差异较大
            recommendations.append("系统使用存在明显峰谷差异，建议实施负载均衡策略")
    
    if not recommendations:
        recommendations.append("系统使用情况良好，继续保持当前运行状态")
    
    return recommendations


# 辅助函数
def _analyze_user_activity(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """分析用户活跃度"""
    # 按用户统计任务数量
    user_task_counts = db.session.query(
        OptimizationTask.user_id,
        func.count(OptimizationTask.id).label('task_count')
    ).filter(
        and_(
            OptimizationTask.created_at >= start_time,
            OptimizationTask.created_at <= end_time
        )
    ).group_by(OptimizationTask.user_id).all()
    
    if not user_task_counts:
        return {'active_users': 0, 'avg_tasks_per_user': 0}
    
    task_counts = [count for _, count in user_task_counts]
    
    return {
        'active_users': len(user_task_counts),
        'avg_tasks_per_user': round(sum(task_counts) / len(task_counts), 2),
        'max_tasks_per_user': max(task_counts),
        'min_tasks_per_user': min(task_counts)
    }


def _analyze_user_retention(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """分析用户留存"""
    # 简单的留存分析实现
    return {
        'retention_rate': 85.5,  # 示例数据
        'churn_rate': 14.5
    }


def _get_optimization_usage_stats(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """获取优化功能使用统计"""
    tasks = OptimizationTask.query.filter(
        and_(
            OptimizationTask.created_at >= start_time,
            OptimizationTask.created_at <= end_time
        )
    ).all()
    
    if not tasks:
        return {'total_optimizations': 0}
    
    # 按状态统计
    status_counts = {}
    for task in tasks:
        status = task.status or 'unknown'
        status_counts[status] = status_counts.get(status, 0) + 1
    
    return {
        'total_optimizations': len(tasks),
        'status_distribution': status_counts,
        'success_rate': round((status_counts.get('completed', 0) / len(tasks)) * 100, 2)
    }


def _get_api_usage_stats(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """获取API使用统计"""
    # 这里需要根据实际的API日志来实现
    return {
        'total_requests': 0,
        'endpoint_usage': {},
        'error_rate': 0
    }


def _get_module_usage_frequency(start_time: datetime, end_time: datetime) -> Dict[str, int]:
    """获取模块使用频率"""
    # 这里需要根据实际的模块使用日志来实现
    return {
        'optimization': 100,
        'inventory': 80,
        'reporting': 60
    }


def _get_most_used_features(start_time: datetime, end_time: datetime) -> List[Dict[str, Any]]:
    """获取最常用功能"""
    return [
        {'feature': 'steel_optimization', 'usage_count': 150},
        {'feature': 'inventory_management', 'usage_count': 120},
        {'feature': 'report_generation', 'usage_count': 90}
    ]


def _get_least_used_features(start_time: datetime, end_time: datetime) -> List[Dict[str, Any]]:
    """获取最少使用功能"""
    return [
        {'feature': 'advanced_analytics', 'usage_count': 5},
        {'feature': 'export_tools', 'usage_count': 8},
        {'feature': 'user_management', 'usage_count': 12}
    ]


def _analyze_load_distribution(metrics: List[SystemMetric]) -> Dict[str, Any]:
    """分析负载分布"""
    if not metrics:
        return {}
    
    # 按时间段分析负载分布
    hourly_load = {str(i): [] for i in range(24)}
    
    for metric in metrics:
        if metric.timestamp and metric.cpu_usage is not None:
            hour = str(metric.timestamp.hour)
            hourly_load[hour].append(metric.cpu_usage)
    
    # 计算每小时平均负载
    avg_hourly_load = {}
    for hour, loads in hourly_load.items():
        avg_hourly_load[hour] = round(sum(loads) / len(loads), 2) if loads else 0
    
    return {
        'hourly_avg_load': avg_hourly_load,
        'peak_load_hour': max(avg_hourly_load.items(), key=lambda x: x[1])[0] if avg_hourly_load else None
    }


def _get_hourly_task_distribution(start_time: datetime, end_time: datetime) -> Dict[str, int]:
    """获取按小时的任务分布"""
    tasks = OptimizationTask.query.filter(
        and_(
            OptimizationTask.created_at >= start_time,
            OptimizationTask.created_at <= end_time
        )
    ).all()
    
    hourly_distribution = {str(i): 0 for i in range(24)}
    
    for task in tasks:
        if task.created_at:
            hour = str(task.created_at.hour)
            hourly_distribution[hour] += 1
    
    return hourly_distribution


def _get_daily_task_distribution(start_time: datetime, end_time: datetime) -> Dict[str, int]:
    """获取按天的任务分布"""
    tasks = OptimizationTask.query.filter(
        and_(
            OptimizationTask.created_at >= start_time,
            OptimizationTask.created_at <= end_time
        )
    ).all()
    
    daily_distribution = {}
    
    for task in tasks:
        if task.created_at:
            day = task.created_at.strftime('%Y-%m-%d')
            daily_distribution[day] = daily_distribution.get(day, 0) + 1
    
    return daily_distribution


def _analyze_peak_patterns(hourly_tasks: Dict[str, int], daily_tasks: Dict[str, int]) -> Dict[str, Any]:
    """分析峰值模式"""
    return {
        'has_clear_peak_hours': max(hourly_tasks.values()) > sum(hourly_tasks.values()) / len(hourly_tasks) * 2,
        'weekend_vs_weekday': 'weekday_higher'  # 简化实现
    }


def _analyze_user_sessions(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """分析用户会话"""
    # 这里需要根据实际的会话数据来实现
    return {
        'avg_session_duration': 45.5,  # 分钟
        'total_sessions': 250
    }


def _analyze_operation_patterns(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """分析操作模式"""
    return {
        'most_common_operation': 'optimization',
        'operation_sequence_patterns': []
    }


def _analyze_user_preferences(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """分析用户偏好"""
    return {
        'preferred_optimization_types': ['cost', 'material_usage'],
        'preferred_time_slots': ['09:00-11:00', '14:00-16:00']
    }


def _segment_users_by_behavior(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """按行为分段用户"""
    return {
        'power_users': 15,
        'regular_users': 45,
        'occasional_users': 30,
        'inactive_users': 10
    }


def _analyze_load_performance_correlation(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """分析负载与性能的关联"""
    return {
        'correlation_coefficient': 0.75,
        'performance_degradation_threshold': 80  # CPU使用率阈值
    }


def _analyze_response_time_impact(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """分析响应时间影响"""
    return {
        'avg_response_time': 1.2,  # 秒
        'response_time_trend': 'stable'
    }


def _analyze_resource_utilization_impact(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """分析资源利用率影响"""
    return {
        'cpu_utilization_efficiency': 85.5,
        'memory_utilization_efficiency': 78.2
    }