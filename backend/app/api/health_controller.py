# -*- coding: utf-8 -*-
"""
健康检查控制器
提供系统状态监控和健康检查的RESTful接口
"""

import logging
import time
import psutil
import platform
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, current_app
from marshmallow import Schema, fields, ValidationError, validate
from typing import Dict, Any, Optional

from app.utils.response import success_response, error_response
from app.utils.auth import require_auth, get_current_user
from app.utils.cache import cache_key, get_cache_stats
from app import db

logger = logging.getLogger(__name__)

# 创建蓝图
health_bp = Blueprint('health', __name__)

# 系统启动时间
START_TIME = datetime.now()


# ========== 请求数据验证模式 ==========

class HealthCheckSchema(Schema):
    """健康检查参数模式"""
    include_details = fields.Bool(load_default=False)
    include_metrics = fields.Bool(load_default=False)
    include_dependencies = fields.Bool(load_default=False)
    timeout = fields.Int(load_default=30, validate=validate.Range(min=1, max=300))


class MetricsQuerySchema(Schema):
    """指标查询参数模式"""
    metric_type = fields.Str(allow_none=True, validate=validate.OneOf(['system', 'application', 'database', 'cache']))
    time_range = fields.Str(load_default='1h', validate=validate.OneOf(['5m', '15m', '1h', '6h', '24h', '7d']))
    include_history = fields.Bool(load_default=False)


# ========== 基础健康检查路由 ==========

@health_bp.route('/', methods=['GET'])
def health_check():
    """基础健康检查"""
    try:
        # 验证查询参数
        schema = HealthCheckSchema()
        try:
            params = schema.load(request.args)
        except ValidationError as e:
            return error_response('查询参数验证失败', details=e.messages), 400
        
        # 基础健康状态
        health_status = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'uptime': str(datetime.now() - START_TIME),
            'version': current_app.config.get('VERSION', '1.0.0'),
            'environment': current_app.config.get('ENV', 'development')
        }
        
        # 检查数据库连接
        try:
            db.session.execute('SELECT 1')
            health_status['database'] = 'healthy'
        except Exception as e:
            health_status['database'] = 'unhealthy'
            health_status['status'] = 'degraded'
            logger.warning(f"数据库健康检查失败: {str(e)}")
        
        # 包含详细信息
        if params['include_details']:
            health_status['details'] = _get_health_details()
        
        # 包含系统指标
        if params['include_metrics']:
            health_status['metrics'] = _get_system_metrics()
        
        # 包含依赖检查
        if params['include_dependencies']:
            health_status['dependencies'] = _check_dependencies(params['timeout'])
        
        return success_response(
            '健康检查完成',
            data=health_status
        )
        
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}")
        return error_response('健康检查失败', details=str(e)), 500


