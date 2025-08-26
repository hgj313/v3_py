# -*- coding: utf-8 -*-
"""
性能监控模块

负责监控应用程序性能指标
"""

import time
import logging
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from collections import defaultdict, deque
from app.extensions import db
from app.models.monitoring import PerformanceMetric

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """
    性能监控器
    """
    
    def __init__(self):
        self._metrics = defaultdict(deque)
        self._lock = threading.Lock()
        self._max_samples = 1000  # 最大样本数
    
    def record_request_time(self, endpoint: str, duration: float, status_code: int = 200):
        """
        记录请求响应时间
        
        Args:
            endpoint: API端点
            duration: 响应时间（秒）
            status_code: HTTP状态码
        """
        with self._lock:
            metric = {
                'timestamp': datetime.now(),
                'duration': duration,
                'status_code': status_code
            }
            
            self._metrics[f'request_{endpoint}'].append(metric)
            
            # 限制样本数量
            if len(self._metrics[f'request_{endpoint}']) > self._max_samples:
                self._metrics[f'request_{endpoint}'].popleft()
    
    def record_database_query_time(self, query_type: str, duration: float, success: bool = True):
        """
        记录数据库查询时间
        
        Args:
            query_type: 查询类型
            duration: 查询时间（秒）
            success: 是否成功
        """
        with self._lock:
            metric = {
                'timestamp': datetime.now(),
                'duration': duration,
                'success': success
            }
            
            self._metrics[f'db_{query_type}'].append(metric)
            
            if len(self._metrics[f'db_{query_type}']) > self._max_samples:
                self._metrics[f'db_{query_type}'].popleft()
    
    def record_task_execution_time(self, task_name: str, duration: float, success: bool = True):
        """
        记录任务执行时间
        
        Args:
            task_name: 任务名称
            duration: 执行时间（秒）
            success: 是否成功
        """
        with self._lock:
            metric = {
                'timestamp': datetime.now(),
                'duration': duration,
                'success': success
            }
            
            self._metrics[f'task_{task_name}'].append(metric)
            
            if len(self._metrics[f'task_{task_name}']) > self._max_samples:
                self._metrics[f'task_{task_name}'].popleft()
    
    def get_performance_summary(self, time_window: int = 3600) -> Dict[str, Any]:
        """
        获取性能摘要
        
        Args:
            time_window: 时间窗口（秒）
            
        Returns:
            Dict: 性能摘要
        """
        cutoff_time = datetime.now() - timedelta(seconds=time_window)
        summary = {
            'timestamp': datetime.now().isoformat(),
            'time_window_seconds': time_window,
            'requests': {},
            'database': {},
            'tasks': {}
        }
        
        with self._lock:
            for metric_key, samples in self._metrics.items():
                # 过滤时间窗口内的样本
                recent_samples = [s for s in samples if s['timestamp'] >= cutoff_time]
                
                if not recent_samples:
                    continue
                
                # 计算统计信息
                durations = [s['duration'] for s in recent_samples]
                stats = self._calculate_stats(durations)
                
                # 分类统计
                if metric_key.startswith('request_'):
                    endpoint = metric_key[8:]  # 移除 'request_' 前缀
                    summary['requests'][endpoint] = {
                        'count': len(recent_samples),
                        'success_rate': self._calculate_success_rate(recent_samples),
                        **stats
                    }
                elif metric_key.startswith('db_'):
                    query_type = metric_key[3:]  # 移除 'db_' 前缀
                    summary['database'][query_type] = {
                        'count': len(recent_samples),
                        'success_rate': self._calculate_success_rate(recent_samples),
                        **stats
                    }
                elif metric_key.startswith('task_'):
                    task_name = metric_key[5:]  # 移除 'task_' 前缀
                    summary['tasks'][task_name] = {
                        'count': len(recent_samples),
                        'success_rate': self._calculate_success_rate(recent_samples),
                        **stats
                    }
        
        return summary
    
    def _calculate_stats(self, durations: List[float]) -> Dict[str, float]:
        """
        计算统计信息
        
        Args:
            durations: 持续时间列表
            
        Returns:
            Dict: 统计信息
        """
        if not durations:
            return {
                'avg_duration': 0,
                'min_duration': 0,
                'max_duration': 0,
                'p50_duration': 0,
                'p95_duration': 0,
                'p99_duration': 0
            }
        
        sorted_durations = sorted(durations)
        count = len(sorted_durations)
        
        return {
            'avg_duration': sum(durations) / count,
            'min_duration': min(durations),
            'max_duration': max(durations),
            'p50_duration': sorted_durations[int(count * 0.5)],
            'p95_duration': sorted_durations[int(count * 0.95)],
            'p99_duration': sorted_durations[int(count * 0.99)]
        }
    
    def _calculate_success_rate(self, samples: List[Dict]) -> float:
        """
        计算成功率
        
        Args:
            samples: 样本列表
            
        Returns:
            float: 成功率
        """
        if not samples:
            return 0.0
        
        success_count = 0
        for sample in samples:
            if 'status_code' in sample:
                # HTTP请求
                if 200 <= sample['status_code'] < 400:
                    success_count += 1
            elif 'success' in sample:
                # 数据库查询或任务执行
                if sample['success']:
                    success_count += 1
            else:
                # 默认认为成功
                success_count += 1
        
        return success_count / len(samples)


# 全局性能监控器实例
performance_monitor = PerformanceMonitor()


