# -*- coding: utf-8 -*-
"""
Celery应用实例
创建和配置Celery应用
"""

import os
from celery import Celery
from flask import Flask

from app.celery_config import get_celery_config


def create_celery_app(app: Flask = None) -> Celery:
    """
    创建Celery应用实例
    
    Args:
        app: Flask应用实例
        
    Returns:
        Celery应用实例
    """
    # 创建Celery实例
    celery = Celery(
        app.import_name if app else 'flask-steel-optimizer',
        backend=None,
        broker=None
    )
    
    # 获取配置类
    config_class = get_celery_config()
    
    # 应用配置
    celery.config_from_object(config_class)
    
    # 如果提供了Flask应用，则进行集成配置
    if app:
        # 更新Celery配置以使用Flask配置
        update_celery_config(celery, app)
        
        # 设置任务上下文
        setup_task_context(celery, app)
    
    return celery


def update_celery_config(celery: Celery, app: Flask):
    """
    使用Flask配置更新Celery配置
    
    Args:
        celery: Celery应用实例
        app: Flask应用实例
    """
    # 从Flask配置中获取Celery相关配置
    celery_config = {}
    
    # Broker配置
    if 'CELERY_BROKER_URL' in app.config:
        celery_config['broker_url'] = app.config['CELERY_BROKER_URL']
    
    # Result Backend配置
    if 'CELERY_RESULT_BACKEND' in app.config:
        celery_config['result_backend'] = app.config['CELERY_RESULT_BACKEND']
    
    # 其他Celery配置
    for key, value in app.config.items():
        if key.startswith('CELERY_'):
            # 将CELERY_前缀的配置转换为Celery配置格式
            celery_key = key[7:].lower()  # 移除CELERY_前缀并转为小写
            celery_config[celery_key] = value
    
    # 应用配置
    if celery_config:
        celery.config_from_object(celery_config)


def setup_task_context(celery: Celery, app: Flask):
    """
    设置任务上下文，使任务能够访问Flask应用上下文
    
    Args:
        celery: Celery应用实例
        app: Flask应用实例
    """
    class ContextTask(celery.Task):
        """带有Flask应用上下文的任务基类"""
        
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    
    celery.Task = ContextTask


def init_celery(app: Flask) -> Celery:
    """
    初始化Celery与Flask应用的集成
    
    Args:
        app: Flask应用实例
        
    Returns:
        Celery应用实例
    """
    # 创建Celery应用
    celery = create_celery_app(app)
    
    # 注册任务模块
    register_task_modules(celery)
    
    # 设置错误处理
    setup_error_handlers(celery)
    
    # 设置信号处理
    setup_signal_handlers(celery, app)
    
    return celery


def register_task_modules(celery: Celery):
    """
    注册任务模块
    
    Args:
        celery: Celery应用实例
    """
    # 自动发现任务模块
    celery.autodiscover_tasks([
        'app.tasks.optimization',
        'app.tasks.file',
        'app.tasks.export',
        'app.tasks.notification',
        'app.tasks.cleanup',
        'app.tasks.monitoring',
        'app.tasks.report'
    ])


def setup_error_handlers(celery: Celery):
    """
    设置错误处理器
    
    Args:
        celery: Celery应用实例
    """
    @celery.task(bind=True)
    def error_handler(self, uuid):
        """任务错误处理器"""
        result = self.AsyncResult(uuid)
        print(f'Task {uuid} raised exception: {result.result!r}\n{result.traceback!r}')