@health_bp.route('/liveness', methods=['GET'])
def liveness_probe():
    """存活性探针"""
    try:
        # 简单的存活性检查
        return jsonify({
            'status': 'alive',
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"存活性检查失败: {str(e)}")
        return jsonify({
            'status': 'dead',
            'timestamp': datetime.now().isoformat(),
            'error': str(e)
        }), 500


@health_bp.route('/readiness', methods=['GET'])
def readiness_probe():
    """就绪性探针"""
    try:
        # 检查关键依赖
        checks = {
            'database': False,
            'cache': False
        }
        
        # 数据库检查
        try:
            db.session.execute('SELECT 1')
            checks['database'] = True
        except Exception as e:
            logger.warning(f"数据库就绪检查失败: {str(e)}")
        
        # 缓存检查（如果配置了Redis）
        try:
            from app.utils.cache import redis_client
            if redis_client:
                redis_client.ping()
                checks['cache'] = True
            else:
                checks['cache'] = True  # 如果没有配置Redis，认为正常
        except Exception as e:
            logger.warning(f"缓存就绪检查失败: {str(e)}")
        
        # 判断整体就绪状态
        is_ready = all(checks.values())
        
        response_data = {
            'status': 'ready' if is_ready else 'not_ready',
            'timestamp': datetime.now().isoformat(),
            'checks': checks
        }
        
        status_code = 200 if is_ready else 503
        return jsonify(response_data), status_code
        
    except Exception as e:
        logger.error(f"就绪性检查失败: {str(e)}")
        return jsonify({
            'status': 'not_ready',
            'timestamp': datetime.now().isoformat(),
            'error': str(e)
        }), 503


# ========== 系统指标路由 ==========

@health_bp.route('/metrics', methods=['GET'])
@require_auth
def get_metrics():
    """获取系统指标"""
    try:
        # 验证查询参数
        schema = MetricsQuerySchema()
        try:
            params = schema.load(request.args)
        except ValidationError as e:
            return error_response('查询参数验证失败', details=e.messages), 400
        
        metrics = {}
        metric_type = params.get('metric_type')
        
        # 系统指标
        if not metric_type or metric_type == 'system':
            metrics['system'] = _get_system_metrics()
        
        # 应用指标
        if not metric_type or metric_type == 'application':
            metrics['application'] = _get_application_metrics()
        
        # 数据库指标
        if not metric_type or metric_type == 'database':
            metrics['database'] = _get_database_metrics()
        
        # 缓存指标
        if not metric_type or metric_type == 'cache':
            metrics['cache'] = _get_cache_metrics()
        
        # 包含历史数据
        if params['include_history']:
            metrics['history'] = _get_metrics_history(params['time_range'])
        
        return success_response(
            '获取系统指标成功',
            data={
                'timestamp': datetime.now().isoformat(),
                'time_range': params['time_range'],
                'metrics': metrics
            }
        )
        
    except Exception as e:
        logger.error(f"获取系统指标失败: {str(e)}")
        return error_response('获取系统指标失败', details=str(e)), 500


@health_bp.route('/metrics/system', methods=['GET'])
@require_auth
def get_system_metrics():
    """获取系统资源指标"""
    try:
        metrics = _get_system_metrics()
        
        return success_response(
            '获取系统指标成功',
            data={
                'timestamp': datetime.now().isoformat(),
                'metrics': metrics
            }
        )
        
    except Exception as e:
        logger.error(f"获取系统指标失败: {str(e)}")
        return error_response('获取系统指标失败', details=str(e)), 500


@health_bp.route('/metrics/application', methods=['GET'])
@require_auth
def get_application_metrics():
    """获取应用指标"""
    try:
        metrics = _get_application_metrics()
        
        return success_response(
            '获取应用指标成功',
            data={
                'timestamp': datetime.now().isoformat(),
                'metrics': metrics
            }
        )
        
    except Exception as e:
        logger.error(f"获取应用指标失败: {str(e)}")
        return error_response('获取应用指标失败', details=str(e)), 500


# ========== 状态信息路由 ==========

@health_bp.route('/status', methods=['GET'])
@require_auth
def get_system_status():
    """获取系统状态信息"""
    try:
        status = {
            'timestamp': datetime.now().isoformat(),
            'uptime': str(datetime.now() - START_TIME),
            'version': current_app.config.get('VERSION', '1.0.0'),
            'environment': current_app.config.get('ENV', 'development'),
            'debug_mode': current_app.debug,
            'system_info': _get_system_info(),
            'application_info': _get_application_info(),
            'database_info': _get_database_info(),
            'cache_info': _get_cache_info()
        }
        
        return success_response(
            '获取系统状态成功',
            data=status
        )
        
    except Exception as e:
        logger.error(f"获取系统状态失败: {str(e)}")
        return error_response('获取系统状态失败', details=str(e)), 500


@health_bp.route('/info', methods=['GET'])
def get_application_info():
    """获取应用信息（公开接口）"""
    try:
        info = {
            'name': 'Flask Steel Optimizer',
            'version': current_app.config.get('VERSION', '1.0.0'),
            'description': '钢材优化系统',
            'environment': current_app.config.get('ENV', 'development'),
            'build_time': current_app.config.get('BUILD_TIME'),
            'git_commit': current_app.config.get('GIT_COMMIT'),
            'python_version': platform.python_version(),
            'flask_version': current_app.config.get('FLASK_VERSION')
        }
        
        return success_response(
            '获取应用信息成功',
            data=info
        )
        
    except Exception as e:
        logger.error(f"获取应用信息失败: {str(e)}")
        return error_response('获取应用信息失败', details=str(e)), 500


# ========== 内部辅助函数 ==========

def _get_health_details() -> Dict[str, Any]:
    """获取健康检查详细信息"""
    try:
        return {
            'start_time': START_TIME.isoformat(),
            'current_time': datetime.now().isoformat(),
            'process_id': psutil.Process().pid,
            'memory_usage': psutil.Process().memory_info()._asdict(),
            'cpu_percent': psutil.Process().cpu_percent(),
            'thread_count': psutil.Process().num_threads(),
            'open_files': len(psutil.Process().open_files()),
            'connections': len(psutil.Process().connections())
        }
    except Exception as e:
        logger.warning(f"获取健康详情失败: {str(e)}")
        return {}


def _get_system_metrics() -> Dict[str, Any]:
    """获取系统指标"""
    try:
        return {
            'cpu': {
                'usage_percent': psutil.cpu_percent(interval=1),
                'count': psutil.cpu_count(),
                'load_average': psutil.getloadavg() if hasattr(psutil, 'getloadavg') else None
            },
            'memory': {
                'total': psutil.virtual_memory().total,
                'available': psutil.virtual_memory().available,
                'used': psutil.virtual_memory().used,
                'usage_percent': psutil.virtual_memory().percent
            },
            'disk': {
                'total': psutil.disk_usage('/').total,
                'used': psutil.disk_usage('/').used,
                'free': psutil.disk_usage('/').free,
                'usage_percent': psutil.disk_usage('/').percent
            },
            'network': {
                'bytes_sent': psutil.net_io_counters().bytes_sent,
                'bytes_recv': psutil.net_io_counters().bytes_recv,
                'packets_sent': psutil.net_io_counters().packets_sent,
                'packets_recv': psutil.net_io_counters().packets_recv
            }
        }
    except Exception as e:
        logger.warning(f"获取系统指标失败: {str(e)}")
        return {}


def _get_application_metrics() -> Dict[str, Any]:
    """获取应用指标"""
    try:
        process = psutil.Process()
        return {
            'uptime_seconds': (datetime.now() - START_TIME).total_seconds(),
            'memory_usage': {
                'rss': process.memory_info().rss,
                'vms': process.memory_info().vms,
                'percent': process.memory_percent()
            },
            'cpu_usage': {
                'percent': process.cpu_percent(),
                'times': process.cpu_times()._asdict()
            },
            'threads': process.num_threads(),
            'file_descriptors': len(process.open_files()),
            'connections': len(process.connections()),
            'status': process.status()
        }
    except Exception as e:
        logger.warning(f"获取应用指标失败: {str(e)}")
        return {}


def _get_database_metrics() -> Dict[str, Any]:
    """获取数据库指标"""
    try:
        # 执行数据库查询获取指标
        start_time = time.time()
        db.session.execute('SELECT 1')
        query_time = time.time() - start_time
        
        # 获取连接池信息
        pool = db.engine.pool
        
        return {
            'connection_status': 'healthy',
            'query_response_time': query_time,
            'pool_size': pool.size(),
            'checked_in': pool.checkedin(),
            'checked_out': pool.checkedout(),
            'overflow': pool.overflow(),
            'invalid': pool.invalid()
        }
    except Exception as e:
        logger.warning(f"获取数据库指标失败: {str(e)}")
        return {
            'connection_status': 'unhealthy',
            'error': str(e)
        }


def _get_cache_metrics() -> Dict[str, Any]:
    """获取缓存指标"""
    try:
        # 获取缓存统计信息
        cache_stats = get_cache_stats()
        
        return {
            'status': 'healthy',
            'stats': cache_stats
        }
    except Exception as e:
        logger.warning(f"获取缓存指标失败: {str(e)}")
        return {
            'status': 'unhealthy',
            'error': str(e)
        }


def _check_dependencies(timeout: int) -> Dict[str, Any]:
    """检查外部依赖"""
    dependencies = {}
    
    # 数据库依赖检查
    try:
        start_time = time.time()
        db.session.execute('SELECT 1')
        response_time = time.time() - start_time
        
        dependencies['database'] = {
            'status': 'healthy',
            'response_time': response_time
        }
    except Exception as e:
        dependencies['database'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
    
    # 缓存依赖检查
    try:
        from app.utils.cache import redis_client
        if redis_client:
            start_time = time.time()
            redis_client.ping()
            response_time = time.time() - start_time
            
            dependencies['cache'] = {
                'status': 'healthy',
                'response_time': response_time
            }
        else:
            dependencies['cache'] = {
                'status': 'not_configured'
            }
    except Exception as e:
        dependencies['cache'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
    
    return dependencies


def _get_system_info() -> Dict[str, Any]:
    """获取系统信息"""
    try:
        return {
            'platform': platform.platform(),
            'system': platform.system(),
            'release': platform.release(),
            'version': platform.version(),
            'machine': platform.machine(),
            'processor': platform.processor(),
            'python_version': platform.python_version(),
            'hostname': platform.node()
        }
    except Exception as e:
        logger.warning(f"获取系统信息失败: {str(e)}")
        return {}


def _get_application_info() -> Dict[str, Any]:
    """获取应用信息"""
    try:
        return {
            'name': 'Flask Steel Optimizer',
            'version': current_app.config.get('VERSION', '1.0.0'),
            'environment': current_app.config.get('ENV', 'development'),
            'debug_mode': current_app.debug,
            'testing': current_app.testing,
            'config_name': current_app.config.get('CONFIG_NAME'),
            'secret_key_set': bool(current_app.secret_key),
            'blueprints': list(current_app.blueprints.keys())
        }
    except Exception as e:
        logger.warning(f"获取应用信息失败: {str(e)}")
        return {}


def _get_database_info() -> Dict[str, Any]:
    """获取数据库信息"""
    try:
        return {
            'url': str(db.engine.url).replace(db.engine.url.password or '', '***'),
            'driver': db.engine.driver,
            'dialect': db.engine.dialect.name,
            'pool_size': db.engine.pool.size(),
            'max_overflow': db.engine.pool._max_overflow,
            'timeout': db.engine.pool._timeout
        }
    except Exception as e:
        logger.warning(f"获取数据库信息失败: {str(e)}")
        return {}


def _get_cache_info() -> Dict[str, Any]:
    """获取缓存信息"""
    try:
        from app.utils.cache import redis_client
        if redis_client:
            info = redis_client.info()
            return {
                'type': 'redis',
                'version': info.get('redis_version'),
                'mode': info.get('redis_mode'),
                'connected_clients': info.get('connected_clients'),
                'used_memory': info.get('used_memory'),
                'used_memory_human': info.get('used_memory_human')
            }
        else:
            return {
                'type': 'memory',
                'status': 'not_configured'
            }
    except Exception as e:
        logger.warning(f"获取缓存信息失败: {str(e)}")
        return {}


def _get_metrics_history(time_range: str) -> Dict[str, Any]:
    """获取指标历史数据"""
    # 这里可以实现从时序数据库或日志中获取历史指标
    # 目前返回空数据
    return {
        'time_range': time_range,
        'data_points': [],
        'note': '历史数据功能待实现'
    }


# ========== 错误处理 ==========

@health_bp.errorhandler(ValidationError)
def handle_validation_error(e):
    """处理数据验证错误"""
    return error_response('数据验证失败', details=e.messages), 400


@health_bp.errorhandler(500)
def handle_internal_error(e):
    """处理500错误"""
    logger.error(f"内部服务器错误: {str(e)}")
    return error_response('内部服务器错误'), 500