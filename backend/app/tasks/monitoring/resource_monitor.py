# -*- coding: utf-8 -*-
"""
资源监控模块

负责监控系统资源使用情况
"""

import psutil
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from app.extensions import db
from app.models.monitoring import ResourceUsage

logger = logging.getLogger(__name__)


def monitor_resource_usage() -> Dict[str, Any]:
    """
    监控资源使用情况
    
    Returns:
        Dict: 资源使用数据
    """
    try:
        logger.info("开始资源使用监控")
        
        resource_data = {
            'timestamp': datetime.now().isoformat(),
            'cpu': _monitor_cpu_usage(),
            'memory': _monitor_memory_usage(),
            'disk': _monitor_disk_usage(),
            'network': _monitor_network_usage(),
            'processes': _monitor_process_usage()
        }
        
        # 保存到数据库
        _save_resource_usage(resource_data)
        
        # 检查资源告警
        alerts = _check_resource_alerts(resource_data)
        
        if alerts:
            logger.warning(f"发现资源告警: {len(alerts)}个")
            for alert in alerts:
                logger.warning(f"资源告警: {alert['message']}")
        
        logger.info("资源使用监控完成")
        return resource_data
        
    except Exception as e:
        logger.error(f"资源监控失败: {str(e)}")
        return {}


def _monitor_cpu_usage() -> Dict[str, Any]:
    """
    监控CPU使用情况
    
    Returns:
        Dict: CPU使用数据
    """
    try:
        # CPU使用率
        cpu_percent = psutil.cpu_percent(interval=1, percpu=True)
        cpu_avg = psutil.cpu_percent(interval=1)
        
        # CPU频率
        cpu_freq = psutil.cpu_freq()
        
        # 负载平均值
        try:
            load_avg = psutil.getloadavg()
        except AttributeError:
            # Windows系统不支持getloadavg
            load_avg = [0, 0, 0]
        
        # CPU时间
        cpu_times = psutil.cpu_times()
        
        return {
            'usage_percent': cpu_avg,
            'usage_per_cpu': cpu_percent,
            'frequency': {
                'current': cpu_freq.current if cpu_freq else 0,
                'min': cpu_freq.min if cpu_freq else 0,
                'max': cpu_freq.max if cpu_freq else 0
            },
            'load_average': {
                '1min': load_avg[0],
                '5min': load_avg[1],
                '15min': load_avg[2]
            },
            'times': {
                'user': cpu_times.user,
                'system': cpu_times.system,
                'idle': cpu_times.idle,
                'iowait': getattr(cpu_times, 'iowait', 0)
            }
        }
    except Exception as e:
        logger.error(f"CPU监控失败: {str(e)}")
        return {}


def _monitor_memory_usage() -> Dict[str, Any]:
    """
    监控内存使用情况
    
    Returns:
        Dict: 内存使用数据
    """
    try:
        # 虚拟内存
        virtual_memory = psutil.virtual_memory()
        
        # 交换内存
        swap_memory = psutil.swap_memory()
        
        return {
            'virtual': {
                'total': virtual_memory.total,
                'available': virtual_memory.available,
                'used': virtual_memory.used,
                'free': virtual_memory.free,
                'percent': virtual_memory.percent,
                'buffers': getattr(virtual_memory, 'buffers', 0),
                'cached': getattr(virtual_memory, 'cached', 0)
            },
            'swap': {
                'total': swap_memory.total,
                'used': swap_memory.used,
                'free': swap_memory.free,
                'percent': swap_memory.percent,
                'sin': swap_memory.sin,
                'sout': swap_memory.sout
            }
        }
    except Exception as e:
        logger.error(f"内存监控失败: {str(e)}")
        return {}


def _monitor_disk_usage() -> Dict[str, Any]:
    """
    监控磁盘使用情况
    
    Returns:
        Dict: 磁盘使用数据
    """
    try:
        # 磁盘使用情况
        disk_usage = psutil.disk_usage('/')
        
        # 磁盘IO统计
        disk_io = psutil.disk_io_counters()
        
        # 磁盘分区信息
        partitions = []
        for partition in psutil.disk_partitions():
            try:
                partition_usage = psutil.disk_usage(partition.mountpoint)
                partitions.append({
                    'device': partition.device,
                    'mountpoint': partition.mountpoint,
                    'fstype': partition.fstype,
                    'total': partition_usage.total,
                    'used': partition_usage.used,
                    'free': partition_usage.free,
                    'percent': (partition_usage.used / partition_usage.total) * 100
                })
            except PermissionError:
                # 跳过无权限访问的分区
                continue
        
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
                'write_bytes': disk_io.write_bytes if disk_io else 0,
                'read_time': disk_io.read_time if disk_io else 0,
                'write_time': disk_io.write_time if disk_io else 0
            },
            'partitions': partitions
        }
    except Exception as e:
        logger.error(f"磁盘监控失败: {str(e)}")
        return {}


