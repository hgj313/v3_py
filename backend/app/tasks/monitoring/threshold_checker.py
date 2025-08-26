# -*- coding: utf-8 -*-
"""
阈值检查器模块

负责检查系统指标是否超过预设阈值
"""

import logging
from typing import Dict, List, Any
from app.config import Config

logger = logging.getLogger(__name__)

# 默认阈值配置
DEFAULT_THRESHOLDS = {
    'cpu': {
        'warning': 70,
        'critical': 90
    },
    'memory': {
        'warning': 80,
        'critical': 95
    },
    'disk': {
        'warning': 80,
        'critical': 95
    },
    'load_average': {
        'warning': 2.0,
        'critical': 4.0
    }
}


def check_thresholds(metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    检查指标阈值
    
    Args:
        metrics: 系统指标数据
        
    Returns:
        List: 告警列表
    """
    alerts = []
    
    try:
        # 获取阈值配置
        thresholds = getattr(Config, 'MONITORING_THRESHOLDS', DEFAULT_THRESHOLDS)
        
        # 检查CPU使用率
        if 'cpu' in metrics and 'usage_percent' in metrics['cpu']:
            cpu_usage = metrics['cpu']['usage_percent']
            cpu_alerts = _check_cpu_thresholds(cpu_usage, thresholds.get('cpu', {}))
            alerts.extend(cpu_alerts)
        
        # 检查内存使用率
        if 'memory' in metrics and 'virtual' in metrics['memory']:
            memory_usage = metrics['memory']['virtual'].get('percent', 0)
            memory_alerts = _check_memory_thresholds(memory_usage, thresholds.get('memory', {}))
            alerts.extend(memory_alerts)
        
        # 检查磁盘使用率
        if 'disk' in metrics and 'usage' in metrics['disk']:
            disk_usage = metrics['disk']['usage'].get('percent', 0)
            disk_alerts = _check_disk_thresholds(disk_usage, thresholds.get('disk', {}))
            alerts.extend(disk_alerts)
        
        # 检查负载平均值
        if 'cpu' in metrics and 'load_average' in metrics['cpu']:
            load_avg = metrics['cpu']['load_average'].get('1min', 0)
            load_alerts = _check_load_thresholds(load_avg, thresholds.get('load_average', {}))
            alerts.extend(load_alerts)
        
    except Exception as e:
        logger.error(f"检查阈值失败: {str(e)}")
        alerts.append({
            'type': 'threshold_check_error',
            'level': 'warning',
            'message': f'阈值检查失败: {str(e)}',
            'timestamp': metrics.get('timestamp', '')
        })
    
    return alerts


def _check_cpu_thresholds(cpu_usage: float, thresholds: Dict[str, float]) -> List[Dict[str, Any]]:
    """
    检查CPU阈值
    
    Args:
        cpu_usage: CPU使用率
        thresholds: CPU阈值配置
        
    Returns:
        List: CPU告警列表
    """
    alerts = []
    
    critical_threshold = thresholds.get('critical', 90)
    warning_threshold = thresholds.get('warning', 70)
    
    if cpu_usage >= critical_threshold:
        alerts.append({
            'type': 'cpu_usage',
            'level': 'critical',
            'message': f'CPU使用率过高: {cpu_usage:.1f}%',
            'details': {
                'current_value': cpu_usage,
                'threshold': critical_threshold,
                'metric': 'cpu_usage_percent'
            }
        })
    elif cpu_usage >= warning_threshold:
        alerts.append({
            'type': 'cpu_usage',
            'level': 'warning',
            'message': f'CPU使用率较高: {cpu_usage:.1f}%',
            'details': {
                'current_value': cpu_usage,
                'threshold': warning_threshold,
                'metric': 'cpu_usage_percent'
            }
        })
    
    return alerts


def _check_memory_thresholds(memory_usage: float, thresholds: Dict[str, float]) -> List[Dict[str, Any]]:
    """
    检查内存阈值
    
    Args:
        memory_usage: 内存使用率
        thresholds: 内存阈值配置
        
    Returns:
        List: 内存告警列表
    """
    alerts = []
    
    critical_threshold = thresholds.get('critical', 95)
    warning_threshold = thresholds.get('warning', 80)
    
    if memory_usage >= critical_threshold:
        alerts.append({
            'type': 'memory_usage',
            'level': 'critical',
            'message': f'内存使用率过高: {memory_usage:.1f}%',
            'details': {
                'current_value': memory_usage,
                'threshold': critical_threshold,
                'metric': 'memory_usage_percent'
            }
        })
    elif memory_usage >= warning_threshold:
        alerts.append({
            'type': 'memory_usage',
            'level': 'warning',
            'message': f'内存使用率较高: {memory_usage:.1f}%',
            'details': {
                'current_value': memory_usage,
                'threshold': warning_threshold,
                'metric': 'memory_usage_percent'
            }
        })
    
    return alerts


def _check_disk_thresholds(disk_usage: float, thresholds: Dict[str, float]) -> List[Dict[str, Any]]:
    """
    检查磁盘阈值
    
    Args:
        disk_usage: 磁盘使用率
        thresholds: 磁盘阈值配置
        
    Returns:
        List: 磁盘告警列表
    """
    alerts = []
    
    critical_threshold = thresholds.get('critical', 95)
    warning_threshold = thresholds.get('warning', 80)
    
    if disk_usage >= critical_threshold:
        alerts.append({
            'type': 'disk_usage',
            'level': 'critical',
            'message': f'磁盘使用率过高: {disk_usage:.1f}%',
            'details': {
                'current_value': disk_usage,
                'threshold': critical_threshold,
                'metric': 'disk_usage_percent'
            }
        })
    elif disk_usage >= warning_threshold:
        alerts.append({
            'type': 'disk_usage',
            'level': 'warning',
            'message': f'磁盘使用率较高: {disk_usage:.1f}%',
            'details': {
                'current_value': disk_usage,
                'threshold': warning_threshold,
                'metric': 'disk_usage_percent'
            }
        })
    
    return alerts


def _check_load_thresholds(load_avg: float, thresholds: Dict[str, float]) -> List[Dict[str, Any]]:
    """
    检查负载平均值阈值
    
    Args:
        load_avg: 1分钟负载平均值
        thresholds: 负载阈值配置
        
    Returns:
        List: 负载告警列表
    """
    alerts = []
    
    critical_threshold = thresholds.get('critical', 4.0)
    warning_threshold = thresholds.get('warning', 2.0)
    
    if load_avg >= critical_threshold:
        alerts.append({
            'type': 'load_average',
            'level': 'critical',
            'message': f'系统负载过高: {load_avg:.2f}',
            'details': {
                'current_value': load_avg,
                'threshold': critical_threshold,
                'metric': 'load_average_1min'
            }
        })
    elif load_avg >= warning_threshold:
        alerts.append({
            'type': 'load_average',
            'level': 'warning',
            'message': f'系统负载较高: {load_avg:.2f}',
            'details': {
                'current_value': load_avg,
                'threshold': warning_threshold,
                'metric': 'load_average_1min'
            }
        })
    
    return alerts