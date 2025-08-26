# -*- coding: utf-8 -*-
"""
临时文件清理模块
实现临时文件和缓存文件的清理功能
"""

import logging
import os
from datetime import datetime, timedelta
from typing import Dict, Any

from app.celery_app import celery_app
from app.config import Config
from .base import cleanup_directory

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, queue='cleanup')
def cleanup_temporary_files_task(self, max_age_hours: int = 24) -> Dict[str, Any]:
    """
    清理临时文件任务
    
    Args:
        max_age_hours: 文件最大保留时间（小时）
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理临时文件，保留时间: {max_age_hours} 小时")
        
        temp_dirs = [
            Config.UPLOAD_FOLDER,
            os.path.join(Config.BASE_DIR, 'temp'),
            os.path.join(Config.BASE_DIR, 'cache'),
            '/tmp'  # 系统临时目录
        ]
        
        cleanup_result = {
            'max_age_hours': max_age_hours,
            'directories_scanned': [],
            'files_deleted': 0,
            'space_freed_mb': 0,
            'errors': []
        }
        
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        
        for temp_dir in temp_dirs:
            if not os.path.exists(temp_dir):
                continue
                
            try:
                dir_result = cleanup_directory(
                    temp_dir, cutoff_time, 
                    patterns=['*.tmp', '*.temp', '*.cache', 'temp_*']
                )
                
                cleanup_result['directories_scanned'].append({
                    'path': temp_dir,
                    'files_deleted': dir_result['files_deleted'],
                    'space_freed_mb': dir_result['space_freed_mb']
                })
                
                cleanup_result['files_deleted'] += dir_result['files_deleted']
                cleanup_result['space_freed_mb'] += dir_result['space_freed_mb']
                cleanup_result['errors'].extend(dir_result['errors'])
                
            except Exception as e:
                error_msg = f"清理目录 {temp_dir} 失败: {str(e)}"
                logger.error(error_msg)
                cleanup_result['errors'].append(error_msg)
        
        cleanup_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(
            f"临时文件清理完成，删除 {cleanup_result['files_deleted']} 个文件，"
            f"释放 {cleanup_result['space_freed_mb']:.2f} MB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"临时文件清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_upload_files_task(self, max_age_days: int = 7) -> Dict[str, Any]:
    """
    清理上传文件任务
    
    Args:
        max_age_days: 文件最大保留天数
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理上传文件，保留时间: {max_age_days} 天")
        
        upload_dir = Config.UPLOAD_FOLDER
        if not os.path.exists(upload_dir):
            return {
                'max_age_days': max_age_days,
                'files_deleted': 0,
                'space_freed_mb': 0,
                'message': '上传目录不存在'
            }
        
        cutoff_time = datetime.now() - timedelta(days=max_age_days)
        
        cleanup_result = cleanup_directory(
            upload_dir, cutoff_time,
            patterns=['*.xlsx', '*.xls', '*.csv', '*.pdf']
        )
        
        cleanup_result['max_age_days'] = max_age_days
        cleanup_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(
            f"上传文件清理完成，删除 {cleanup_result['files_deleted']} 个文件，"
            f"释放 {cleanup_result['space_freed_mb']:.2f} MB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"上传文件清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_cache_files_task(self, max_age_hours: int = 12) -> Dict[str, Any]:
    """
    清理缓存文件任务
    
    Args:
        max_age_hours: 缓存文件最大保留时间（小时）
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理缓存文件，保留时间: {max_age_hours} 小时")
        
        cache_dirs = [
            os.path.join(Config.BASE_DIR, 'cache'),
            os.path.join(Config.BASE_DIR, 'app', 'cache'),
            '/tmp/flask-cache'
        ]
        
        cleanup_result = {
            'max_age_hours': max_age_hours,
            'directories_scanned': [],
            'files_deleted': 0,
            'space_freed_mb': 0,
            'errors': []
        }
        
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        
        for cache_dir in cache_dirs:
            if not os.path.exists(cache_dir):
                continue
                
            try:
                dir_result = cleanup_directory(
                    cache_dir, cutoff_time,
                    patterns=['*.cache', '*.pkl', '*.json', 'cache_*']
                )
                
                cleanup_result['directories_scanned'].append({
                    'path': cache_dir,
                    'files_deleted': dir_result['files_deleted'],
                    'space_freed_mb': dir_result['space_freed_mb']
                })
                
                cleanup_result['files_deleted'] += dir_result['files_deleted']
                cleanup_result['space_freed_mb'] += dir_result['space_freed_mb']
                cleanup_result['errors'].extend(dir_result['errors'])
                
            except Exception as e:
                error_msg = f"清理缓存目录 {cache_dir} 失败: {str(e)}"
                logger.error(error_msg)
                cleanup_result['errors'].append(error_msg)
        
        cleanup_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(
            f"缓存文件清理完成，删除 {cleanup_result['files_deleted']} 个文件，"
            f"释放 {cleanup_result['space_freed_mb']:.2f} MB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"缓存文件清理失败: {str(e)}")
        raise