# -*- coding: utf-8 -*-
"""
报告工具模块
包含各种报告生成的辅助函数和分析工具
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from app.models import SystemMetric, OptimizationTask, AlertRecord
from app.tasks.notification import send_email_notification_task

logger = logging.getLogger(__name__)


def send_daily_report_email(report_result: Dict[str, Any]) -> None:
    """
    发送每日报告邮件
    
    Args:
        report_result: 报告结果数据
    """
    try:
        # 构建邮件内容
        subject = f"每日系统报告 - {report_result['report_date']}"
        
        # 生成邮件正文
        body_parts = [
            f"系统每日报告 - {report_result['report_date']}",
            "="*50,
            f"报告生成时间: {report_result['generated_at']}",
            f"总报告数量: {report_result['total_reports']}",
            ""
        ]
        
        # 添加各报告摘要
        for report in report_result['reports']:
            if report['status'] == 'completed':
                body_parts.append(f"✓ {report['name']}: 生成成功")
            else:
                body_parts.append(f"✗ {report['name']}: 生成失败 - {report.get('error', '未知错误')}")
        
        # 添加错误信息
        if report_result['errors']:
            body_parts.extend([
                "",
                "错误信息:",
                "-"*30
            ])
            for error in report_result['errors']:
                body_parts.append(f"• {error}")
        
        body = "\n".join(body_parts)
        
        # 发送邮件
        send_email_notification_task.apply_async(
            args=[
                'admin@example.com',  # 管理员邮箱
                subject,
                body
            ]
        )
        
        logger.info("每日报告邮件发送成功")
        
    except Exception as e:
        logger.error(f"发送每日报告邮件失败: {str(e)}")


def analyze_performance_trends(metrics: List[SystemMetric]) -> Dict[str, Any]:
    """
    分析性能趋势
    
    Args:
        metrics: 性能指标列表
        
    Returns:
        Dict: 趋势分析结果
    """
    if not metrics or len(metrics) < 2:
        return {
            'cpu_trend': 'stable',
            'memory_trend': 'stable',
            'disk_trend': 'stable',
            'response_time_trend': 'stable',
            'trend_analysis': '数据不足，无法分析趋势'
        }
    
    # 按时间排序
    sorted_metrics = sorted(metrics, key=lambda x: x.timestamp)
    
    # 计算趋势
    def calculate_trend(values):
        if len(values) < 2:
            return 'stable'
        
        # 简单线性趋势分析
        first_half = values[:len(values)//2]
        second_half = values[len(values)//2:]
        
        first_avg = sum(first_half) / len(first_half)
        second_avg = sum(second_half) / len(second_half)
        
        change_rate = (second_avg - first_avg) / first_avg * 100 if first_avg > 0 else 0
        
        if change_rate > 10:
            return 'increasing'
        elif change_rate < -10:
            return 'decreasing'
        else:
            return 'stable'
    
    cpu_values = [m.cpu_usage for m in sorted_metrics if m.cpu_usage is not None]
    memory_values = [m.memory_usage for m in sorted_metrics if m.memory_usage is not None]
    disk_values = [m.disk_usage for m in sorted_metrics if m.disk_usage is not None]
    response_values = [m.response_time for m in sorted_metrics if m.response_time is not None]
    
    return {
        'cpu_trend': calculate_trend(cpu_values),
        'memory_trend': calculate_trend(memory_values),
        'disk_trend': calculate_trend(disk_values),
        'response_time_trend': calculate_trend(response_values),
        'data_points': len(metrics),
        'time_span_hours': (sorted_metrics[-1].timestamp - sorted_metrics[0].timestamp).total_seconds() / 3600
    }


def generate_performance_recommendations(summary: Dict[str, Any]) -> List[str]:
    """
    生成性能建议
    
    Args:
        summary: 性能摘要数据
        
    Returns:
        List: 建议列表
    """
    recommendations = []
    
    # CPU使用率建议
    cpu_avg = summary.get('cpu_usage', {}).get('avg', 0)
    if cpu_avg > 80:
        recommendations.append("CPU使用率过高，建议优化计算密集型任务或增加计算资源")
    elif cpu_avg > 60:
        recommendations.append("CPU使用率较高，建议监控并优化性能瓶颈")
    
    # 内存使用率建议
    memory_avg = summary.get('memory_usage', {}).get('avg', 0)
    if memory_avg > 85:
        recommendations.append("内存使用率过高，建议优化内存使用或增加内存容量")
    elif memory_avg > 70:
        recommendations.append("内存使用率较高，建议监控内存泄漏和优化内存使用")
    
    # 磁盘使用率建议
    disk_avg = summary.get('disk_usage', {}).get('avg', 0)
    if disk_avg > 90:
        recommendations.append("磁盘使用率过高，建议清理临时文件或扩展存储空间")
    elif disk_avg > 80:
        recommendations.append("磁盘使用率较高，建议定期清理和监控磁盘空间")
    
    # 响应时间建议
    response_avg = summary.get('response_time', {}).get('avg', 0)
    if response_avg > 2000:  # 2秒
        recommendations.append("系统响应时间过长，建议优化数据库查询和算法性能")
    elif response_avg > 1000:  # 1秒
        recommendations.append("系统响应时间较长，建议检查性能瓶颈")
    
    # 错误率建议
    error_avg = summary.get('error_rate', {}).get('avg', 0)
    if error_avg > 5:
        recommendations.append("系统错误率过高，建议检查日志并修复相关问题")
    elif error_avg > 1:
        recommendations.append("系统存在一定错误率，建议监控和优化错误处理")
    
    if not recommendations:
        recommendations.append("系统性能表现良好，继续保持当前运行状态")
    
    return recommendations


def generate_inventory_recommendations(inventory_report: Dict[str, Any]) -> List[str]:
    """
    生成库存建议
    
    Args:
        inventory_report: 库存报告数据
        
    Returns:
        List: 建议列表
    """
    recommendations = []
    
    # 获取库存分析数据
    analysis = inventory_report.get('inventory_analysis', {})
    utilization_rate = analysis.get('utilization_rate', 0)
    waste_rate = analysis.get('waste_rate', 0)
    
    # 利用率建议
    if utilization_rate < 70:
        recommendations.append(f"钢材利用率较低({utilization_rate}%)，建议优化切割方案以减少浪费")
    elif utilization_rate < 85:
        recommendations.append(f"钢材利用率中等({utilization_rate}%)，有进一步优化空间")
    else:
        recommendations.append(f"钢材利用率良好({utilization_rate}%)，继续保持优化策略")
    
    # 余料建议
    remainder_weight = analysis.get('total_remainder_weight', 0)
    if remainder_weight > 1000:  # 1吨
        recommendations.append(f"余料重量较大({remainder_weight:.1f}kg)，建议制定余料再利用计划")
    
    # 规格分析建议
    design_specs = inventory_report.get('design_steel_summary', {}).get('specifications', [])
    if len(design_specs) > 20:
        recommendations.append("设计钢材规格种类较多，建议标准化常用规格以提高效率")
    
    return recommendations


def analyze_optimization_performance(tasks: List[OptimizationTask]) -> Dict[str, Any]:
    """
    分析优化性能
    
    Args:
        tasks: 优化任务列表
        
    Returns:
        Dict: 性能分析结果
    """
    if not tasks:
        return {
            'success_rate': 0,
            'average_processing_time': 0,
            'total_optimizations': 0,
            'performance_trend': 'no_data'
        }
    
    completed_tasks = [t for t in tasks if t.status == 'completed']
    failed_tasks = [t for t in tasks if t.status == 'failed']
    
    success_rate = (len(completed_tasks) / len(tasks)) * 100 if tasks else 0
    
    # 计算平均处理时间
    processing_times = []
    for task in completed_tasks:
        if task.completed_at and task.created_at:
            duration = (task.completed_at - task.created_at).total_seconds()
            processing_times.append(duration)
    
    average_processing_time = sum(processing_times) / len(processing_times) if processing_times else 0
    
    return {
        'success_rate': round(success_rate, 2),
        'average_processing_time': round(average_processing_time, 2),
        'total_optimizations': len(tasks),
        'completed_optimizations': len(completed_tasks),
        'failed_optimizations': len(failed_tasks),
        'fastest_optimization': min(processing_times) if processing_times else 0,
        'slowest_optimization': max(processing_times) if processing_times else 0
    }


def generate_optimization_recommendations(optimization_report: Dict[str, Any]) -> List[str]:
    """
    生成优化建议
    
    Args:
        optimization_report: 优化报告数据
        
    Returns:
        List: 建议列表
    """
    recommendations = []
    
    # 获取任务摘要
    task_summary = optimization_report.get('task_summary', {})
    completion_rate = task_summary.get('completion_rate', 0)
    average_duration = task_summary.get('average_duration', 0)
    
    # 完成率建议
    if completion_rate < 80:
        recommendations.append(f"优化任务完成率较低({completion_rate}%)，建议检查失败原因并优化算法")
    elif completion_rate < 95:
        recommendations.append(f"优化任务完成率中等({completion_rate}%)，建议进一步提高稳定性")
    
    # 处理时间建议
    if average_duration > 300:  # 5分钟
        recommendations.append(f"平均处理时间较长({average_duration:.1f}秒)，建议优化算法性能")
    
    # 效率指标建议
    efficiency = optimization_report.get('efficiency_metrics', {})
    avg_optimization_rate = efficiency.get('average_optimization_rate', 0)
    
    if avg_optimization_rate < 10:
        recommendations.append(f"平均优化率较低({avg_optimization_rate}%)，建议改进优化算法")
    elif avg_optimization_rate > 20:
        recommendations.append(f"平均优化率良好({avg_optimization_rate}%)，继续保持优化策略")
    
    return recommendations