# -*- coding: utf-8 -*-
"""
异步任务模块
使用Celery实现异步任务处理
"""

from .optimization import *
from .file import *
from .export import *
from .notification import *
from .cleanup import *
from .monitoring import *
from .report import *

__all__ = [
    # 优化任务
    'optimize_steel_task',
    'batch_optimize_task',
    'cancel_optimization_task',
    
    # 文件处理任务
    'process_file_upload_task',
    'import_data_task',
    'validate_file_task',
    'convert_file_format_task',
    
    # 导出任务
    'export_optimization_report_task',
    'export_inventory_report_task',
    'export_statistical_report_task',
    'batch_export_task',
    
    # 通知任务
    'send_notification_task',
    'send_email_task',
    'send_sms_task',
    'broadcast_message_task',
    
    # 清理任务
    'cleanup_expired_results_task',
    'cleanup_temp_files_task',
    'cleanup_old_exports_task',
    'cleanup_logs_task',
    
    # 监控任务
    'system_health_check_task',
    'database_health_check_task',
    'performance_monitor_task',
    'resource_monitor_task',
    
    # 报告任务
    'generate_daily_report_task',
    'generate_weekly_report_task',
    'generate_monthly_report_task',
    'generate_custom_report_task'
]