# -*- coding: utf-8 -*-
"""
通知任务模块
实现邮件通知、系统通知等异步任务处理
"""

import logging
import smtplib
import traceback
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import Dict, List, Any, Optional
from celery import current_task

from app.celery_app import celery_app, task_with_retry
from app.models import db, NotificationRecord, User
from app.utils.exceptions import NotificationError
from app.config import Config

logger = logging.getLogger(__name__)


# ========== 邮件通知任务 ==========

@task_with_retry(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 3, 'countdown': 60},
    queue='notification'
)
def send_email_notification_task(self, notification_id: int, recipient: str,
                                subject: str, content: str, 
                                email_type: str = 'text',
                                attachments: List[str] = None) -> Dict[str, Any]:
    """
    发送邮件通知任务
    
    Args:
        notification_id: 通知记录ID
        recipient: 收件人邮箱
        subject: 邮件主题
        content: 邮件内容
        email_type: 邮件类型 (text, html)
        attachments: 附件文件路径列表
        
    Returns:
        Dict: 发送结果
    """
    try:
        logger.info(f"开始发送邮件通知，收件人: {recipient}")
        
        # 更新通知状态
        _update_notification_status(notification_id, 'sending')
        
        # 创建邮件消息
        msg = MIMEMultipart()
        msg['From'] = Config.MAIL_USERNAME
        msg['To'] = recipient
        msg['Subject'] = subject
        
        # 添加邮件内容
        if email_type == 'html':
            msg.attach(MIMEText(content, 'html', 'utf-8'))
        else:
            msg.attach(MIMEText(content, 'plain', 'utf-8'))
        
        # 添加附件
        if attachments:
            for attachment_path in attachments:
                _add_email_attachment(msg, attachment_path)
        
        # 发送邮件
        _send_email(msg, recipient)
        
        # 更新通知状态
        result = {
            'notification_id': notification_id,
            'recipient': recipient,
            'subject': subject,
            'email_type': email_type,
            'attachments_count': len(attachments) if attachments else 0,
            'sent_at': datetime.now().isoformat()
        }
        
        _update_notification_status(notification_id, 'sent', result=result)
        
        logger.info(f"邮件通知发送成功: {recipient}")
        return result
        
    except Exception as e:
        error_msg = f"邮件发送失败: {str(e)}"
        logger.error(f"邮件通知任务 {notification_id} 失败: {error_msg}")
        logger.error(f"错误堆栈: {traceback.format_exc()}")
        
        _update_notification_status(notification_id, 'failed', error=error_msg)
        raise


# ========== 批量邮件通知任务 ==========

@task_with_retry(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 2, 'countdown': 120},
    queue='notification'
)
def send_batch_email_notification_task(self, email_requests: List[Dict]) -> Dict[str, Any]:
    """
    批量发送邮件通知任务
    
    Args:
        email_requests: 邮件请求列表
        
    Returns:
        Dict: 批量发送结果
    """
    try:
        logger.info(f"开始批量发送邮件通知，共 {len(email_requests)} 封邮件")
        
        results = []
        success_count = 0
        failed_count = 0
        
        for i, request in enumerate(email_requests):
            try:
                # 更新批量发送进度
                progress = int((i / len(email_requests)) * 100)
                current_task.update_state(
                    state='PROGRESS',
                    meta={
                        'progress': progress,
                        'message': f"发送第 {i+1}/{len(email_requests)} 封邮件"
                    }
                )
                
                # 发送单封邮件
                email_result = send_email_notification_task.apply(
                    args=[
                        request['notification_id'],
                        request['recipient'],
                        request['subject'],
                        request['content'],
                        request.get('email_type', 'text'),
                        request.get('attachments')
                    ]
                ).get()
                
                results.append({
                    'request': request,
                    'result': email_result,
                    'status': 'success'
                })
                success_count += 1
                
            except Exception as e:
                logger.error(f"批量邮件发送中的单个任务失败: {str(e)}")
                results.append({
                    'request': request,
                    'error': str(e),
                    'status': 'failed'
                })
                failed_count += 1
        
        # 生成批量发送报告
        batch_result = {
            'total_count': len(email_requests),
            'success_count': success_count,
            'failed_count': failed_count,
            'results': results,
            'completed_at': datetime.now().isoformat()
        }
        
        logger.info(f"批量邮件发送完成，成功: {success_count}, 失败: {failed_count}")
        return batch_result
        
    except Exception as e:
        logger.error(f"批量邮件发送任务失败: {str(e)}")
        raise


