# -*- coding: utf-8 -*-
"""
导出记录清理模块
实现过期导出记录的清理功能
"""

import logging
import os
from datetime import datetime, timedelta
from typing import Dict, Any

from app.celery_app import celery_app
from app.models import db, ExportRecord
from .base import safe_delete_file

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, queue='cleanup')
def cleanup_expired_export_records_task(self, max_age_days: int = 14) -> Dict[str, Any]:
    """
    清理过期的导出记录
    
    Args:
        max_age_days: 导出记录最大保留天数
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理过期导出记录，保留时间: {max_age_days} 天")
        
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        
        # 查找过期的导出记录
        expired_exports = ExportRecord.query.filter(
            ExportRecord.created_at < cutoff_date,
            ExportRecord.status.in_(['completed', 'failed'])
        ).all()
        
        cleanup_result = {
            'max_age_days': max_age_days,
            'cutoff_date': cutoff_date.isoformat(),
            'records_found': len(expired_exports),
            'records_deleted': 0,
            'files_deleted': 0,
            'space_freed_mb': 0,
            'errors': []
        }
        
        for export_record in expired_exports:
            try:
                # 删除导出文件
                if export_record.file_path and os.path.exists(export_record.file_path):
                    file_size = os.path.getsize(export_record.file_path)
                    if safe_delete_file(export_record.file_path):
                        cleanup_result['files_deleted'] += 1
                        cleanup_result['space_freed_mb'] += file_size / (1024 * 1024)
                
                # 删除数据库记录
                db.session.delete(export_record)
                cleanup_result['records_deleted'] += 1
                
                logger.debug(f"删除过期导出记录: {export_record.id}")
                
            except Exception as e:
                error_msg = f"删除导出记录 {export_record.id} 失败: {str(e)}"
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
            f"导出记录清理完成，删除 {cleanup_result['records_deleted']} 条记录，"
            f"{cleanup_result['files_deleted']} 个文件，"
            f"释放 {cleanup_result['space_freed_mb']:.2f} MB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"导出记录清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_failed_export_records_task(self, max_age_hours: int = 12) -> Dict[str, Any]:
    """
    清理失败的导出记录
    
    Args:
        max_age_hours: 失败记录最大保留时间（小时）
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理失败的导出记录，保留时间: {max_age_hours} 小时")
        
        cutoff_date = datetime.now() - timedelta(hours=max_age_hours)
        
        # 查找过期的失败导出记录
        failed_exports = ExportRecord.query.filter(
            ExportRecord.created_at < cutoff_date,
            ExportRecord.status == 'failed'
        ).all()
        
        cleanup_result = {
            'max_age_hours': max_age_hours,
            'cutoff_date': cutoff_date.isoformat(),
            'records_found': len(failed_exports),
            'records_deleted': 0,
            'files_deleted': 0,
            'errors': []
        }
        
        for export_record in failed_exports:
            try:
                # 删除导出文件（如果存在）
                if export_record.file_path and os.path.exists(export_record.file_path):
                    if safe_delete_file(export_record.file_path):
                        cleanup_result['files_deleted'] += 1
                
                # 删除数据库记录
                db.session.delete(export_record)
                cleanup_result['records_deleted'] += 1
                
                logger.debug(f"删除失败导出记录: {export_record.id}")
                
            except Exception as e:
                error_msg = f"删除失败导出记录 {export_record.id} 失败: {str(e)}"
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
            f"失败导出记录清理完成，删除 {cleanup_result['records_deleted']} 条记录，"
            f"{cleanup_result['files_deleted']} 个文件"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"失败导出记录清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_export_files_by_type_task(self, export_type: str, max_age_days: int = 7) -> Dict[str, Any]:
    """
    按类型清理导出文件
    
    Args:
        export_type: 导出类型 (excel, pdf, csv)
        max_age_days: 文件最大保留天数
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理 {export_type} 类型的导出文件，保留时间: {max_age_days} 天")
        
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        
        # 查找指定类型的过期导出记录
        expired_exports = ExportRecord.query.filter(
            ExportRecord.created_at < cutoff_date,
            ExportRecord.export_type == export_type,
            ExportRecord.status == 'completed'
        ).all()
        
        cleanup_result = {
            'export_type': export_type,
            'max_age_days': max_age_days,
            'cutoff_date': cutoff_date.isoformat(),
            'records_found': len(expired_exports),
            'records_deleted': 0,
            'files_deleted': 0,
            'space_freed_mb': 0,
            'errors': []
        }
        
        for export_record in expired_exports:
            try:
                # 删除导出文件
                if export_record.file_path and os.path.exists(export_record.file_path):
                    file_size = os.path.getsize(export_record.file_path)
                    if safe_delete_file(export_record.file_path):
                        cleanup_result['files_deleted'] += 1
                        cleanup_result['space_freed_mb'] += file_size / (1024 * 1024)
                
                # 删除数据库记录
                db.session.delete(export_record)
                cleanup_result['records_deleted'] += 1
                
                logger.debug(f"删除 {export_type} 导出记录: {export_record.id}")
                
            except Exception as e:
                error_msg = f"删除 {export_type} 导出记录 {export_record.id} 失败: {str(e)}"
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
            f"{export_type} 导出文件清理完成，删除 {cleanup_result['records_deleted']} 条记录，"
            f"{cleanup_result['files_deleted']} 个文件，"
            f"释放 {cleanup_result['space_freed_mb']:.2f} MB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"{export_type} 导出文件清理失败: {str(e)}")
        raise