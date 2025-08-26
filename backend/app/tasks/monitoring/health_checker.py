# -*- coding: utf-8 -*-
"""
健康检查模块

负责检查系统各组件的健康状态
"""

import logging
import redis
import sqlalchemy
from datetime import datetime
from typing import Dict, Any, List
from celery import Celery
from app.extensions import db
from app.config import Config

logger = logging.getLogger(__name__)


def perform_health_check() -> Dict[str, Any]:
    """
    执行完整的健康检查
    
    Returns:
        Dict: 健康检查结果
    """
    health_status = {
        'timestamp': datetime.now().isoformat(),
        'overall_status': 'healthy',
        'components': {}
    }
    
    # 检查数据库连接
    db_status = check_database_connection()
    health_status['components']['database'] = db_status
    
    # 检查Redis连接
    redis_status = check_redis_connection()
    health_status['components']['redis'] = redis_status
    
    # 检查Celery工作进程
    celery_status = check_celery_workers()
    health_status['components']['celery'] = celery_status
    
    # 检查应用程序状态
    app_status = check_application_status()
    health_status['components']['application'] = app_status
    
    # 确定整体状态
    component_statuses = [comp['status'] for comp in health_status['components'].values()]
    if 'critical' in component_statuses:
        health_status['overall_status'] = 'critical'
    elif 'warning' in component_statuses:
        health_status['overall_status'] = 'warning'
    
    return health_status


def check_database_connection() -> Dict[str, Any]:
    """
    检查数据库连接状态
    
    Returns:
        Dict: 数据库状态信息
    """
    try:
        # 执行简单查询测试连接
        result = db.session.execute(sqlalchemy.text('SELECT 1'))
        result.fetchone()
        
        # 检查连接池状态
        pool = db.engine.pool
        pool_status = {
            'size': pool.size(),
            'checked_in': pool.checkedin(),
            'checked_out': pool.checkedout(),
            'overflow': pool.overflow(),
            'invalid': pool.invalid()
        }
        
        return {
            'status': 'healthy',
            'message': '数据库连接正常',
            'details': {
                'connection_pool': pool_status,
                'response_time_ms': _measure_db_response_time()
            }
        }
    except Exception as e:
        logger.error(f"数据库健康检查失败: {str(e)}")
        return {
            'status': 'critical',
            'message': f'数据库连接失败: {str(e)}',
            'details': {'error': str(e)}
        }


def check_redis_connection() -> Dict[str, Any]:
    """
    检查Redis连接状态
    
    Returns:
        Dict: Redis状态信息
    """
    try:
        redis_url = Config.REDIS_URL or 'redis://localhost:6379/0'
        r = redis.from_url(redis_url)
        
        # 测试连接
        r.ping()
        
        # 获取Redis信息
        info = r.info()
        
        return {
            'status': 'healthy',
            'message': 'Redis连接正常',
            'details': {
                'version': info.get('redis_version', 'unknown'),
                'connected_clients': info.get('connected_clients', 0),
                'used_memory': info.get('used_memory_human', 'unknown'),
                'uptime_seconds': info.get('uptime_in_seconds', 0)
            }
        }
    except Exception as e:
        logger.error(f"Redis健康检查失败: {str(e)}")
        return {
            'status': 'critical',
            'message': f'Redis连接失败: {str(e)}',
            'details': {'error': str(e)}
        }


def check_celery_workers() -> Dict[str, Any]:
    """
    检查Celery工作进程状态
    
    Returns:
        Dict: Celery状态信息
    """
    try:
        from app.tasks import celery_app
        
        # 获取活跃工作进程
        inspect = celery_app.control.inspect()
        active_workers = inspect.active()
        stats = inspect.stats()
        
        if not active_workers:
            return {
                'status': 'warning',
                'message': '没有活跃的Celery工作进程',
                'details': {'active_workers': 0}
            }
        
        worker_count = len(active_workers)
        worker_details = {}
        
        for worker_name, worker_stats in (stats or {}).items():
            worker_details[worker_name] = {
                'pool': worker_stats.get('pool', {}),
                'total_tasks': worker_stats.get('total', {})
            }
        
        return {
            'status': 'healthy',
            'message': f'{worker_count}个Celery工作进程正在运行',
            'details': {
                'active_workers': worker_count,
                'worker_details': worker_details
            }
        }
    except Exception as e:
        logger.error(f"Celery健康检查失败: {str(e)}")
        return {
            'status': 'warning',
            'message': f'Celery状态检查失败: {str(e)}',
            'details': {'error': str(e)}
        }


def check_application_status() -> Dict[str, Any]:
    """
    检查应用程序状态
    
    Returns:
        Dict: 应用程序状态信息
    """
    try:
        # 检查关键服务是否可用
        from app.services.steel.steel_service import SteelService
        from app.services.optimization.optimization_service import OptimizationService
        
        # 简单的服务可用性检查
        steel_service = SteelService()
        optimization_service = OptimizationService()
        
        # 检查是否能正常实例化服务
        services_status = {
            'steel_service': 'available',
            'optimization_service': 'available'
        }
        
        return {
            'status': 'healthy',
            'message': '应用程序服务正常',
            'details': {
                'services': services_status,
                'uptime': _get_application_uptime()
            }
        }
    except Exception as e:
        logger.error(f"应用程序健康检查失败: {str(e)}")
        return {
            'status': 'warning',
            'message': f'应用程序状态检查失败: {str(e)}',
            'details': {'error': str(e)}
        }


def _measure_db_response_time() -> float:
    """
    测量数据库响应时间
    
    Returns:
        float: 响应时间（毫秒）
    """
    try:
        import time
        start_time = time.time()
        db.session.execute(sqlalchemy.text('SELECT 1'))
        end_time = time.time()
        return (end_time - start_time) * 1000
    except Exception:
        return -1


def _get_application_uptime() -> str:
    """
    获取应用程序运行时间
    
    Returns:
        str: 运行时间描述
    """
    try:
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        create_time = process.create_time()
        uptime_seconds = datetime.now().timestamp() - create_time
        
        hours = int(uptime_seconds // 3600)
        minutes = int((uptime_seconds % 3600) // 60)
        
        return f"{hours}小时{minutes}分钟"
    except Exception:
        return "未知"


def get_health_summary() -> Dict[str, Any]:
    """
    获取健康状态摘要
    
    Returns:
        Dict: 健康状态摘要
    """
    health_check = perform_health_check()
    
    summary = {
        'status': health_check['overall_status'],
        'timestamp': health_check['timestamp'],
        'components_count': len(health_check['components']),
        'healthy_components': len([c for c in health_check['components'].values() if c['status'] == 'healthy']),
        'warning_components': len([c for c in health_check['components'].values() if c['status'] == 'warning']),
        'critical_components': len([c for c in health_check['components'].values() if c['status'] == 'critical'])
    }
    
    return summary