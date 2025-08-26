# -*- coding: utf-8 -*-
"""
系统监控任务模块

提供系统监控、健康检查、性能监控等功能
重构后使用子模块实现具体功能
"""

import logging
from datetime import datetime
from typing import Dict, Any
from app.tasks.base import BaseTask
from app.tasks.monitoring.system_monitor import system_monitoring_task
from app.tasks.monitoring.health_checker import health_check_task
from app.tasks.monitoring.performance_monitor import performance_monitoring_task
from app.tasks.monitoring.resource_monitor import resource_monitoring_task
from app.tasks.monitoring.database_monitor import database_monitoring_task
from app.tasks.monitoring.alert_manager import process_monitoring_alerts

logger = logging.getLogger(__name__)


class SystemMonitoringTask(BaseTask):
    """
    系统监控任务
    重构后的主监控任务，协调各个子监控模块
    """
    
    def __init__(self):
        super().__init__()
    
    def run(self) -> Dict[str, Any]:
        """
        执行系统监控
        
        Returns:
            Dict: 监控结果
        """
        try:
            results = {}
            alerts = []
            
            # 执行系统监控
            system_result = system_monitoring_task()
            results['system_monitoring'] = system_result
            if 'alerts' in system_result:
                alerts.extend(system_result['alerts'])
            
            # 执行健康检查
            health_result = health_check_task()
            results['health_check'] = health_result
            if 'alerts' in health_result:
                alerts.extend(health_result['alerts'])
            
            # 执行性能监控
            performance_result = performance_monitoring_task()
            results['performance_monitoring'] = performance_result
            if 'alerts' in performance_result:
                alerts.extend(performance_result['alerts'])
            
            # 执行资源监控
            resource_result = resource_monitoring_task()
            results['resource_monitoring'] = resource_result
            if 'alerts' in resource_result:
                alerts.extend(resource_result['alerts'])
            
            # 执行数据库监控
            database_result = database_monitoring_task()
            results['database_monitoring'] = database_result
            if 'alerts' in database_result:
                alerts.extend(database_result['alerts'])
            
            # 处理所有告警
            if alerts:
                alert_result = process_monitoring_alerts(alerts)
                results['alert_processing'] = alert_result
            
            return {
                'status': 'success',
                'results': results,
                'total_alerts': len(alerts),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"系统监控任务执行失败: {str(e)}")
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }


# ========== 兼容性函数 ==========
# 保留原有函数接口以确保向后兼容

def system_monitoring_task() -> Dict[str, Any]:
    """
    系统监控任务（兼容性函数）
    
    Returns:
        Dict: 监控结果
    """
    task = SystemMonitoringTask()
    return task.run()


# 创建监控任务实例
monitoring_task = SystemMonitoringTask()