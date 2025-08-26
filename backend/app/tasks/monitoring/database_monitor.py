# -*- coding: utf-8 -*-
"""
数据库监控模块

负责监控数据库连接和性能
"""

import time
import logging
import sqlalchemy
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from sqlalchemy import text
from app.extensions import db
from app.models.monitoring import DatabaseMetric

logger = logging.getLogger(__name__)


def monitor_database() -> Dict[str, Any]:
    """
    监控数据库状态
    
    Returns:
        Dict: 数据库监控数据
    """
    try:
        logger.info("开始数据库监控")
        
        monitoring_data = {
            'timestamp': datetime.now().isoformat(),
            'connection_pool': _monitor_connection_pool(),
            'query_performance': _monitor_query_performance(),
            'database_size': _monitor_database_size(),
            'table_statistics': _monitor_table_statistics(),
            'slow_queries': _detect_slow_queries(),
            'locks': _monitor_database_locks()
        }
        
        # 保存监控数据
        _save_database_metrics(monitoring_data)
        
        # 检查数据库告警
        alerts = _check_database_alerts(monitoring_data)
        
        if alerts:
            logger.warning(f"发现数据库告警: {len(alerts)}个")
            for alert in alerts:
                logger.warning(f"数据库告警: {alert['message']}")
        
        logger.info("数据库监控完成")
        return monitoring_data
        
    except Exception as e:
        logger.error(f"数据库监控失败: {str(e)}")
        return {}


def _monitor_connection_pool() -> Dict[str, Any]:
    """
    监控数据库连接池
    
    Returns:
        Dict: 连接池状态
    """
    try:
        pool = db.engine.pool
        
        return {
            'size': pool.size(),
            'checked_in': pool.checkedin(),
            'checked_out': pool.checkedout(),
            'overflow': pool.overflow(),
            'invalid': pool.invalid(),
            'pool_class': pool.__class__.__name__,
            'pool_timeout': getattr(pool, '_timeout', None)
        }
    except Exception as e:
        logger.error(f"连接池监控失败: {str(e)}")
        return {}


def _monitor_query_performance() -> Dict[str, Any]:
    """
    监控查询性能
    
    Returns:
        Dict: 查询性能数据
    """
    try:
        performance_data = {}
        
        # 测试简单查询响应时间
        start_time = time.time()
        db.session.execute(text('SELECT 1'))
        simple_query_time = (time.time() - start_time) * 1000
        
        performance_data['simple_query_ms'] = simple_query_time
        
        # 测试复杂查询（如果有表的话）
        try:
            start_time = time.time()
            result = db.session.execute(text("""
                SELECT COUNT(*) as total_records 
                FROM information_schema.tables 
                WHERE table_schema = DATABASE()
            """))
            table_count = result.scalar()
            complex_query_time = (time.time() - start_time) * 1000
            
            performance_data['complex_query_ms'] = complex_query_time
            performance_data['table_count'] = table_count
        except Exception:
            # 如果查询失败，使用默认值
            performance_data['complex_query_ms'] = 0
            performance_data['table_count'] = 0
        
        return performance_data
        
    except Exception as e:
        logger.error(f"查询性能监控失败: {str(e)}")
        return {}


def _monitor_database_size() -> Dict[str, Any]:
    """
    监控数据库大小
    
    Returns:
        Dict: 数据库大小信息
    """
    try:
        size_data = {}
        
        # 获取数据库大小（MySQL/PostgreSQL）
        try:
            if 'mysql' in str(db.engine.url).lower():
                # MySQL查询
                result = db.session.execute(text("""
                    SELECT 
                        ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS db_size_mb
                    FROM information_schema.tables 
                    WHERE table_schema = DATABASE()
                """))
                size_mb = result.scalar() or 0
            elif 'postgresql' in str(db.engine.url).lower():
                # PostgreSQL查询
                result = db.session.execute(text("""
                    SELECT pg_size_pretty(pg_database_size(current_database()))
                """))
                size_str = result.scalar() or '0 MB'
                # 简单解析大小字符串
                size_mb = _parse_size_string(size_str)
            else:
                # SQLite或其他数据库
                size_mb = 0
            
            size_data['total_size_mb'] = size_mb
            
        except Exception as e:
            logger.warning(f"获取数据库大小失败: {str(e)}")
            size_data['total_size_mb'] = 0
        
        return size_data
        
    except Exception as e:
        logger.error(f"数据库大小监控失败: {str(e)}")
        return {}


