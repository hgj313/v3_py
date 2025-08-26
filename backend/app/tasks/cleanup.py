# -*- coding: utf-8 -*-
"""
清理任务模块 - 重构版本
使用模块化结构组织各种清理功能
"""

# 导入所有清理任务
from .cleanup import (
    # 调度器
    scheduled_cleanup_task,
    
    # 临时文件清理
    cleanup_temporary_files_task,
    cleanup_upload_files_task,
    cleanup_cache_files_task,
    
    # 优化任务清理
    cleanup_expired_optimization_tasks_task,
    cleanup_failed_optimization_tasks_task,
    cleanup_orphaned_task_files_task,
    
    # 文件记录清理
    cleanup_expired_file_records_task,
    cleanup_failed_file_records_task,
    cleanup_orphaned_files_task,
    
    # 导出记录清理
    cleanup_expired_export_records_task,
    cleanup_failed_export_records_task,
    cleanup_export_files_by_type_task,
    
    # 通知记录清理
    cleanup_expired_notification_records_task,
    cleanup_read_notification_records_task,
    cleanup_notification_records_by_type_task,
    cleanup_notification_records_by_priority_task,
    
    # 日志清理
    cleanup_expired_log_records_task,
    cleanup_log_files_by_level_task,
    cleanup_large_log_files_task,
    rotate_log_files_task,
    
    # 磁盘空间管理
    monitor_disk_space_task,
    emergency_disk_cleanup_task,
    cleanup_disk_space_by_threshold_task,
    analyze_disk_usage_task
)

# 保持向后兼容性的别名
__all__ = [
    'scheduled_cleanup_task',
    'cleanup_temporary_files_task',
    'cleanup_upload_files_task', 
    'cleanup_cache_files_task',
    'cleanup_expired_optimization_tasks_task',
    'cleanup_failed_optimization_tasks_task',
    'cleanup_orphaned_task_files_task',
    'cleanup_expired_file_records_task',
    'cleanup_failed_file_records_task',
    'cleanup_orphaned_files_task',
    'cleanup_expired_export_records_task',
    'cleanup_failed_export_records_task',
    'cleanup_export_files_by_type_task',
    'cleanup_expired_notification_records_task',
    'cleanup_read_notification_records_task',
    'cleanup_notification_records_by_type_task',
    'cleanup_notification_records_by_priority_task',
    'cleanup_expired_log_records_task',
    'cleanup_log_files_by_level_task',
    'cleanup_large_log_files_task',
    'rotate_log_files_task',
    'monitor_disk_space_task',
    'emergency_disk_cleanup_task',
    'cleanup_disk_space_by_threshold_task',
    'analyze_disk_usage_task'
]