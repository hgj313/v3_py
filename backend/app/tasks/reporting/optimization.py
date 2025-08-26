# -*- coding: utf-8 -*-
"""
优化报告模块
处理优化任务相关的报告生成
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
from sqlalchemy import func

from app.celery_app import celery_app
from app.models import db, OptimizationTask
from .utils import analyze_optimization_performance, generate_optimization_recommendations

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, queue='reporting')
def generate_optimization_report_task(self, report_date: str, period: str = 'daily') -> Dict[str, Any]:
    """
    生成优化报告
    
    Args:
        report_date: 报告日期
        period: 报告周期 ('daily', 'weekly', 'monthly')
        
    Returns:
        Dict: 优化报告数据
    """
    try:
        logger.info(f"开始生成{period}优化报告，日期: {report_date}")
        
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
        
        # 查询优化任务
        tasks = OptimizationTask.query.filter(
            OptimizationTask.created_at >= start_date,
            OptimizationTask.created_at < end_date
        ).all()
        
        # 生成报告数据
        report_data = {
            'report_type': 'optimization',
            'period': period,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'generated_at': datetime.now().isoformat(),
            'task_summary': _generate_task_summary(tasks),
            'performance_analysis': analyze_optimization_performance(tasks),
            'status_distribution': _get_status_distribution(tasks),
            'efficiency_metrics': _calculate_efficiency_metrics(tasks)
        }
        
        # 生成建议
        report_data['recommendations'] = generate_optimization_recommendations(report_data)
        
        logger.info(f"{period}优化报告生成完成，包含 {len(tasks)} 个任务")
        return report_data
        
    except Exception as e:
        logger.error(f"生成优化报告失败: {str(e)}")
        raise


def _generate_task_summary(tasks: List[OptimizationTask]) -> Dict[str, Any]:
    """
    生成任务摘要
    
    Args:
        tasks: 优化任务列表
        
    Returns:
        Dict: 任务摘要数据
    """
    if not tasks:
        return {
            'total_tasks': 0,
            'completed_tasks': 0,
            'failed_tasks': 0,
            'pending_tasks': 0,
            'running_tasks': 0,
            'completion_rate': 0,
            'average_duration': 0
        }
    
    # 统计任务状态
    status_counts = {}
    total_duration = 0
    completed_count = 0
    
    for task in tasks:
        status = task.status
        status_counts[status] = status_counts.get(status, 0) + 1
        
        if status == 'completed' and task.completed_at and task.created_at:
            duration = (task.completed_at - task.created_at).total_seconds()
            total_duration += duration
            completed_count += 1
    
    completion_rate = (status_counts.get('completed', 0) / len(tasks)) * 100 if tasks else 0
    average_duration = total_duration / completed_count if completed_count > 0 else 0
    
    return {
        'total_tasks': len(tasks),
        'completed_tasks': status_counts.get('completed', 0),
        'failed_tasks': status_counts.get('failed', 0),
        'pending_tasks': status_counts.get('pending', 0),
        'running_tasks': status_counts.get('running', 0),
        'completion_rate': round(completion_rate, 2),
        'average_duration': round(average_duration, 2)
    }


def _get_status_distribution(tasks: List[OptimizationTask]) -> Dict[str, Any]:
    """
    获取状态分布
    
    Args:
        tasks: 优化任务列表
        
    Returns:
        Dict: 状态分布数据
    """
    status_counts = {}
    for task in tasks:
        status = task.status
        status_counts[status] = status_counts.get(status, 0) + 1
    
    total_tasks = len(tasks)
    distribution = {}
    
    for status, count in status_counts.items():
        percentage = (count / total_tasks) * 100 if total_tasks > 0 else 0
        distribution[status] = {
            'count': count,
            'percentage': round(percentage, 2)
        }
    
    return distribution


def _calculate_efficiency_metrics(tasks: List[OptimizationTask]) -> Dict[str, Any]:
    """
    计算效率指标
    
    Args:
        tasks: 优化任务列表
        
    Returns:
        Dict: 效率指标数据
    """
    if not tasks:
        return {
            'total_material_saved': 0,
            'total_cost_saved': 0,
            'average_optimization_rate': 0,
            'best_optimization_rate': 0,
            'worst_optimization_rate': 0
        }
    
    completed_tasks = [t for t in tasks if t.status == 'completed' and t.result]
    
    if not completed_tasks:
        return {
            'total_material_saved': 0,
            'total_cost_saved': 0,
            'average_optimization_rate': 0,
            'best_optimization_rate': 0,
            'worst_optimization_rate': 0
        }
    
    total_material_saved = 0
    total_cost_saved = 0
    optimization_rates = []
    
    for task in completed_tasks:
        result = task.result
        if isinstance(result, dict):
            material_saved = result.get('material_saved', 0)
            cost_saved = result.get('cost_saved', 0)
            optimization_rate = result.get('optimization_rate', 0)
            
            total_material_saved += material_saved
            total_cost_saved += cost_saved
            if optimization_rate > 0:
                optimization_rates.append(optimization_rate)
    
    return {
        'total_material_saved': round(total_material_saved, 2),
        'total_cost_saved': round(total_cost_saved, 2),
        'average_optimization_rate': round(sum(optimization_rates) / len(optimization_rates), 2) if optimization_rates else 0,
        'best_optimization_rate': round(max(optimization_rates), 2) if optimization_rates else 0,
        'worst_optimization_rate': round(min(optimization_rates), 2) if optimization_rates else 0,
        'tasks_with_savings': len([t for t in completed_tasks if t.result and t.result.get('material_saved', 0) > 0])
    }