# -*- coding: utf-8 -*-
"""
优化任务清理模块
实现过期优化任务的清理功能
"""

import logging
import os
from datetime import datetime, timedelta
from typing import Dict, Any

from app.celery_app import celery_app
from app.models import db, OptimizationTask
from .base import safe_delete_file

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, queue='cleanup')
def cleanup_expired_optimization_tasks_task(self, max_age_days: int = 30) -> Dict[str, Any]:
    """
    清理过期的优化任务
    
    Args:
        max_age_days: 任务最大保留天数
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理过期优化任务，保留时间: {max_age_days} 天")
        
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        
        # 查找过期的已完成或失败的任务
        expired_tasks = OptimizationTask.query.filter(
            OptimizationTask.created_at < cutoff_date,
            OptimizationTask.status.in_(['completed', 'failed', 'cancelled'])
        ).all()
        
        cleanup_result = {
            'max_age_days': max_age_days,
            'cutoff_date': cutoff_date.isoformat(),
            'tasks_found': len(expired_tasks),
            'tasks_deleted': 0,
            'files_deleted': 0,
            'errors': []
        }
        
        for task in expired_tasks:
            try:
                # 删除相关文件
                if task.result and 'output_files' in task.result:
                    for file_path in task.result['output_files']:
                        if safe_delete_file(file_path):
                            cleanup_result['files_deleted'] += 1
                
                # 删除任务记录
                db.session.delete(task)
                cleanup_result['tasks_deleted'] += 1
                
                logger.debug(f"删除过期优化任务: {task.id}")
                
            except Exception as e:
                error_msg = f"删除优化任务 {task.id} 失败: {str(e)}"
                logger.error(error_msg)
                cleanup_result['errors'].append(error_msg)
        
        # 提交数据库更改
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            error_msg = f"提交数据库更改失败: {str(e)}"
            logger.error(error_msg)
            cleanup_result['errors'].append(error_msg)
        
        cleanup_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(
            f"优化任务清理完成，删除 {cleanup_result['tasks_deleted']} 个任务，"
            f"{cleanup_result['files_deleted']} 个文件"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"优化任务清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_failed_optimization_tasks_task(self, max_age_hours: int = 24) -> Dict[str, Any]:
    """
    清理失败的优化任务
    
    Args:
        max_age_hours: 失败任务最大保留时间（小时）
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理失败的优化任务，保留时间: {max_age_hours} 小时")
        
        cutoff_date = datetime.now() - timedelta(hours=max_age_hours)
        
        # 查找过期的失败任务
        failed_tasks = OptimizationTask.query.filter(
            OptimizationTask.created_at < cutoff_date,
            OptimizationTask.status == 'failed'
        ).all()
        
        cleanup_result = {
            'max_age_hours': max_age_hours,
            'cutoff_date': cutoff_date.isoformat(),
            'tasks_found': len(failed_tasks),
            'tasks_deleted': 0,
            'files_deleted': 0,
            'errors': []
        }
        
        for task in failed_tasks:
            try:
                # 删除相关文件
                if task.result and 'output_files' in task.result:
                    for file_path in task.result['output_files']:
                        if safe_delete_file(file_path):
                            cleanup_result['files_deleted'] += 1
                
                # 删除任务记录
                db.session.delete(task)
                cleanup_result['tasks_deleted'] += 1
                
                logger.debug(f"删除失败优化任务: {task.id}")
                
            except Exception as e:
                error_msg = f"删除失败任务 {task.id} 失败: {str(e)}"
                logger.error(error_msg)
                cleanup_result['errors'].append(error_msg)
        
        # 提交数据库更改
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            error_msg = f"提交数据库更改失败: {str(e)}"
            logger.error(error_msg)
            cleanup_result['errors'].append(error_msg)
        
        cleanup_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(
            f"失败任务清理完成，删除 {cleanup_result['tasks_deleted']} 个任务，"
            f"{cleanup_result['files_deleted']} 个文件"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"失败任务清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_orphaned_task_files_task(self) -> Dict[str, Any]:
    """
    清理孤立的任务文件（没有对应数据库记录的文件）
    
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info("开始清理孤立的任务文件")
        
        from app.config import Config
        
        task_output_dir = os.path.join(Config.BASE_DIR, 'outputs', 'optimization')
        if not os.path.exists(task_output_dir):
            return {
                'files_deleted': 0,
                'message': '任务输出目录不存在'
            }
        
        cleanup_result = {
            'files_deleted': 0,
            'space_freed_mb': 0,
            'errors': []
        }
        
        # 获取所有有效的任务ID
        valid_task_ids = set(
            str(task.id) for task in OptimizationTask.query.with_entities(OptimizationTask.id).all()
        )
        
        # 扫描输出目录
        for filename in os.listdir(task_output_dir):
            file_path = os.path.join(task_output_dir, filename)
            
            if not os.path.isfile(file_path):
                continue
            
            # 检查文件名是否包含有效的任务ID
            task_id_found = False
            for task_id in valid_task_ids:
                if task_id in filename:
                    task_id_found = True
                    break
            
            if not task_id_found:
                try:
                    file_size = os.path.getsize(file_path)
                    if safe_delete_file(file_path):
                        cleanup_result['files_deleted'] += 1
                        cleanup_result['space_freed_mb'] += file_size / (1024 * 1024)
                        logger.debug(f"删除孤立文件: {file_path}")
                        
                except Exception as e:
                    error_msg = f"删除孤立文件 {file_path} 失败: {str(e)}"
                    logger.error(error_msg)
                    cleanup_result['errors'].append(error_msg)
        
        cleanup_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(
            f"孤立文件清理完成，删除 {cleanup_result['files_deleted']} 个文件，"
            f"释放 {cleanup_result['space_freed_mb']:.2f} MB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"孤立文件清理失败: {str(e)}")
        raise