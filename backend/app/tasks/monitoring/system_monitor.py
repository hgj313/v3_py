# -*- coding: utf-8 -*-
"""
系统监控模块

实现系统级别的监控任务
"""

import logging
import psutil
from datetime import datetime, timedelta
from typing import Dict, List, Any

from app.celery_app import periodic_task
from app.models import db, SystemMetric
from app.tasks.notification import send_system_alert_task
from .metrics_collector import collect_system_metrics
from .threshold_checker import check_thresholds
from .metrics_storage import save_metrics_to_db

logger = logging.getLogger(__name__)


@periodic_task(
    run_every=timedelta(minutes=5),  # 每5分钟运行一次
    queue='monitoring'
)
def system_monitoring_task() -> Dict[str, Any]:
    """
    系统监控任务
    
    Returns:
        Dict: 监控结果
    """
    try:
        logger.info("开始执行系统监控任务")
        
        monitoring_result = {
            'timestamp': datetime.now().isoformat(),
            'metrics': {},
            'alerts': [],
            'status': 'healthy'
        }
        
        # 收集系统指标
        metrics = collect_system_metrics()
        monitoring_result['metrics'] = metrics
        
        # 检查阈值并生成告警
        alerts = check_thresholds(metrics)
        monitoring_result['alerts'] = alerts
        
        # 保存指标到数据库
        save_metrics_to_db(metrics)
        
        # 发送告警通知
        if alerts:
            monitoring_result['status'] = 'warning' if any(alert['level'] == 'warning' for alert in alerts) else 'critical'
            for alert in alerts:
                if alert['level'] in ['critical', 'warning']:
                    send_system_alert_task.delay(
                        alert_type='system_monitoring',
                        message=alert['message'],
                        level=alert['level'],
                        details=alert.get('details', {})
                    )
        
        logger.info(f"系统监控任务完成，状态: {monitoring_result['status']}")
        return monitoring_result
        
    except Exception as e:
        logger.error(f"系统监控任务执行失败: {str(e)}")
        return {
            'timestamp': datetime.now().isoformat(),
            'status': 'error',
            'error': str(e)
        }