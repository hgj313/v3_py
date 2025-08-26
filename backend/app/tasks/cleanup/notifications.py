# -*- coding: utf-8 -*-
"""
通知记录清理模块
实现过期通知记录的清理功能
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any

from app.celery_app import celery_app
from app.models import db, NotificationRecord

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, queue='cleanup')
def cleanup_expired_notification_records_task(self, max_age_days: int = 30) -> Dict[str, Any]:
    """
    清理过期的通知记录
    
    Args:
        max_age_days: 通知记录最大保留天数
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理过期通知记录，保留时间: {max_age_days} 天")
        
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        
        # 查找过期的通知记录
        expired_notifications = NotificationRecord.query.filter(
            NotificationRecord.created_at < cutoff_date
        ).all()
        
        cleanup_result = {
            'max_age_days': max_age_days,
            'cutoff_date': cutoff_date.isoformat(),
            'records_found': len(expired_notifications),
            'records_deleted': 0,
            'errors': []
        }
        
        for notification in expired_notifications:
            try:
                db.session.delete(notification)
                cleanup_result['records_deleted'] += 1
                
                logger.debug(f"删除过期通知记录: {notification.id}")
                
            except Exception as e:
                error_msg = f"删除通知记录 {notification.id} 失败: {str(e)}"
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
            f"通知记录清理完成，删除 {cleanup_result['records_deleted']} 条记录"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"通知记录清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_read_notification_records_task(self, max_age_days: int = 7) -> Dict[str, Any]:
    """
    清理已读的通知记录
    
    Args:
        max_age_days: 已读通知记录最大保留天数
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理已读通知记录，保留时间: {max_age_days} 天")
        
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        
        # 查找过期的已读通知记录
        read_notifications = NotificationRecord.query.filter(
            NotificationRecord.created_at < cutoff_date,
            NotificationRecord.is_read == True
        ).all()
        
        cleanup_result = {
            'max_age_days': max_age_days,
            'cutoff_date': cutoff_date.isoformat(),
            'records_found': len(read_notifications),
            'records_deleted': 0,
            'errors': []
        }
        
        for notification in read_notifications:
            try:
                db.session.delete(notification)
                cleanup_result['records_deleted'] += 1
                
                logger.debug(f"删除已读通知记录: {notification.id}")
                
            except Exception as e:
                error_msg = f"删除已读通知记录 {notification.id} 失败: {str(e)}"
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
            f"已读通知记录清理完成，删除 {cleanup_result['records_deleted']} 条记录"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"已读通知记录清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_notification_records_by_type_task(self, notification_type: str, max_age_days: int = 14) -> Dict[str, Any]:
    """
    按类型清理通知记录
    
    Args:
        notification_type: 通知类型 (info, warning, error, success)
        max_age_days: 通知记录最大保留天数
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理 {notification_type} 类型的通知记录，保留时间: {max_age_days} 天")
        
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        
        # 查找指定类型的过期通知记录
        typed_notifications = NotificationRecord.query.filter(
            NotificationRecord.created_at < cutoff_date,
            NotificationRecord.notification_type == notification_type
        ).all()
        
        cleanup_result = {
            'notification_type': notification_type,
            'max_age_days': max_age_days,
            'cutoff_date': cutoff_date.isoformat(),
            'records_found': len(typed_notifications),
            'records_deleted': 0,
            'errors': []
        }
        
        for notification in typed_notifications:
            try:
                db.session.delete(notification)
                cleanup_result['records_deleted'] += 1
                
                logger.debug(f"删除 {notification_type} 通知记录: {notification.id}")
                
            except Exception as e:
                error_msg = f"删除 {notification_type} 通知记录 {notification.id} 失败: {str(e)}"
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
            f"{notification_type} 通知记录清理完成，删除 {cleanup_result['records_deleted']} 条记录"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"{notification_type} 通知记录清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_notification_records_by_priority_task(self, priority: str, max_age_days: int = 21) -> Dict[str, Any]:
    """
    按优先级清理通知记录
    
    Args:
        priority: 通知优先级 (low, medium, high, critical)
        max_age_days: 通知记录最大保留天数
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理 {priority} 优先级的通知记录，保留时间: {max_age_days} 天")
        
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        
        # 查找指定优先级的过期通知记录
        priority_notifications = NotificationRecord.query.filter(
            NotificationRecord.created_at < cutoff_date,
            NotificationRecord.priority == priority
        ).all()
        
        cleanup_result = {
            'priority': priority,
            'max_age_days': max_age_days,
            'cutoff_date': cutoff_date.isoformat(),
            'records_found': len(priority_notifications),
            'records_deleted': 0,
            'errors': []
        }
        
        for notification in priority_notifications:
            try:
                db.session.delete(notification)
                cleanup_result['records_deleted'] += 1
                
                logger.debug(f"删除 {priority} 优先级通知记录: {notification.id}")
                
            except Exception as e:
                error_msg = f"删除 {priority} 优先级通知记录 {notification.id} 失败: {str(e)}"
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
            f"{priority} 优先级通知记录清理完成，删除 {cleanup_result['records_deleted']} 条记录"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"{priority} 优先级通知记录清理失败: {str(e)}")
        raise