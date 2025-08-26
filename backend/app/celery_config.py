# -*- coding: utf-8 -*-

"""
Celery配置文件
配置异步任务系统
"""

import os
from datetime import timedelta
from kombu import Queue


class CeleryConfig:
    """Celery配置类"""
    
    # ========== 基础配置 ==========
    
    # Broker配置（消息代理）
    broker_url = os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    
    # Result Backend配置（结果存储）
    result_backend = os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
    
    # 任务序列化
    task_serializer = 'json'
    result_serializer = 'json'
    accept_content = ['json']
    
    # 时区设置
    timezone = 'Asia/Shanghai'
    enable_utc = True
    
    # ========== 任务配置 ==========
    
    # 任务结果过期时间（秒）
    result_expires = 3600  # 1小时
    
    # 任务超时时间（秒）
    task_soft_time_limit = 300  # 5分钟软限制
    task_time_limit = 600  # 10分钟硬限制
    
    # 任务重试配置
    task_acks_late = True  # 任务完成后才确认
    task_reject_on_worker_lost = True  # Worker丢失时拒绝任务
    
    # 任务路由
    task_routes = {
        'app.tasks.optimization.*': {'queue': 'optimization'},
        'app.tasks.file.*': {'queue': 'file_processing'},
        'app.tasks.export.*': {'queue': 'export'},
        'app.tasks.notification.*': {'queue': 'notification'},
        'app.tasks.cleanup.*': {'queue': 'cleanup'}
    }
    
    # ========== 队列配置 ==========
    
    task_default_queue = 'default'
    task_default_exchange = 'default'
    task_default_exchange_type = 'direct'
    task_default_routing_key = 'default'
    
    # 定义队列
    task_queues = (
        Queue('default', routing_key='default'),
        Queue('optimization', routing_key='optimization'),
        Queue('file_processing', routing_key='file_processing'),
        Queue('export', routing_key='export'),
        Queue('notification', routing_key='notification'),
        Queue('cleanup', routing_key='cleanup'),
    )
    
    # ========== Worker配置 ==========
    
    # Worker并发数
    worker_concurrency = os.environ.get('CELERY_WORKER_CONCURRENCY', 4)
    
    # Worker预取任务数
    worker_prefetch_multiplier = 1
    
    # Worker最大任务数（防止内存泄漏）
    worker_max_tasks_per_child = 1000
    
    # Worker心跳间隔
    worker_heartbeat = 30
    
    # ========== 监控配置 ==========
    
    # 任务发送事件
    task_send_sent_event = True
    
    # Worker发送事件
    worker_send_task_events = True
    
    # 事件监控
    worker_enable_remote_control = True
    
    # ========== 安全配置 ==========
    
    # 禁用pickle序列化（安全考虑）
    task_serializer = 'json'
    result_serializer = 'json'
    accept_content = ['json']
    
    # ========== 日志配置 ==========
    
    # Worker日志格式
    worker_log_format = '[%(asctime)s: %(levelname)s/%(processName)s] %(message)s'
    worker_task_log_format = '[%(asctime)s: %(levelname)s/%(processName)s][%(task_name)s(%(task_id)s)] %(message)s'
    
    # ========== 定时任务配置 ==========
    
    beat_schedule = {
        # 清理过期任务结果
        'cleanup-expired-results': {
            'task': 'app.tasks.cleanup.cleanup_expired_results',
            'schedule': timedelta(hours=1),  # 每小时执行一次
        },
        # 清理临时文件
        'cleanup-temp-files': {
            'task': 'app.tasks.cleanup.cleanup_temp_files',
            'schedule': timedelta(hours=6),  # 每6小时执行一次
        },
        # 系统健康检查
        'system-health-check': {
            'task': 'app.tasks.monitoring.system_health_check',
            'schedule': timedelta(minutes=5),  # 每5分钟执行一次
        },
        # 数据库连接检查
        'database-health-check': {
            'task': 'app.tasks.monitoring.database_health_check',
            'schedule': timedelta(minutes=1),  # 每分钟执行一次
        },
        # 生成日报
        'generate-daily-report': {
            'task': 'app.tasks.report.generate_daily_report',
            'schedule': timedelta(hours=24),  # 每天执行一次
            'options': {'queue': 'export'}
        }
    }
    
    # Beat调度器时区
    beat_schedule_filename = 'celerybeat-schedule'
    beat_scheduler = 'django_celery_beat.schedulers:DatabaseScheduler'
    
    # ========== 错误处理配置 ==========
    
    # 任务失败重试
    task_annotations = {
        '*': {
            'rate_limit': '100/m',  # 每分钟最多100个任务
            'time_limit': 600,  # 10分钟超时
            'soft_time_limit': 300,  # 5分钟软超时
        },
        'app.tasks.optimization.optimize_steel': {
            'rate_limit': '10/m',  # 优化任务限制更严格
            'time_limit': 1800,  # 30分钟超时
            'soft_time_limit': 1500,  # 25分钟软超时
            'retry_kwargs': {'max_retries': 3, 'countdown': 60}
        },
        'app.tasks.file.process_large_file': {
            'rate_limit': '5/m',  # 大文件处理限制
            'time_limit': 3600,  # 1小时超时
            'soft_time_limit': 3300,  # 55分钟软超时
        }
    }
    
    # ========== 开发环境配置 ==========
    
    # 开发模式下的特殊配置
    if os.environ.get('FLASK_ENV') == 'development':
        # 开发环境使用内存broker（可选）
        # broker_url = 'memory://'
        # result_backend = 'cache+memory://'
        
        # 开发环境日志级别
        worker_log_level = 'DEBUG'
        
        # 开发环境禁用一些定时任务
        beat_schedule = {
            'cleanup-temp-files': {
                'task': 'app.tasks.cleanup.cleanup_temp_files',
                'schedule': timedelta(hours=12),  # 开发环境减少频率
            }
        }
    
    # ========== 生产环境配置 ==========
    
    elif os.environ.get('FLASK_ENV') == 'production':
        # 生产环境日志级别
        worker_log_level = 'INFO'
        
        # 生产环境增加Worker数量
        worker_concurrency = os.environ.get('CELERY_WORKER_CONCURRENCY', 8)
        
        # 生产环境启用更多监控
        worker_send_task_events = True
        task_send_sent_event = True
        
        # 生产环境错误处理
        task_reject_on_worker_lost = True
        task_acks_late = True


