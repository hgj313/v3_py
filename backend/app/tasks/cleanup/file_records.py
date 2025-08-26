# -*- coding: utf-8 -*-
"""
文件记录清理模块
实现过期文件记录的清理功能
"""

import logging
import os
from datetime import datetime, timedelta
from typing import Dict, Any

from app.celery_app import celery_app
from app.models import db, FileRecord
from .base import safe_delete_file

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, queue='cleanup')
def cleanup_expired_file_records_task(self, max_age_days: int = 7) -> Dict[str, Any]:
    """
    清理过期的文件记录
    
    Args:
        max_age_days: 文件记录最大保留天数
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理过期文件记录，保留时间: {max_age_days} 天")
        
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        
        # 查找过期的文件记录
        expired_files = FileRecord.query.filter(
            FileRecord.created_at < cutoff_date,
            FileRecord.status.in_(['completed', 'failed'])
        ).all()
        
        cleanup_result = {
            'max_age_days': max_age_days,
            'cutoff_date': cutoff_date.isoformat(),
            'records_found': len(expired_files),
            'records_deleted': 0,
            'files_deleted': 0,
            'space_freed_mb': 0,
            'errors': []
        }
        
        for file_record in expired_files:
            try:
                # 删除物理文件
                if file_record.file_path and os.path.exists(file_record.file_path):
                    file_size = os.path.getsize(file_record.file_path)
                    if safe_delete_file(file_record.file_path):
                        cleanup_result['files_deleted'] += 1
                        cleanup_result['space_freed_mb'] += file_size / (1024 * 1024)
                
                # 删除数据库记录
                db.session.delete(file_record)
                cleanup_result['records_deleted'] += 1
                
                logger.debug(f"删除过期文件记录: {file_record.id}")
                
            except Exception as e:
                error_msg = f"删除文件记录 {file_record.id} 失败: {str(e)}"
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
            f"文件记录清理完成，删除 {cleanup_result['records_deleted']} 条记录，"
            f"{cleanup_result['files_deleted']} 个文件，"
            f"释放 {cleanup_result['space_freed_mb']:.2f} MB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"文件记录清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_failed_file_records_task(self, max_age_hours: int = 6) -> Dict[str, Any]:
    """
    清理失败的文件记录
    
    Args:
        max_age_hours: 失败记录最大保留时间（小时）
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理失败的文件记录，保留时间: {max_age_hours} 小时")
        
        cutoff_date = datetime.now() - timedelta(hours=max_age_hours)
        
        # 查找过期的失败文件记录
        failed_files = FileRecord.query.filter(
            FileRecord.created_at < cutoff_date,
            FileRecord.status == 'failed'
        ).all()
        
        cleanup_result = {
            'max_age_hours': max_age_hours,
            'cutoff_date': cutoff_date.isoformat(),
            'records_found': len(failed_files),
            'records_deleted': 0,
            'files_deleted': 0,
            'errors': []
        }
        
        for file_record in failed_files:
            try:
                # 删除物理文件（如果存在）
                if file_record.file_path and os.path.exists(file_record.file_path):
                    if safe_delete_file(file_record.file_path):
                        cleanup_result['files_deleted'] += 1
                
                # 删除数据库记录
                db.session.delete(file_record)
                cleanup_result['records_deleted'] += 1
                
                logger.debug(f"删除失败文件记录: {file_record.id}")
                
            except Exception as e:
                error_msg = f"删除失败文件记录 {file_record.id} 失败: {str(e)}"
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
            f"失败文件记录清理完成，删除 {cleanup_result['records_deleted']} 条记录，"
            f"{cleanup_result['files_deleted']} 个文件"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"失败文件记录清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_orphaned_files_task(self) -> Dict[str, Any]:
    """
    清理孤立的文件（没有对应数据库记录的文件）
    
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info("开始清理孤立的文件")
        
        from app.config import Config
        
        upload_dir = Config.UPLOAD_FOLDER
        if not os.path.exists(upload_dir):
            return {
                'files_deleted': 0,
                'message': '上传目录不存在'
            }
        
        cleanup_result = {
            'files_deleted': 0,
            'space_freed_mb': 0,
            'errors': []
        }
        
        # 获取所有有效的文件路径
        valid_file_paths = set(
            file_record.file_path for file_record in 
            FileRecord.query.with_entities(FileRecord.file_path).all()
            if file_record.file_path
        )
        
        # 扫描上传目录
        for filename in os.listdir(upload_dir):
            file_path = os.path.join(upload_dir, filename)
            
            if not os.path.isfile(file_path):
                continue
            
            # 检查文件是否在数据库中有记录
            if file_path not in valid_file_paths:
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