def _monitor_network_usage() -> Dict[str, Any]:
    """
    监控网络使用情况
    
    Returns:
        Dict: 网络使用数据
    """
    try:
        # 网络IO统计
        net_io = psutil.net_io_counters()
        
        # 网络连接统计
        connections = psutil.net_connections()
        connection_stats = {
            'total': len(connections),
            'established': len([c for c in connections if c.status == 'ESTABLISHED']),
            'listen': len([c for c in connections if c.status == 'LISTEN']),
            'time_wait': len([c for c in connections if c.status == 'TIME_WAIT'])
        }
        
        # 网络接口统计
        interfaces = {}
        for interface, stats in psutil.net_io_counters(pernic=True).items():
            interfaces[interface] = {
                'bytes_sent': stats.bytes_sent,
                'bytes_recv': stats.bytes_recv,
                'packets_sent': stats.packets_sent,
                'packets_recv': stats.packets_recv,
                'errin': stats.errin,
                'errout': stats.errout,
                'dropin': stats.dropin,
                'dropout': stats.dropout
            }
        
        return {
            'io': {
                'bytes_sent': net_io.bytes_sent if net_io else 0,
                'bytes_recv': net_io.bytes_recv if net_io else 0,
                'packets_sent': net_io.packets_sent if net_io else 0,
                'packets_recv': net_io.packets_recv if net_io else 0,
                'errin': net_io.errin if net_io else 0,
                'errout': net_io.errout if net_io else 0,
                'dropin': net_io.dropin if net_io else 0,
                'dropout': net_io.dropout if net_io else 0
            },
            'connections': connection_stats,
            'interfaces': interfaces
        }
    except Exception as e:
        logger.error(f"网络监控失败: {str(e)}")
        return {}