# ========== 系统通知任务 ==========

@celery_app.task(bind=True, queue='notification')
def send_system_notification_task(self, user_ids: List[int], title: str,
                                 content: str, notification_type: str = 'info',
                                 priority: str = 'normal') -> Dict[str, Any]:
    """
    发送系统通知任务
    
    Args:
        user_ids: 用户ID列表
        title: 通知标题
        content: 通知内容
        notification_type: 通知类型 (info, warning, error, success)
        priority: 优先级 (low, normal, high, urgent)
        
    Returns:
        Dict: 发送结果
    """
    try:
        logger.info(f"开始发送系统通知，用户数: {len(user_ids)}")
        
        notifications_created = []
        
        for user_id in user_ids:
            try:
                # 创建通知记录
                notification = NotificationRecord(
                    user_id=user_id,
                    title=title,
                    content=content,
                    notification_type=notification_type,
                    priority=priority,
                    status='sent',
                    created_at=datetime.now()
                )
                
                db.session.add(notification)
                notifications_created.append(notification.id)
                
            except Exception as e:
                logger.error(f"创建用户 {user_id} 的通知记录失败: {str(e)}")
                continue
        
        # 提交数据库更改
        db.session.commit()
        
        result = {
            'user_ids': user_ids,
            'title': title,
            'notification_type': notification_type,
            'priority': priority,
            'notifications_created': notifications_created,
            'created_count': len(notifications_created),
            'sent_at': datetime.now().isoformat()
        }
        
        logger.info(f"系统通知发送完成，创建 {len(notifications_created)} 条通知")
        return result
        
    except Exception as e:
        logger.error(f"系统通知发送失败: {str(e)}")
        db.session.rollback()
        raise


# ========== 优化完成通知任务 ==========

@celery_app.task(bind=True, queue='notification')
def send_optimization_completion_notification_task(self, task_id: int, 
                                                  user_id: int) -> Dict[str, Any]:
    """
    发送优化完成通知任务
    
    Args:
        task_id: 优化任务ID
        user_id: 用户ID
        
    Returns:
        Dict: 通知结果
    """
    try:
        logger.info(f"发送优化完成通知，任务ID: {task_id}, 用户ID: {user_id}")
        
        # 获取用户信息
        user = User.query.get(user_id)
        if not user:
            raise NotificationError(f"用户不存在: {user_id}")
        
        # 构建通知内容
        title = f"优化任务 #{task_id} 已完成"
        content = f"您的钢材优化任务 #{task_id} 已成功完成，请查看优化结果。"
        
        # 发送系统通知
        system_notification = send_system_notification_task.apply(
            args=[[user_id], title, content, 'success', 'normal']
        ).get()
        
        # 如果用户设置了邮件通知，发送邮件
        email_notification = None
        if user.email and user.email_notifications_enabled:
            email_content = f"""
            尊敬的 {user.username}，
            
            您的钢材优化任务 #{task_id} 已成功完成。
            
            请登录系统查看详细的优化结果。
            
            此致
            钢材优化系统
            """
            
            # 创建邮件通知记录
            notification_record = NotificationRecord(
                user_id=user_id,
                title=title,
                content=email_content,
                notification_type='email',
                status='pending'
            )
            db.session.add(notification_record)
            db.session.commit()
            
            email_notification = send_email_notification_task.apply(
                args=[
                    notification_record.id,
                    user.email,
                    title,
                    email_content,
                    'text'
                ]
            ).get()
        
        result = {
            'task_id': task_id,
            'user_id': user_id,
            'system_notification': system_notification,
            'email_notification': email_notification,
            'sent_at': datetime.now().isoformat()
        }
        
        logger.info(f"优化完成通知发送成功: 任务 {task_id}")
        return result
        
    except Exception as e:
        logger.error(f"优化完成通知发送失败: {str(e)}")
        raise