def setup_signal_handlers(celery: Celery, app: Flask):
    """
    设置信号处理器
    
    Args:
        celery: Celery应用实例
        app: Flask应用实例
    """
    from celery.signals import (
        task_prerun, task_postrun, task_failure, task_success,
        worker_ready, worker_shutdown
    )
    
    @task_prerun.connect
    def task_prerun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, **kwds):
        """任务开始前的处理"""
        with app.app_context():
            app.logger.info(f'Task {task.name}[{task_id}] started')
    
    @task_postrun.connect
    def task_postrun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, retval=None, state=None, **kwds):
        """任务完成后的处理"""
        with app.app_context():
            app.logger.info(f'Task {task.name}[{task_id}] finished with state: {state}')
    
    @task_success.connect
    def task_success_handler(sender=None, result=None, **kwds):
        """任务成功的处理"""
        with app.app_context():
            app.logger.info(f'Task {sender.name} succeeded')
    
    @task_failure.connect
    def task_failure_handler(sender=None, task_id=None, exception=None, traceback=None, einfo=None, **kwds):
        """任务失败的处理"""
        with app.app_context():
            app.logger.error(f'Task {sender.name}[{task_id}] failed: {exception}')
            app.logger.error(f'Traceback: {traceback}')
    
    @worker_ready.connect
    def worker_ready_handler(sender=None, **kwds):
        """Worker就绪的处理"""
        with app.app_context():
            app.logger.info(f'Worker {sender.hostname} is ready')
    
    @worker_shutdown.connect
    def worker_shutdown_handler(sender=None, **kwds):
        """Worker关闭的处理"""
        with app.app_context():
            app.logger.info(f'Worker {sender.hostname} is shutting down')


# ========== 工具函数 ==========

def get_celery_app() -> Celery:
    """
    获取当前的Celery应用实例
    
    Returns:
        Celery应用实例
    """
    # 这里可以实现单例模式或从应用上下文获取
    return create_celery_app()


def is_celery_available() -> bool:
    """
    检查Celery是否可用
    
    Returns:
        bool: Celery是否可用
    """
    try:
        celery = get_celery_app()
        # 尝试连接broker
        celery.control.inspect().stats()
        return True
    except Exception:
        return False


def get_celery_status() -> dict:
    """
    获取Celery状态信息
    
    Returns:
        dict: Celery状态信息
    """
    try:
        celery = get_celery_app()
        inspect = celery.control.inspect()
        
        return {
            'available': True,
            'active_tasks': inspect.active(),
            'scheduled_tasks': inspect.scheduled(),
            'reserved_tasks': inspect.reserved(),
            'stats': inspect.stats(),
            'registered_tasks': list(celery.tasks.keys())
        }
    except Exception as e:
        return {
            'available': False,
            'error': str(e)
        }


def restart_celery_workers():
    """
    重启Celery Workers
    """
    try:
        celery = get_celery_app()
        celery.control.broadcast('pool_restart', arguments={'reload': True})
        return True
    except Exception:
        return False


def purge_celery_queue(queue_name: str = None):
    """
    清空Celery队列
    
    Args:
        queue_name: 队列名称，如果为None则清空所有队列
    """
    try:
        celery = get_celery_app()
        if queue_name:
            celery.control.purge()
        else:
            celery.control.purge()
        return True
    except Exception:
        return False


# ========== 任务装饰器 ==========

def task_with_retry(bind=True, autoretry_for=(Exception,), retry_kwargs=None, **kwargs):
    """
    带重试功能的任务装饰器
    
    Args:
        bind: 是否绑定任务实例
        autoretry_for: 自动重试的异常类型
        retry_kwargs: 重试参数
        **kwargs: 其他任务参数
    """
    if retry_kwargs is None:
        retry_kwargs = {'max_retries': 3, 'countdown': 60}
    
    def decorator(func):
        celery = get_celery_app()
        return celery.task(
            bind=bind,
            autoretry_for=autoretry_for,
            retry_kwargs=retry_kwargs,
            **kwargs
        )(func)
    
    return decorator


def periodic_task(schedule, **kwargs):
    """
    定期任务装饰器
    
    Args:
        schedule: 调度时间
        **kwargs: 其他任务参数
    """
    def decorator(func):
        celery = get_celery_app()
        return celery.task(**kwargs)(func)
    
    return decorator


# 创建默认的Celery应用实例
celery_app = create_celery_app()