def _monitor_table_statistics() -> Dict[str, Any]:
    """
    监控表统计信息
    
    Returns:
        Dict: 表统计数据
    """
    try:
        table_stats = {}
        
        # 获取表统计信息
        try:
            if 'mysql' in str(db.engine.url).lower():
                # MySQL查询
                result = db.session.execute(text("""
                    SELECT 
                        table_name,
                        table_rows,
                        ROUND((data_length + index_length) / 1024 / 1024, 2) AS size_mb
                    FROM information_schema.tables 
                    WHERE table_schema = DATABASE()
                    ORDER BY (data_length + index_length) DESC
                    LIMIT 10
                """))
                
                tables = []
                for row in result:
                    tables.append({
                        'name': row[0],
                        'rows': row[1] or 0,
                        'size_mb': row[2] or 0
                    })
                
                table_stats['top_tables'] = tables
                
            elif 'postgresql' in str(db.engine.url).lower():
                # PostgreSQL查询
                result = db.session.execute(text("""
                    SELECT 
                        schemaname,
                        tablename,
                        n_tup_ins as inserts,
                        n_tup_upd as updates,
                        n_tup_del as deletes
                    FROM pg_stat_user_tables
                    ORDER BY (n_tup_ins + n_tup_upd + n_tup_del) DESC
                    LIMIT 10
                """))
                
                tables = []
                for row in result:
                    tables.append({
                        'schema': row[0],
                        'name': row[1],
                        'inserts': row[2] or 0,
                        'updates': row[3] or 0,
                        'deletes': row[4] or 0
                    })
                
                table_stats['active_tables'] = tables
            
        except Exception as e:
            logger.warning(f"获取表统计信息失败: {str(e)}")
            table_stats['error'] = str(e)
        
        return table_stats
        
    except Exception as e:
        logger.error(f"表统计监控失败: {str(e)}")
        return {}


def _detect_slow_queries() -> List[Dict[str, Any]]:
    """
    检测慢查询
    
    Returns:
        List: 慢查询列表
    """
    try:
        slow_queries = []
        
        # 检测慢查询（MySQL）
        try:
            if 'mysql' in str(db.engine.url).lower():
                result = db.session.execute(text("""
                    SELECT 
                        query_time,
                        lock_time,
                        rows_sent,
                        rows_examined,
                        sql_text
                    FROM mysql.slow_log 
                    WHERE start_time >= DATE_SUB(NOW(), INTERVAL 1 HOUR)
                    ORDER BY query_time DESC
                    LIMIT 10
                """))
                
                for row in result:
                    slow_queries.append({
                        'query_time': float(row[0]),
                        'lock_time': float(row[1]),
                        'rows_sent': int(row[2]),
                        'rows_examined': int(row[3]),
                        'sql_text': row[4][:200] + '...' if len(row[4]) > 200 else row[4]
                    })
            
        except Exception as e:
            logger.warning(f"检测慢查询失败: {str(e)}")
        
        return slow_queries
        
    except Exception as e:
        logger.error(f"慢查询检测失败: {str(e)}")
        return []