# ========== 导出完成通知任务 ==========

@celery_app.task(bind=True, queue='notification')
def send_export_completion_notification_task(self, export_id: int, 
                                            user_id: int, 
                                            file_path: str) -> Dict[str, Any]:
    """
    发送导出完成通知任务
    
    Args:
        export_id: 导出ID
        user_id: 用户ID
        file_path: 导出文件路径
        
    Returns:
        Dict: 通知结果
    """
    try:
        logger.info(f"发送导出完成通知，导出ID: {export_id}, 用户ID: {user_id}")
        
        # 获取用户信息
        user = User.query.get(user_id)
        if not user:
            raise NotificationError(f"用户不存在: {user_id}")
        
        # 构建通知内容
        title = f"数据导出 #{export_id} 已完成"
        content = f"您的数据导出任务 #{export_id} 已成功完成，文件已准备好下载。"
        
        # 发送系统通知
        system_notification = send_system_notification_task.apply(
            args=[[user_id], title, content, 'success', 'normal']
        ).get()
        
        # 如果用户设置了邮件通知，发送邮件（带附件）
        email_notification = None
        if user.email and user.email_notifications_enabled:
            email_content = f"""
            尊敬的 {user.username}，
            
            您的数据导出任务 #{export_id} 已成功完成。
            
            导出文件已作为附件发送，您也可以登录系统下载。
            
            此致
            钢材优化系统
            """
            
            # 创建邮件通知记录
            notification_record = NotificationRecord(
                user_id=user_id,
                title=title,
                content=email_content,
                notification_type='email',
                status='pending'
            )
            db.session.add(notification_record)
            db.session.commit()
            
            email_notification = send_email_notification_task.apply(
                args=[
                    notification_record.id,
                    user.email,
                    title,
                    email_content,
                    'text',
                    [file_path]  # 附件
                ]
            ).get()
        
        result = {
            'export_id': export_id,
            'user_id': user_id,
            'file_path': file_path,
            'system_notification': system_notification,
            'email_notification': email_notification,
            'sent_at': datetime.now().isoformat()
        }
        
        logger.info(f"导出完成通知发送成功: 导出 {export_id}")
        return result
        
    except Exception as e:
        logger.error(f"导出完成通知发送失败: {str(e)}")
        raise


# ========== 系统警告通知任务 ==========

