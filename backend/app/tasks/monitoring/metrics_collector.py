# -*- coding: utf-8 -*-
"""
指标收集器模块

负责收集各种系统指标
"""

import psutil
import logging
from datetime import datetime
from typing import Dict, Any

logger = logging.getLogger(__name__)


def collect_system_metrics() -> Dict[str, Any]:
    """
    收集系统指标
    
    Returns:
        Dict: 系统指标数据
    """
    try:
        return {
            'timestamp': datetime.now().isoformat(),
            'cpu': _collect_cpu_metrics(),
            'memory': _collect_memory_metrics(),
            'disk': _collect_disk_metrics(),
            'network': _collect_network_metrics(),
            'processes': _collect_process_metrics()
        }
    except Exception as e:
        logger.error(f"收集系统指标失败: {str(e)}")
        return {}


def _collect_cpu_metrics() -> Dict[str, Any]:
    """
    收集CPU指标
    
    Returns:
        Dict: CPU指标
    """
    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        cpu_freq = psutil.cpu_freq()
        load_avg = psutil.getloadavg() if hasattr(psutil, 'getloadavg') else [0, 0, 0]
        
        return {
            'usage_percent': cpu_percent,
            'count': cpu_count,
            'frequency': {
                'current': cpu_freq.current if cpu_freq else 0,
                'min': cpu_freq.min if cpu_freq else 0,
                'max': cpu_freq.max if cpu_freq else 0
            },
            'load_average': {
                '1min': load_avg[0],
                '5min': load_avg[1],
                '15min': load_avg[2]
            }
        }
    except Exception as e:
        logger.error(f"收集CPU指标失败: {str(e)}")
        return {}


def _collect_memory_metrics() -> Dict[str, Any]:
    """
    收集内存指标
    
    Returns:
        Dict: 内存指标
    """
    try:
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        return {
            'virtual': {
                'total': memory.total,
                'available': memory.available,
                'used': memory.used,
                'free': memory.free,
                'percent': memory.percent
            },
            'swap': {
                'total': swap.total,
                'used': swap.used,
                'free': swap.free,
                'percent': swap.percent
            }
        }
    except Exception as e:
        logger.error(f"收集内存指标失败: {str(e)}")
        return {}


def _collect_disk_metrics() -> Dict[str, Any]:
    """
    收集磁盘指标
    
    Returns:
        Dict: 磁盘指标
    """
    try:
        disk_usage = psutil.disk_usage('/')
        disk_io = psutil.disk_io_counters()
        
        return {
            'usage': {
                'total': disk_usage.total,
                'used': disk_usage.used,
                'free': disk_usage.free,
                'percent': (disk_usage.used / disk_usage.total) * 100
            },
            'io': {
                'read_count': disk_io.read_count if disk_io else 0,
                'write_count': disk_io.write_count if disk_io else 0,
                'read_bytes': disk_io.read_bytes if disk_io else 0,
                'write_bytes': disk_io.write_bytes if disk_io else 0
            }
        }
    except Exception as e:
        logger.error(f"收集磁盘指标失败: {str(e)}")
        return {}


def _collect_network_metrics() -> Dict[str, Any]:
    """
    收集网络指标
    
    Returns:
        Dict: 网络指标
    """
    try:
        net_io = psutil.net_io_counters()
        net_connections = len(psutil.net_connections())
        
        return {
            'io': {
                'bytes_sent': net_io.bytes_sent if net_io else 0,
                'bytes_recv': net_io.bytes_recv if net_io else 0,
                'packets_sent': net_io.packets_sent if net_io else 0,
                'packets_recv': net_io.packets_recv if net_io else 0
            },
            'connections': net_connections
        }
    except Exception as e:
        logger.error(f"收集网络指标失败: {str(e)}")
        return {}


def _collect_process_metrics() -> Dict[str, Any]:
    """
    收集进程指标
    
    Returns:
        Dict: 进程指标
    """
    try:
        process_count = len(psutil.pids())
        boot_time = psutil.boot_time()
        
        return {
            'count': process_count,
            'boot_time': boot_time
        }
    except Exception as e:
        logger.error(f"收集进程指标失败: {str(e)}")
        return {}