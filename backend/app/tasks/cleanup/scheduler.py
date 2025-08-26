# -*- coding: utf-8 -*-
"""
清理任务调度器
实现定期清理任务的调度和协调
"""

import logging
import traceback
from datetime import datetime, timedelta
from typing import Dict, Any

from app.celery_app import periodic_task

logger = logging.getLogger(__name__)


@periodic_task(
    run_every=timedelta(hours=6),  # 每6小时运行一次
    queue='cleanup'
)
def scheduled_cleanup_task() -> Dict[str, Any]:
    """
    定期清理任务调度器
    
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info("开始执行定期清理任务")
        
        cleanup_results = {
            'started_at': datetime.now().isoformat(),
            'tasks': []
        }
        
        # 导入清理任务（延迟导入避免循环依赖）
        from .temp_files import cleanup_temporary_files_task
        from .optimization_tasks import cleanup_expired_optimization_tasks_task
        from .file_records import cleanup_expired_file_records_task
        from .export_records import cleanup_expired_export_records_task
        from .notifications import cleanup_expired_notifications_task
        from .logs import cleanup_expired_logs_task
        
        # 清理临时文件
        temp_cleanup = cleanup_temporary_files_task.apply().get()
        cleanup_results['tasks'].append({
            'name': 'temporary_files',
            'result': temp_cleanup
        })
        
        # 清理过期的优化任务
        task_cleanup = cleanup_expired_optimization_tasks_task.apply().get()
        cleanup_results['tasks'].append({
            'name': 'expired_optimization_tasks',
            'result': task_cleanup
        })
        
        # 清理过期的文件记录
        file_cleanup = cleanup_expired_file_records_task.apply().get()
        cleanup_results['tasks'].append({
            'name': 'expired_file_records',
            'result': file_cleanup
        })
        
        # 清理过期的导出记录
        export_cleanup = cleanup_expired_export_records_task.apply().get()
        cleanup_results['tasks'].append({
            'name': 'expired_export_records',
            'result': export_cleanup
        })
        
        # 清理过期的通知记录
        notification_cleanup = cleanup_expired_notifications_task.apply().get()
        cleanup_results['tasks'].append({
            'name': 'expired_notifications',
            'result': notification_cleanup
        })
        
        # 清理过期的日志记录
        log_cleanup = cleanup_expired_logs_task.apply().get()
        cleanup_results['tasks'].append({
            'name': 'expired_logs',
            'result': log_cleanup
        })
        
        cleanup_results['completed_at'] = datetime.now().isoformat()
        cleanup_results['total_tasks'] = len(cleanup_results['tasks'])
        
        # 统计总体清理结果
        total_files_deleted = sum(
            task['result'].get('files_deleted', 0) + 
            task['result'].get('tasks_deleted', 0) + 
            task['result'].get('records_deleted', 0)
            for task in cleanup_results['tasks']
        )
        
        total_space_freed = sum(
            task['result'].get('space_freed_mb', 0)
            for task in cleanup_results['tasks']
        )
        
        cleanup_results['summary'] = {
            'total_items_deleted': total_files_deleted,
            'total_space_freed_mb': total_space_freed
        }
        
        logger.info(
            f"定期清理任务完成，执行了 {cleanup_results['total_tasks']} 个清理任务，"
            f"删除 {total_files_deleted} 个项目，释放 {total_space_freed:.2f} MB 空间"
        )
        
        return cleanup_results
        
    except Exception as e:
        logger.error(f"定期清理任务失败: {str(e)}")
        logger.error(f"错误堆栈: {traceback.format_exc()}")
        raise