@celery_app.task(bind=True, queue='notification')
def send_system_alert_notification_task(self, alert_type: str, message: str,
                                       severity: str = 'warning',
                                       admin_only: bool = True) -> Dict[str, Any]:
    """
    发送系统警告通知任务
    
    Args:
        alert_type: 警告类型
        message: 警告消息
        severity: 严重程度 (info, warning, error, critical)
        admin_only: 是否仅发送给管理员
        
    Returns:
        Dict: 通知结果
    """
    try:
        logger.info(f"发送系统警告通知，类型: {alert_type}, 严重程度: {severity}")
        
        # 获取接收通知的用户
        if admin_only:
            users = User.query.filter(User.is_admin == True).all()
        else:
            users = User.query.filter(User.system_notifications_enabled == True).all()
        
        user_ids = [user.id for user in users]
        
        if not user_ids:
            logger.warning("没有找到接收系统警告的用户")
            return {
                'alert_type': alert_type,
                'message': message,
                'severity': severity,
                'recipients_count': 0,
                'sent_at': datetime.now().isoformat()
            }
        
        # 构建通知内容
        title = f"系统警告: {alert_type}"
        content = f"系统检测到 {severity} 级别的警告:\n\n{message}"
        
        # 发送系统通知
        system_notification = send_system_notification_task.apply(
            args=[user_ids, title, content, severity, 'high']
        ).get()
        
        # 如果是严重警告，发送邮件通知
        email_notifications = []
        if severity in ['error', 'critical']:
            for user in users:
                if user.email and user.email_notifications_enabled:
                    email_content = f"""
                    系统管理员，
                    
                    系统检测到 {severity} 级别的警告，需要立即关注：
                    
                    警告类型: {alert_type}
                    警告消息: {message}
                    发生时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                    
                    请立即登录系统检查相关问题。
                    
                    此致
                    钢材优化系统
                    """
                    
                    # 创建邮件通知记录
                    notification_record = NotificationRecord(
                        user_id=user.id,
                        title=title,
                        content=email_content,
                        notification_type='email',
                        priority='urgent',
                        status='pending'
                    )
                    db.session.add(notification_record)
                    db.session.commit()
                    
                    email_result = send_email_notification_task.apply(
                        args=[
                            notification_record.id,
                            user.email,
                            title,
                            email_content,
                            'text'
                        ]
                    ).get()
                    
                    email_notifications.append(email_result)
        
        result = {
            'alert_type': alert_type,
            'message': message,
            'severity': severity,
            'recipients_count': len(user_ids),
            'system_notification': system_notification,
            'email_notifications': email_notifications,
            'sent_at': datetime.now().isoformat()
        }
        
        logger.info(f"系统警告通知发送完成，接收者: {len(user_ids)} 人")
        return result
        
    except Exception as e:
        logger.error(f"系统警告通知发送失败: {str(e)}")
        raise


# ========== 辅助函数 ==========

def _update_notification_status(notification_id: int, status: str,
                               result: Dict = None, error: str = None):
    """
    更新通知状态
    
    Args:
        notification_id: 通知ID
        status: 状态
        result: 结果
        error: 错误信息
    """
    try:
        notification = NotificationRecord.query.get(notification_id)
        if notification:
            notification.status = status
            if result is not None:
                notification.result = result
            if error is not None:
                notification.error_message = error
            
            notification.updated_at = datetime.now()
            db.session.commit()
            
    except Exception as e:
        logger.error(f"更新通知状态失败: {str(e)}")
        db.session.rollback()


def _add_email_attachment(msg: MIMEMultipart, file_path: str):
    """
    添加邮件附件
    
    Args:
        msg: 邮件消息对象
        file_path: 附件文件路径
    """
    try:
        import os
        
        if not os.path.exists(file_path):
            logger.warning(f"附件文件不存在: {file_path}")
            return
        
        with open(file_path, 'rb') as attachment:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment.read())
        
        encoders.encode_base64(part)
        
        filename = os.path.basename(file_path)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename= {filename}'
        )
        
        msg.attach(part)
        
    except Exception as e:
        logger.error(f"添加邮件附件失败: {str(e)}")


def _send_email(msg: MIMEMultipart, recipient: str):
    """
    发送邮件
    
    Args:
        msg: 邮件消息对象
        recipient: 收件人
    """
    try:
        # 创建SMTP连接
        server = smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT)
        
        # 启用TLS加密
        if Config.MAIL_USE_TLS:
            server.starttls()
        
        # 登录邮件服务器
        if Config.MAIL_USERNAME and Config.MAIL_PASSWORD:
            server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)
        
        # 发送邮件
        text = msg.as_string()
        server.sendmail(Config.MAIL_USERNAME, recipient, text)
        
        # 关闭连接
        server.quit()
        
        logger.info(f"邮件发送成功: {recipient}")
        
    except Exception as e:
        logger.error(f"邮件发送失败: {str(e)}")
        raise NotificationError(f"邮件发送失败: {str(e)}")