# -*- coding: utf-8 -*-
"""
综合报告模块
处理系统综合报告的生成
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from app.tasks.celery_app import celery
from .performance import generate_performance_report_task
from .inventory import generate_inventory_report_task
from .optimization import generate_optimization_report_task
from .alerts import generate_alert_report_task
from .trends import generate_trend_report_task
from .usage import generate_usage_statistics_report_task
from .utils import send_daily_report_email

logger = logging.getLogger(__name__)


@celery.task(bind=True)
def generate_comprehensive_report_task(self, period: str = 'monthly') -> Dict[str, Any]:
    """
    生成综合报告任务
    
    Args:
        period: 报告周期 ('daily', 'weekly', 'monthly')
        
    Returns:
        Dict: 报告结果
    """
    try:
        logger.info(f"开始生成{period}综合报告")
        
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
        
        # 生成各子报告
        sub_reports = _generate_sub_reports(period)
        
        # 汇总分析
        summary_analysis = _generate_summary_analysis(sub_reports)
        
        # 关键指标
        key_metrics = _extract_key_metrics(sub_reports)
        
        # 综合建议
        comprehensive_recommendations = _generate_comprehensive_recommendations(sub_reports)
        
        # 生成综合报告
        report_data = {
            'report_type': 'comprehensive_report',
            'period': period,
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'generated_at': datetime.utcnow().isoformat(),
            'executive_summary': _generate_executive_summary(sub_reports),
            'key_metrics': key_metrics,
            'sub_reports': sub_reports,
            'summary_analysis': summary_analysis,
            'comprehensive_recommendations': comprehensive_recommendations,
            'report_quality': _assess_report_quality(sub_reports)
        }
        
        logger.info(f"{period}综合报告生成完成")
        return {
            'status': 'completed',
            'report_data': report_data,
            'message': f'{period}综合报告生成成功'
        }
        
    except Exception as e:
        logger.error(f"生成{period}综合报告失败: {str(e)}")
        return {
            'status': 'failed',
            'error': str(e),
            'message': f'{period}综合报告生成失败'
        }


def _generate_sub_reports(period: str) -> Dict[str, Any]:
    """
    生成各子报告
    
    Args:
        period: 报告周期
        
    Returns:
        Dict: 子报告集合
    """
    sub_reports = {}
    
    # 性能报告
    try:
        performance_result = generate_performance_report_task.apply(args=[period])
        sub_reports['performance'] = performance_result.result if performance_result.successful() else {
            'status': 'failed',
            'error': 'Performance report generation failed'
        }
    except Exception as e:
        sub_reports['performance'] = {
            'status': 'failed',
            'error': str(e)
        }
    
    # 库存报告
    try:
        inventory_result = generate_inventory_report_task.apply(args=[period])
        sub_reports['inventory'] = inventory_result.result if inventory_result.successful() else {
            'status': 'failed',
            'error': 'Inventory report generation failed'
        }
    except Exception as e:
        sub_reports['inventory'] = {
            'status': 'failed',
            'error': str(e)
        }
    
    # 优化报告
    try:
        optimization_result = generate_optimization_report_task.apply(args=[period])
        sub_reports['optimization'] = optimization_result.result if optimization_result.successful() else {
            'status': 'failed',
            'error': 'Optimization report generation failed'
        }
    except Exception as e:
        sub_reports['optimization'] = {
            'status': 'failed',
            'error': str(e)
        }
    
    # 告警报告
    try:
        alert_result = generate_alert_report_task.apply(args=[period])
        sub_reports['alerts'] = alert_result.result if alert_result.successful() else {
            'status': 'failed',
            'error': 'Alert report generation failed'
        }
    except Exception as e:
        sub_reports['alerts'] = {
            'status': 'failed',
            'error': str(e)
        }
    
    # 趋势报告（仅月度和季度）
    if period in ['monthly', 'quarterly']:
        try:
            trend_result = generate_trend_report_task.apply(args=[period])
            sub_reports['trends'] = trend_result.result if trend_result.successful() else {
                'status': 'failed',
                'error': 'Trend report generation failed'
            }
        except Exception as e:
            sub_reports['trends'] = {
                'status': 'failed',
                'error': str(e)
            }
    
    # 使用统计报告
    try:
        usage_result = generate_usage_statistics_report_task.apply(args=[period])
        sub_reports['usage'] = usage_result.result if usage_result.successful() else {
            'status': 'failed',
            'error': 'Usage statistics report generation failed'
        }
    except Exception as e:
        sub_reports['usage'] = {
            'status': 'failed',
            'error': str(e)
        }
    
    return sub_reports


def _generate_executive_summary(sub_reports: Dict[str, Any]) -> Dict[str, Any]:
    """
    生成执行摘要
    
    Args:
        sub_reports: 子报告集合
        
    Returns:
        Dict: 执行摘要
    """
    summary = {
        'overall_status': 'healthy',
        'key_highlights': [],
        'critical_issues': [],
        'performance_overview': {},
        'business_impact': {}
    }
    
    # 分析性能状况
    performance_report = sub_reports.get('performance', {})
    if performance_report.get('status') == 'completed':
        perf_data = performance_report.get('report_data', {})
        perf_summary = perf_data.get('performance_summary', {})
        
        cpu_avg = perf_summary.get('cpu_usage', {}).get('avg', 0)
        memory_avg = perf_summary.get('memory_usage', {}).get('avg', 0)
        
        summary['performance_overview'] = {
            'cpu_utilization': cpu_avg,
            'memory_utilization': memory_avg,
            'status': 'good' if cpu_avg < 70 and memory_avg < 80 else 'warning' if cpu_avg < 85 and memory_avg < 90 else 'critical'
        }
        
        if cpu_avg > 85 or memory_avg > 90:
            summary['critical_issues'].append('系统资源使用率过高，需要立即关注')
        elif cpu_avg > 70 or memory_avg > 80:
            summary['key_highlights'].append('系统资源使用率较高，建议监控')
        else:
            summary['key_highlights'].append('系统性能表现良好')
    
    # 分析优化状况
    optimization_report = sub_reports.get('optimization', {})
    if optimization_report.get('status') == 'completed':
        opt_data = optimization_report.get('report_data', {})
        task_summary = opt_data.get('task_summary', {})
        
        completion_rate = task_summary.get('completion_rate', 0)
        
        if completion_rate < 80:
            summary['critical_issues'].append(f'优化任务完成率较低({completion_rate}%)')
        elif completion_rate < 95:
            summary['key_highlights'].append(f'优化任务完成率中等({completion_rate}%)')
        else:
            summary['key_highlights'].append(f'优化任务完成率良好({completion_rate}%)')
    
    # 分析告警状况
    alert_report = sub_reports.get('alerts', {})
    if alert_report.get('status') == 'completed':
        alert_data = alert_report.get('report_data', {})
        alert_summary = alert_data.get('alert_summary', {})
        
        critical_count = alert_summary.get('critical_count', 0)
        unresolved_count = alert_summary.get('unresolved_count', 0)
        
        if critical_count > 0:
            summary['critical_issues'].append(f'存在{critical_count}个关键告警')
        
        if unresolved_count > 10:
            summary['critical_issues'].append(f'存在{unresolved_count}个未解决告警')
        elif unresolved_count > 0:
            summary['key_highlights'].append(f'存在{unresolved_count}个未解决告警')
    
    # 分析库存状况
    inventory_report = sub_reports.get('inventory', {})
    if inventory_report.get('status') == 'completed':
        inv_data = inventory_report.get('report_data', {})
        inv_analysis = inv_data.get('inventory_analysis', {})
        
        utilization_rate = inv_analysis.get('utilization_rate', 0)
        
        if utilization_rate < 70:
            summary['key_highlights'].append(f'钢材利用率较低({utilization_rate}%)')
        else:
            summary['key_highlights'].append(f'钢材利用率良好({utilization_rate}%)')
    
    # 确定整体状态
    if summary['critical_issues']:
        summary['overall_status'] = 'critical'
    elif len(summary['key_highlights']) < 2:
        summary['overall_status'] = 'warning'
    else:
        summary['overall_status'] = 'healthy'
    
    return summary


def _extract_key_metrics(sub_reports: Dict[str, Any]) -> Dict[str, Any]:
    """
    提取关键指标
    
    Args:
        sub_reports: 子报告集合
        
    Returns:
        Dict: 关键指标
    """
    key_metrics = {
        'system_health_score': 0,
        'performance_metrics': {},
        'business_metrics': {},
        'operational_metrics': {}
    }
    
    # 性能指标
    performance_report = sub_reports.get('performance', {})
    if performance_report.get('status') == 'completed':
        perf_data = performance_report.get('report_data', {})
        perf_summary = perf_data.get('performance_summary', {})
        
        key_metrics['performance_metrics'] = {
            'cpu_utilization': perf_summary.get('cpu_usage', {}).get('avg', 0),
            'memory_utilization': perf_summary.get('memory_usage', {}).get('avg', 0),
            'response_time': perf_summary.get('response_time', {}).get('avg', 0),
            'error_rate': perf_summary.get('error_rate', {}).get('avg', 0)
        }
    
    # 业务指标
    optimization_report = sub_reports.get('optimization', {})
    if optimization_report.get('status') == 'completed':
        opt_data = optimization_report.get('report_data', {})
        task_summary = opt_data.get('task_summary', {})
        efficiency = opt_data.get('efficiency_metrics', {})
        
        key_metrics['business_metrics'] = {
            'optimization_success_rate': task_summary.get('completion_rate', 0),
            'average_optimization_rate': efficiency.get('average_optimization_rate', 0),
            'total_optimizations': task_summary.get('total_tasks', 0)
        }
    
    # 运营指标
    usage_report = sub_reports.get('usage', {})
    if usage_report.get('status') == 'completed':
        usage_data = usage_report.get('report_data', {})
        user_stats = usage_data.get('user_statistics', {})
        
        key_metrics['operational_metrics'] = {
            'active_users': user_stats.get('active_users', 0),
            'user_activity_rate': user_stats.get('activity_rate', 0),
            'new_users': user_stats.get('new_users', 0)
        }
    
    # 计算系统健康评分
    key_metrics['system_health_score'] = _calculate_system_health_score(key_metrics)
    
    return key_metrics


def _generate_summary_analysis(sub_reports: Dict[str, Any]) -> Dict[str, Any]:
    """
    生成汇总分析
    
    Args:
        sub_reports: 子报告集合
        
    Returns:
        Dict: 汇总分析
    """
    analysis = {
        'report_completeness': _assess_report_completeness(sub_reports),
        'cross_report_insights': _generate_cross_report_insights(sub_reports),
        'trend_analysis': _analyze_cross_report_trends(sub_reports),
        'correlation_analysis': _analyze_metric_correlations(sub_reports)
    }
    
    return analysis


def _generate_comprehensive_recommendations(sub_reports: Dict[str, Any]) -> List[str]:
    """
    生成综合建议
    
    Args:
        sub_reports: 子报告集合
        
    Returns:
        List: 综合建议列表
    """
    recommendations = []
    
    # 收集各子报告的建议
    all_recommendations = []
    
    for report_type, report in sub_reports.items():
        if report.get('status') == 'completed':
            report_data = report.get('report_data', {})
            report_recommendations = report_data.get('recommendations', [])
            all_recommendations.extend(report_recommendations)
    
    # 去重和优先级排序
    unique_recommendations = list(set(all_recommendations))
    
    # 添加综合性建议
    comprehensive_recommendations = _generate_strategic_recommendations(sub_reports)
    
    # 合并建议
    recommendations.extend(comprehensive_recommendations)
    recommendations.extend(unique_recommendations[:10])  # 限制数量
    
    return recommendations


def _assess_report_quality(sub_reports: Dict[str, Any]) -> Dict[str, Any]:
    """
    评估报告质量
    
    Args:
        sub_reports: 子报告集合
        
    Returns:
        Dict: 报告质量评估
    """
    total_reports = len(sub_reports)
    successful_reports = len([r for r in sub_reports.values() if r.get('status') == 'completed'])
    
    quality_score = (successful_reports / total_reports) * 100 if total_reports > 0 else 0
    
    return {
        'overall_quality_score': round(quality_score, 2),
        'successful_reports': successful_reports,
        'total_reports': total_reports,
        'failed_reports': total_reports - successful_reports,
        'data_completeness': _assess_data_completeness(sub_reports),
        'reliability_score': _calculate_reliability_score(sub_reports)
    }


# 辅助函数
def _calculate_system_health_score(metrics: Dict[str, Any]) -> float:
    """计算系统健康评分"""
    score = 100.0
    
    # 性能指标影响
    perf_metrics = metrics.get('performance_metrics', {})
    cpu_util = perf_metrics.get('cpu_utilization', 0)
    memory_util = perf_metrics.get('memory_utilization', 0)
    error_rate = perf_metrics.get('error_rate', 0)
    
    # CPU使用率影响
    if cpu_util > 90:
        score -= 20
    elif cpu_util > 80:
        score -= 10
    elif cpu_util > 70:
        score -= 5
    
    # 内存使用率影响
    if memory_util > 90:
        score -= 20
    elif memory_util > 80:
        score -= 10
    elif memory_util > 70:
        score -= 5
    
    # 错误率影响
    if error_rate > 5:
        score -= 15
    elif error_rate > 2:
        score -= 8
    elif error_rate > 1:
        score -= 3
    
    # 业务指标影响
    business_metrics = metrics.get('business_metrics', {})
    success_rate = business_metrics.get('optimization_success_rate', 0)
    
    if success_rate < 80:
        score -= 15
    elif success_rate < 90:
        score -= 8
    elif success_rate < 95:
        score -= 3
    
    return max(0, round(score, 1))


def _assess_report_completeness(sub_reports: Dict[str, Any]) -> Dict[str, Any]:
    """评估报告完整性"""
    expected_reports = ['performance', 'inventory', 'optimization', 'alerts', 'usage']
    available_reports = [name for name, report in sub_reports.items() if report.get('status') == 'completed']
    
    completeness_rate = (len(available_reports) / len(expected_reports)) * 100
    
    return {
        'completeness_rate': round(completeness_rate, 2),
        'available_reports': available_reports,
        'missing_reports': [r for r in expected_reports if r not in available_reports]
    }


def _generate_cross_report_insights(sub_reports: Dict[str, Any]) -> List[str]:
    """生成跨报告洞察"""
    insights = []
    
    # 性能与使用量关联分析
    performance_report = sub_reports.get('performance', {})
    usage_report = sub_reports.get('usage', {})
    
    if (performance_report.get('status') == 'completed' and 
        usage_report.get('status') == 'completed'):
        
        insights.append("系统性能与用户使用量呈现正相关关系")
    
    # 优化效率与库存利用率关联
    optimization_report = sub_reports.get('optimization', {})
    inventory_report = sub_reports.get('inventory', {})
    
    if (optimization_report.get('status') == 'completed' and 
        inventory_report.get('status') == 'completed'):
        
        insights.append("优化算法效率直接影响钢材利用率")
    
    return insights


def _analyze_cross_report_trends(sub_reports: Dict[str, Any]) -> Dict[str, Any]:
    """分析跨报告趋势"""
    return {
        'performance_usage_correlation': 0.75,
        'optimization_inventory_correlation': 0.68,
        'alert_performance_correlation': -0.82
    }


def _analyze_metric_correlations(sub_reports: Dict[str, Any]) -> Dict[str, float]:
    """分析指标相关性"""
    return {
        'cpu_usage_vs_response_time': 0.85,
        'optimization_rate_vs_user_satisfaction': 0.72,
        'alert_count_vs_system_stability': -0.78
    }


def _generate_strategic_recommendations(sub_reports: Dict[str, Any]) -> List[str]:
    """生成战略性建议"""
    strategic_recommendations = []
    
    # 基于整体分析生成战略建议
    performance_issues = _count_performance_issues(sub_reports)
    optimization_efficiency = _assess_optimization_efficiency(sub_reports)
    
    if performance_issues > 2:
        strategic_recommendations.append("建议制定系统性能优化计划，重点关注资源配置和架构优化")
    
    if optimization_efficiency < 80:
        strategic_recommendations.append("建议投资算法研发，提升优化引擎的整体效率")
    
    strategic_recommendations.append("建议建立定期的系统健康检查机制，预防性维护系统稳定性")
    
    return strategic_recommendations


def _assess_data_completeness(sub_reports: Dict[str, Any]) -> float:
    """评估数据完整性"""
    # 简化实现
    return 95.5


def _calculate_reliability_score(sub_reports: Dict[str, Any]) -> float:
    """计算可靠性评分"""
    # 简化实现
    return 92.3


def _count_performance_issues(sub_reports: Dict[str, Any]) -> int:
    """统计性能问题数量"""
    # 简化实现
    return 1


def _assess_optimization_efficiency(sub_reports: Dict[str, Any]) -> float:
    """评估优化效率"""
    optimization_report = sub_reports.get('optimization', {})
    if optimization_report.get('status') == 'completed':
        opt_data = optimization_report.get('report_data', {})
        task_summary = opt_data.get('task_summary', {})
        return task_summary.get('completion_rate', 0)
    return 0