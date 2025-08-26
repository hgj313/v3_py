# -*- coding: utf-8 -*-
"""
报告调度器模块
管理定期报告任务的调度和协调
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any

from app.celery_app import periodic_task
from .performance import generate_performance_report_task
from .inventory import generate_inventory_report_task
from .optimization import generate_optimization_report_task
from .alerts import generate_alert_report_task
from .trends import generate_trend_report_task
from .usage import generate_usage_statistics_report_task
from .comprehensive import generate_comprehensive_report_task
from .cost_analysis import generate_cost_analysis_report_task
from .utils import send_daily_report_email

logger = logging.getLogger(__name__)


@periodic_task(
    run_every=timedelta(days=1),  # 每天运行一次
    queue='reporting'
)
def daily_report_task() -> Dict[str, Any]:
    """
    每日报告任务
    
    Returns:
        Dict: 报告生成结果
    """
    try:
        logger.info("开始生成每日报告")
        
        report_date = datetime.now().date()
        report_result = {
            'report_date': report_date.isoformat(),
            'report_type': 'daily',
            'generated_at': datetime.now().isoformat(),
            'reports': [],
            'total_reports': 0,
            'errors': []
        }
        
        # 生成各类报告
        report_tasks = [
            ('performance_report', generate_performance_report_task),
            ('inventory_report', generate_inventory_report_task),
            ('optimization_report', generate_optimization_report_task),
            ('alert_report', generate_alert_report_task)
        ]
        
        for report_name, task_func in report_tasks:
            try:
                result = task_func.apply(args=[report_date, 'daily']).get()
                report_result['reports'].append({
                    'name': report_name,
                    'status': 'completed',
                    'result': result
                })
            except Exception as e:
                error_msg = f"生成{report_name}失败: {str(e)}"
                logger.error(error_msg)
                report_result['errors'].append(error_msg)
                report_result['reports'].append({
                    'name': report_name,
                    'status': 'failed',
                    'error': error_msg
                })
        
        report_result['total_reports'] = len(report_result['reports'])
        report_result['completed_at'] = datetime.now().isoformat()
        
        # 发送邮件通知
        try:
            send_daily_report_email(report_result)
        except Exception as e:
            logger.error(f"发送每日报告邮件失败: {str(e)}")
        
        logger.info(f"每日报告生成完成，共生成 {report_result['total_reports']} 个报告")
        return report_result
        
    except Exception as e:
        logger.error(f"每日报告任务失败: {str(e)}")
        raise


@periodic_task(
    run_every=timedelta(weeks=1),  # 每周运行一次
    queue='reporting'
)
def weekly_report_task() -> Dict[str, Any]:
    """
    每周报告任务
    
    Returns:
        Dict: 报告生成结果
    """
    try:
        logger.info("开始生成每周报告")
        
        report_date = datetime.now().date()
        report_result = {
            'report_date': report_date.isoformat(),
            'report_type': 'weekly',
            'generated_at': datetime.now().isoformat(),
            'reports': [],
            'total_reports': 0,
            'errors': []
        }
        
        # 生成周报告
        weekly_tasks = [
            ('trend_report', generate_trend_report_task),
            ('usage_statistics', generate_usage_statistics_report_task),
            ('performance_summary', generate_performance_report_task)
        ]
        
        for report_name, task_func in weekly_tasks:
            try:
                result = task_func.apply(args=[report_date, 'weekly']).get()
                report_result['reports'].append({
                    'name': report_name,
                    'status': 'completed',
                    'result': result
                })
            except Exception as e:
                error_msg = f"生成{report_name}失败: {str(e)}"
                logger.error(error_msg)
                report_result['errors'].append(error_msg)
                report_result['reports'].append({
                    'name': report_name,
                    'status': 'failed',
                    'error': error_msg
                })
        
        report_result['total_reports'] = len(report_result['reports'])
        report_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(f"每周报告生成完成，共生成 {report_result['total_reports']} 个报告")
        return report_result
        
    except Exception as e:
        logger.error(f"每周报告任务失败: {str(e)}")
        raise


@periodic_task(
    run_every=timedelta(days=30),  # 每月运行一次
    queue='reporting'
)
def monthly_report_task() -> Dict[str, Any]:
    """
    每月报告任务
    
    Returns:
        Dict: 报告生成结果
    """
    try:
        logger.info("开始生成每月报告")
        
        report_date = datetime.now().date()
        report_result = {
            'report_date': report_date.isoformat(),
            'report_type': 'monthly',
            'generated_at': datetime.now().isoformat(),
            'reports': [],
            'total_reports': 0,
            'errors': []
        }
        
        # 生成月报告
        monthly_tasks = [
            ('comprehensive_report', generate_comprehensive_report_task),
            ('cost_analysis', generate_cost_analysis_report_task),
            ('monthly_trends', generate_trend_report_task)
        ]
        
        for report_name, task_func in monthly_tasks:
            try:
                result = task_func.apply(args=[report_date, 'monthly']).get()
                report_result['reports'].append({
                    'name': report_name,
                    'status': 'completed',
                    'result': result
                })
            except Exception as e:
                error_msg = f"生成{report_name}失败: {str(e)}"
                logger.error(error_msg)
                report_result['errors'].append(error_msg)
                report_result['reports'].append({
                    'name': report_name,
                    'status': 'failed',
                    'error': error_msg
                })
        
        report_result['total_reports'] = len(report_result['reports'])
        report_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(f"每月报告生成完成，共生成 {report_result['total_reports']} 个报告")
        return report_result
        
    except Exception as e:
        logger.error(f"每月报告任务失败: {str(e)}")
        raise