def _monitor_database_locks() -> Dict[str, Any]:
    """
    监控数据库锁
    
    Returns:
        Dict: 锁信息
    """
    try:
        lock_data = {}
        
        # 检测数据库锁（MySQL）
        try:
            if 'mysql' in str(db.engine.url).lower():
                result = db.session.execute(text("""
                    SELECT COUNT(*) as lock_count
                    FROM information_schema.innodb_locks
                """))
                lock_count = result.scalar() or 0
                lock_data['active_locks'] = lock_count
                
                # 检测锁等待
                result = db.session.execute(text("""
                    SELECT COUNT(*) as waiting_count
                    FROM information_schema.innodb_lock_waits
                """))
                waiting_count = result.scalar() or 0
                lock_data['waiting_locks'] = waiting_count
                
            elif 'postgresql' in str(db.engine.url).lower():
                # PostgreSQL锁查询
                result = db.session.execute(text("""
                    SELECT COUNT(*) as lock_count
                    FROM pg_locks
                    WHERE NOT granted
                """))
                lock_count = result.scalar() or 0
                lock_data['waiting_locks'] = lock_count
            
        except Exception as e:
            logger.warning(f"检测数据库锁失败: {str(e)}")
            lock_data['error'] = str(e)
        
        return lock_data
        
    except Exception as e:
        logger.error(f"数据库锁监控失败: {str(e)}")
        return {}


def _save_database_metrics(monitoring_data: Dict[str, Any]):
    """
    保存数据库监控指标
    
    Args:
        monitoring_data: 监控数据
    """
    try:
        timestamp = datetime.fromisoformat(monitoring_data['timestamp'].replace('Z', '+00:00'))
        
        # 保存连接池指标
        if 'connection_pool' in monitoring_data:
            pool_data = monitoring_data['connection_pool']
            if 'checked_out' in pool_data:
                metric = DatabaseMetric(
                    timestamp=timestamp,
                    metric_type='connection_pool',
                    metric_name='checked_out',
                    value=pool_data['checked_out'],
                    details=pool_data
                )
                db.session.add(metric)
        
        # 保存查询性能指标
        if 'query_performance' in monitoring_data:
            perf_data = monitoring_data['query_performance']
            if 'simple_query_ms' in perf_data:
                metric = DatabaseMetric(
                    timestamp=timestamp,
                    metric_type='query_performance',
                    metric_name='simple_query_time',
                    value=perf_data['simple_query_ms'],
                    details=perf_data
                )
                db.session.add(metric)
        
        # 保存数据库大小指标
        if 'database_size' in monitoring_data:
            size_data = monitoring_data['database_size']
            if 'total_size_mb' in size_data:
                metric = DatabaseMetric(
                    timestamp=timestamp,
                    metric_type='database_size',
                    metric_name='total_size',
                    value=size_data['total_size_mb'],
                    details=size_data
                )
                db.session.add(metric)
        
        db.session.commit()
        
    except Exception as e:
        logger.error(f"保存数据库监控指标失败: {str(e)}")
        db.session.rollback()