def _monitor_process_usage() -> Dict[str, Any]:
    """
    监控进程使用情况
    
    Returns:
        Dict: 进程使用数据
    """
    try:
        # 进程总数
        process_count = len(psutil.pids())
        
        # 获取当前进程信息
        current_process = psutil.Process()
        
        # 获取资源使用最多的进程
        top_processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                proc_info = proc.info
                if proc_info['cpu_percent'] > 0 or proc_info['memory_percent'] > 0:
                    top_processes.append(proc_info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        # 按CPU使用率排序，取前10个
        top_processes.sort(key=lambda x: x['cpu_percent'], reverse=True)
        top_processes = top_processes[:10]
        
        return {
            'total_count': process_count,
            'current_process': {
                'pid': current_process.pid,
                'name': current_process.name(),
                'cpu_percent': current_process.cpu_percent(),
                'memory_percent': current_process.memory_percent(),
                'memory_info': current_process.memory_info()._asdict(),
                'num_threads': current_process.num_threads(),
                'create_time': current_process.create_time()
            },
            'top_processes': top_processes
        }
    except Exception as e:
        logger.error(f"进程监控失败: {str(e)}")
        return {}


def _save_resource_usage(resource_data: Dict[str, Any]):
    """
    保存资源使用数据到数据库
    
    Args:
        resource_data: 资源使用数据
    """
    try:
        timestamp = datetime.fromisoformat(resource_data['timestamp'].replace('Z', '+00:00'))
        
        # 保存CPU使用率
        if 'cpu' in resource_data and 'usage_percent' in resource_data['cpu']:
            cpu_usage = ResourceUsage(
                timestamp=timestamp,
                resource_type='cpu',
                metric_name='usage_percent',
                value=resource_data['cpu']['usage_percent'],
                details=resource_data['cpu']
            )
            db.session.add(cpu_usage)
        
        # 保存内存使用率
        if 'memory' in resource_data and 'virtual' in resource_data['memory']:
            memory_usage = ResourceUsage(
                timestamp=timestamp,
                resource_type='memory',
                metric_name='usage_percent',
                value=resource_data['memory']['virtual']['percent'],
                details=resource_data['memory']
            )
            db.session.add(memory_usage)
        
        # 保存磁盘使用率
        if 'disk' in resource_data and 'usage' in resource_data['disk']:
            disk_usage = ResourceUsage(
                timestamp=timestamp,
                resource_type='disk',
                metric_name='usage_percent',
                value=resource_data['disk']['usage']['percent'],
                details=resource_data['disk']
            )
            db.session.add(disk_usage)
        
        db.session.commit()
        
    except Exception as e:
        logger.error(f"保存资源使用数据失败: {str(e)}")
        db.session.rollback()


def _check_resource_alerts(resource_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    检查资源告警
    
    Args:
        resource_data: 资源使用数据
        
    Returns:
        List: 告警列表
    """
    alerts = []
    
    # 检查CPU使用率
    if 'cpu' in resource_data and 'usage_percent' in resource_data['cpu']:
        cpu_usage = resource_data['cpu']['usage_percent']
        if cpu_usage > 90:
            alerts.append({
                'type': 'high_cpu_usage',
                'level': 'critical',
                'message': f'CPU使用率过高: {cpu_usage:.1f}%',
                'details': resource_data['cpu']
            })
        elif cpu_usage > 70:
            alerts.append({
                'type': 'high_cpu_usage',
                'level': 'warning',
                'message': f'CPU使用率较高: {cpu_usage:.1f}%',
                'details': resource_data['cpu']
            })
    
    # 检查内存使用率
    if 'memory' in resource_data and 'virtual' in resource_data['memory']:
        memory_usage = resource_data['memory']['virtual']['percent']
        if memory_usage > 95:
            alerts.append({
                'type': 'high_memory_usage',
                'level': 'critical',
                'message': f'内存使用率过高: {memory_usage:.1f}%',
                'details': resource_data['memory']
            })
        elif memory_usage > 80:
            alerts.append({
                'type': 'high_memory_usage',
                'level': 'warning',
                'message': f'内存使用率较高: {memory_usage:.1f}%',
                'details': resource_data['memory']
            })
    
    # 检查磁盘使用率
    if 'disk' in resource_data and 'usage' in resource_data['disk']:
        disk_usage = resource_data['disk']['usage']['percent']
        if disk_usage > 95:
            alerts.append({
                'type': 'high_disk_usage',
                'level': 'critical',
                'message': f'磁盘使用率过高: {disk_usage:.1f}%',
                'details': resource_data['disk']
            })
        elif disk_usage > 80:
            alerts.append({
                'type': 'high_disk_usage',
                'level': 'warning',
                'message': f'磁盘使用率较高: {disk_usage:.1f}%',
                'details': resource_data['disk']
            })
    
    return alerts


def get_resource_trends(resource_type: str, metric_name: str, hours: int = 24) -> Dict[str, Any]:
    """
    获取资源使用趋势
    
    Args:
        resource_type: 资源类型
        metric_name: 指标名称
        hours: 时间范围（小时）
        
    Returns:
        Dict: 趋势数据
    """
    try:
        start_time = datetime.now() - timedelta(hours=hours)
        
        usage_records = ResourceUsage.query.filter(
            ResourceUsage.resource_type == resource_type,
            ResourceUsage.metric_name == metric_name,
            ResourceUsage.timestamp >= start_time
        ).order_by(ResourceUsage.timestamp).all()
        
        if not usage_records:
            return {'data_points': [], 'summary': {}}
        
        data_points = []
        values = []
        
        for record in usage_records:
            data_points.append({
                'timestamp': record.timestamp.isoformat(),
                'value': record.value,
                'details': record.details
            })
            values.append(record.value)
        
        # 计算趋势摘要
        summary = {
            'count': len(values),
            'avg': sum(values) / len(values),
            'min': min(values),
            'max': max(values),
            'current': values[-1] if values else 0,
            'trend': 'stable'
        }
        
        # 简单的趋势分析
        if len(values) >= 10:
            recent_avg = sum(values[-5:]) / 5
            earlier_avg = sum(values[-10:-5]) / 5
            
            if recent_avg > earlier_avg * 1.1:
                summary['trend'] = 'increasing'
            elif recent_avg < earlier_avg * 0.9:
                summary['trend'] = 'decreasing'
        
        return {
            'data_points': data_points,
            'summary': summary
        }
        
    except Exception as e:
        logger.error(f"获取资源趋势失败: {str(e)}")
        return {'data_points': [], 'summary': {}}