# ========== 环境特定配置 ==========

class DevelopmentCeleryConfig(CeleryConfig):
    """开发环境Celery配置"""
    
    # 开发环境可以使用本地Redis
    broker_url = 'redis://localhost:6379/0'
    result_backend = 'redis://localhost:6379/0'
    
    # 开发环境日志
    worker_log_level = 'DEBUG'
    
    # 开发环境减少并发
    worker_concurrency = 2
    
    # 开发环境缩短超时时间
    task_soft_time_limit = 60
    task_time_limit = 120


class ProductionCeleryConfig(CeleryConfig):
    """生产环境Celery配置"""
    
    # 生产环境使用环境变量配置
    broker_url = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
    result_backend = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
    
    # 生产环境日志
    worker_log_level = 'INFO'
    
    # 生产环境增加并发
    worker_concurrency = int(os.environ.get('CELERY_WORKER_CONCURRENCY', 8))
    
    # 生产环境启用监控
    worker_send_task_events = True
    task_send_sent_event = True
    
    # 生产环境安全配置
    task_always_eager = False
    task_eager_propagates = False


class TestingCeleryConfig(CeleryConfig):
    """测试环境Celery配置"""
    
    # 测试环境使用内存broker
    broker_url = 'memory://'
    result_backend = 'cache+memory://'
    
    # 测试环境同步执行任务
    task_always_eager = True
    task_eager_propagates = True
    
    # 测试环境禁用定时任务
    beat_schedule = {}
    
    # 测试环境短超时
    task_soft_time_limit = 10
    task_time_limit = 30


# ========== 配置选择器 ==========

def get_celery_config():
    """根据环境获取Celery配置"""
    env = os.environ.get('FLASK_ENV', 'development')
    
    if env == 'production':
        return ProductionCeleryConfig
    elif env == 'testing':
        return TestingCeleryConfig
    else:
        return DevelopmentCeleryConfig


# 默认配置
celery_config = get_celery_config()