def _check_database_alerts(monitoring_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    检查数据库告警
    
    Args:
        monitoring_data: 监控数据
        
    Returns:
        List: 告警列表
    """
    alerts = []
    
    # 检查连接池使用率
    if 'connection_pool' in monitoring_data:
        pool_data = monitoring_data['connection_pool']
        if 'checked_out' in pool_data and 'size' in pool_data:
            if pool_data['size'] > 0:
                usage_rate = pool_data['checked_out'] / pool_data['size']
                if usage_rate > 0.9:
                    alerts.append({
                        'type': 'high_connection_pool_usage',
                        'level': 'warning',
                        'message': f'数据库连接池使用率过高: {usage_rate:.1%}',
                        'details': pool_data
                    })
    
    # 检查查询响应时间
    if 'query_performance' in monitoring_data:
        perf_data = monitoring_data['query_performance']
        if 'simple_query_ms' in perf_data:
            query_time = perf_data['simple_query_ms']
            if query_time > 1000:  # 1秒阈值
                alerts.append({
                    'type': 'slow_database_query',
                    'level': 'warning',
                    'message': f'数据库查询响应时间过慢: {query_time:.1f}ms',
                    'details': perf_data
                })
    
    # 检查数据库大小
    if 'database_size' in monitoring_data:
        size_data = monitoring_data['database_size']
        if 'total_size_mb' in size_data:
            size_mb = size_data['total_size_mb']
            if size_mb > 10000:  # 10GB阈值
                alerts.append({
                    'type': 'large_database_size',
                    'level': 'warning',
                    'message': f'数据库大小较大: {size_mb:.1f}MB',
                    'details': size_data
                })
    
    # 检查慢查询
    if 'slow_queries' in monitoring_data:
        slow_queries = monitoring_data['slow_queries']
        if len(slow_queries) > 0:
            alerts.append({
                'type': 'slow_queries_detected',
                'level': 'warning',
                'message': f'检测到{len(slow_queries)}个慢查询',
                'details': {'slow_query_count': len(slow_queries)}
            })
    
    # 检查数据库锁
    if 'locks' in monitoring_data:
        lock_data = monitoring_data['locks']
        if 'waiting_locks' in lock_data and lock_data['waiting_locks'] > 0:
            alerts.append({
                'type': 'database_locks_detected',
                'level': 'warning',
                'message': f'检测到{lock_data["waiting_locks"]}个等待中的数据库锁',
                'details': lock_data
            })
    
    return alerts


def _parse_size_string(size_str: str) -> float:
    """
    解析大小字符串为MB
    
    Args:
        size_str: 大小字符串（如 "123 MB", "1.5 GB"）
        
    Returns:
        float: 大小（MB）
    """
    try:
        parts = size_str.strip().split()
        if len(parts) >= 2:
            value = float(parts[0])
            unit = parts[1].upper()
            
            if unit == 'KB':
                return value / 1024
            elif unit == 'MB':
                return value
            elif unit == 'GB':
                return value * 1024
            elif unit == 'TB':
                return value * 1024 * 1024
        
        return 0
    except Exception:
        return 0


def get_database_health_summary() -> Dict[str, Any]:
    """
    获取数据库健康摘要
    
    Returns:
        Dict: 健康摘要
    """
    try:
        monitoring_data = monitor_database()
        
        summary = {
            'status': 'healthy',
            'timestamp': monitoring_data.get('timestamp', datetime.now().isoformat()),
            'connection_pool_usage': 0,
            'query_performance_ms': 0,
            'database_size_mb': 0,
            'slow_query_count': 0,
            'active_locks': 0
        }
        
        # 连接池使用率
        if 'connection_pool' in monitoring_data:
            pool_data = monitoring_data['connection_pool']
            if 'checked_out' in pool_data and 'size' in pool_data and pool_data['size'] > 0:
                summary['connection_pool_usage'] = pool_data['checked_out'] / pool_data['size']
        
        # 查询性能
        if 'query_performance' in monitoring_data:
            perf_data = monitoring_data['query_performance']
            summary['query_performance_ms'] = perf_data.get('simple_query_ms', 0)
        
        # 数据库大小
        if 'database_size' in monitoring_data:
            size_data = monitoring_data['database_size']
            summary['database_size_mb'] = size_data.get('total_size_mb', 0)
        
        # 慢查询数量
        if 'slow_queries' in monitoring_data:
            summary['slow_query_count'] = len(monitoring_data['slow_queries'])
        
        # 活跃锁数量
        if 'locks' in monitoring_data:
            lock_data = monitoring_data['locks']
            summary['active_locks'] = lock_data.get('waiting_locks', 0)
        
        # 确定整体状态
        if (summary['connection_pool_usage'] > 0.9 or 
            summary['query_performance_ms'] > 1000 or 
            summary['slow_query_count'] > 5 or 
            summary['active_locks'] > 0):
            summary['status'] = 'warning'
        
        return summary
        
    except Exception as e:
        logger.error(f"获取数据库健康摘要失败: {str(e)}")
        return {
            'status': 'error',
            'timestamp': datetime.now().isoformat(),
            'error': str(e)
        }