def monitor_performance_task():
    """
    性能监控任务
    
    定期收集和保存性能指标
    """
    try:
        logger.info("开始性能监控任务")
        
        # 获取性能摘要
        summary = performance_monitor.get_performance_summary()
        
        # 保存到数据库
        _save_performance_metrics(summary)
        
        # 检查性能告警
        alerts = _check_performance_alerts(summary)
        
        if alerts:
            logger.warning(f"发现性能告警: {len(alerts)}个")
            for alert in alerts:
                logger.warning(f"性能告警: {alert['message']}")
        
        logger.info("性能监控任务完成")
        
    except Exception as e:
        logger.error(f"性能监控任务失败: {str(e)}")


def _save_performance_metrics(summary: Dict[str, Any]):
    """
    保存性能指标到数据库
    
    Args:
        summary: 性能摘要
    """
    try:
        timestamp = datetime.fromisoformat(summary['timestamp'].replace('Z', '+00:00'))
        
        # 保存请求性能指标
        for endpoint, metrics in summary.get('requests', {}).items():
            metric = PerformanceMetric(
                timestamp=timestamp,
                metric_type='request',
                metric_name=endpoint,
                value=metrics['avg_duration'],
                details=metrics
            )
            db.session.add(metric)
        
        # 保存数据库性能指标
        for query_type, metrics in summary.get('database', {}).items():
            metric = PerformanceMetric(
                timestamp=timestamp,
                metric_type='database',
                metric_name=query_type,
                value=metrics['avg_duration'],
                details=metrics
            )
            db.session.add(metric)
        
        # 保存任务性能指标
        for task_name, metrics in summary.get('tasks', {}).items():
            metric = PerformanceMetric(
                timestamp=timestamp,
                metric_type='task',
                metric_name=task_name,
                value=metrics['avg_duration'],
                details=metrics
            )
            db.session.add(metric)
        
        db.session.commit()
        
    except Exception as e:
        logger.error(f"保存性能指标失败: {str(e)}")
        db.session.rollback()


def _check_performance_alerts(summary: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    检查性能告警
    
    Args:
        summary: 性能摘要
        
    Returns:
        List: 告警列表
    """
    alerts = []
    
    # 检查请求响应时间
    for endpoint, metrics in summary.get('requests', {}).items():
        if metrics['avg_duration'] > 5.0:  # 5秒阈值
            alerts.append({
                'type': 'slow_request',
                'level': 'warning',
                'message': f'API端点 {endpoint} 响应时间过慢: {metrics["avg_duration"]:.2f}秒',
                'details': metrics
            })
        
        if metrics['success_rate'] < 0.95:  # 95%成功率阈值
            alerts.append({
                'type': 'low_success_rate',
                'level': 'warning',
                'message': f'API端点 {endpoint} 成功率过低: {metrics["success_rate"]:.1%}',
                'details': metrics
            })
    
    # 检查数据库查询时间
    for query_type, metrics in summary.get('database', {}).items():
        if metrics['avg_duration'] > 2.0:  # 2秒阈值
            alerts.append({
                'type': 'slow_database_query',
                'level': 'warning',
                'message': f'数据库查询 {query_type} 响应时间过慢: {metrics["avg_duration"]:.2f}秒',
                'details': metrics
            })
    
    # 检查任务执行时间
    for task_name, metrics in summary.get('tasks', {}).items():
        if metrics['avg_duration'] > 60.0:  # 60秒阈值
            alerts.append({
                'type': 'slow_task',
                'level': 'warning',
                'message': f'任务 {task_name} 执行时间过长: {metrics["avg_duration"]:.2f}秒',
                'details': metrics
            })
    
    return alerts


def get_performance_trends(metric_type: str, metric_name: str, hours: int = 24) -> Dict[str, Any]:
    """
    获取性能趋势数据
    
    Args:
        metric_type: 指标类型
        metric_name: 指标名称
        hours: 时间范围（小时）
        
    Returns:
        Dict: 趋势数据
    """
    try:
        start_time = datetime.now() - timedelta(hours=hours)
        
        metrics = PerformanceMetric.query.filter(
            PerformanceMetric.metric_type == metric_type,
            PerformanceMetric.metric_name == metric_name,
            PerformanceMetric.timestamp >= start_time
        ).order_by(PerformanceMetric.timestamp).all()
        
        if not metrics:
            return {'data_points': [], 'summary': {}}
        
        data_points = []
        values = []
        
        for metric in metrics:
            data_points.append({
                'timestamp': metric.timestamp.isoformat(),
                'value': metric.value,
                'details': metric.details
            })
            values.append(metric.value)
        
        # 计算趋势摘要
        summary = {
            'count': len(values),
            'avg': sum(values) / len(values),
            'min': min(values),
            'max': max(values),
            'trend': 'stable'  # 简化的趋势分析
        }
        
        # 简单的趋势分析
        if len(values) >= 2:
            recent_avg = sum(values[-10:]) / min(10, len(values))
            overall_avg = sum(values) / len(values)
            
            if recent_avg > overall_avg * 1.2:
                summary['trend'] = 'increasing'
            elif recent_avg < overall_avg * 0.8:
                summary['trend'] = 'decreasing'
        
        return {
            'data_points': data_points,
            'summary': summary
        }
        
    except Exception as e:
        logger.error(f"获取性能趋势失败: {str(e)}")
        return {'data_points': [], 'summary': {}}