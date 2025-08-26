# -*- coding: utf-8 -*-
"""
告警管理模块

负责管理和发送系统告警
"""

import logging
import smtplib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.extensions import db
from app.models.monitoring import Alert
from app.config import Config

logger = logging.getLogger(__name__)


class AlertManager:
    """
    告警管理器
    """
    
    def __init__(self):
        self.alert_rules = self._load_alert_rules()
        self.notification_channels = self._load_notification_channels()
    
    def process_alerts(self, alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        处理告警列表
        
        Args:
            alerts: 告警列表
            
        Returns:
            Dict: 处理结果
        """
        try:
            processed_count = 0
            sent_count = 0
            
            for alert_data in alerts:
                # 保存告警到数据库
                alert = self._save_alert(alert_data)
                
                if alert:
                    processed_count += 1
                    
                    # 检查是否需要发送通知
                    if self._should_send_notification(alert):
                        if self._send_notification(alert):
                            sent_count += 1
                            alert.notification_sent = True
                            alert.notification_sent_at = datetime.now()
                            db.session.commit()
            
            return {
                'processed': processed_count,
                'notifications_sent': sent_count,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"处理告警失败: {str(e)}")
            return {'error': str(e)}
    
    def _save_alert(self, alert_data: Dict[str, Any]) -> Optional[Alert]:
        """
        保存告警到数据库
        
        Args:
            alert_data: 告警数据
            
        Returns:
            Alert: 告警对象
        """
        try:
            # 检查是否已存在相同的告警
            existing_alert = Alert.query.filter(
                Alert.alert_type == alert_data.get('type'),
                Alert.level == alert_data.get('level'),
                Alert.message == alert_data.get('message'),
                Alert.created_at >= datetime.now() - timedelta(minutes=5)
            ).first()
            
            if existing_alert:
                # 更新现有告警的计数
                existing_alert.count += 1
                existing_alert.last_occurrence = datetime.now()
                db.session.commit()
                return existing_alert
            
            # 创建新告警
            alert = Alert(
                alert_type=alert_data.get('type', 'unknown'),
                level=alert_data.get('level', 'info'),
                message=alert_data.get('message', ''),
                details=alert_data.get('details', {}),
                source=alert_data.get('source', 'system'),
                count=1,
                last_occurrence=datetime.now()
            )
            
            db.session.add(alert)
            db.session.commit()
            
            return alert
            
        except Exception as e:
            logger.error(f"保存告警失败: {str(e)}")
            db.session.rollback()
            return None
    
    def _should_send_notification(self, alert: Alert) -> bool:
        """
        判断是否应该发送通知
        
        Args:
            alert: 告警对象
            
        Returns:
            bool: 是否发送通知
        """
        try:
            # 检查告警级别
            if alert.level == 'info':
                return False
            
            # 检查是否已发送过通知
            if alert.notification_sent:
                # 对于critical级别的告警，每小时重复发送
                if alert.level == 'critical':
                    if alert.notification_sent_at:
                        time_since_last = datetime.now() - alert.notification_sent_at
                        return time_since_last > timedelta(hours=1)
                return False
            
            # 检查告警规则
            rule = self.alert_rules.get(alert.alert_type)
            if rule:
                # 检查阈值
                if 'threshold' in rule and alert.count < rule['threshold']:
                    return False
                
                # 检查时间窗口
                if 'time_window' in rule:
                    time_window = timedelta(minutes=rule['time_window'])
                    if alert.created_at > datetime.now() - time_window:
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"判断通知发送失败: {str(e)}")
            return False
    
    def _send_notification(self, alert: Alert) -> bool:
        """
        发送告警通知
        
        Args:
            alert: 告警对象
            
        Returns:
            bool: 是否发送成功
        """
        try:
            success = False
            
            # 发送邮件通知
            if 'email' in self.notification_channels:
                if self._send_email_notification(alert):
                    success = True
            
            # 发送Webhook通知
            if 'webhook' in self.notification_channels:
                if self._send_webhook_notification(alert):
                    success = True
            
            # 记录日志
            if success:
                logger.info(f"告警通知发送成功: {alert.message}")
            else:
                logger.warning(f"告警通知发送失败: {alert.message}")
            
            return success
            
        except Exception as e:
            logger.error(f"发送告警通知失败: {str(e)}")
            return False
    
    def _send_email_notification(self, alert: Alert) -> bool:
        """
        发送邮件通知
        
        Args:
            alert: 告警对象
            
        Returns:
            bool: 是否发送成功
        """
        try:
            email_config = self.notification_channels.get('email', {})
            
            if not email_config.get('enabled', False):
                return False
            
            # 构建邮件内容
            subject = f"[{alert.level.upper()}] 系统告警: {alert.alert_type}"
            
            body = f"""
告警详情:

级别: {alert.level}
类型: {alert.alert_type}
消息: {alert.message}
来源: {alert.source}
发生时间: {alert.created_at}
发生次数: {alert.count}

详细信息:
{self._format_alert_details(alert.details)}

---
钢材优化系统监控
            """
            
            # 创建邮件
            msg = MIMEMultipart()
            msg['From'] = email_config.get('from_email', '')
            msg['To'] = ', '.join(email_config.get('to_emails', []))
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # 发送邮件
            smtp_server = email_config.get('smtp_server', '')
            smtp_port = email_config.get('smtp_port', 587)
            username = email_config.get('username', '')
            password = email_config.get('password', '')
            
            if not all([smtp_server, username, password]):
                logger.warning("邮件配置不完整，跳过邮件发送")
                return False
            
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(username, password)
                server.send_message(msg)
            
            return True
            
        except Exception as e:
            logger.error(f"发送邮件通知失败: {str(e)}")
            return False
    
    def _send_webhook_notification(self, alert: Alert) -> bool:
        """
        发送Webhook通知
        
        Args:
            alert: 告警对象
            
        Returns:
            bool: 是否发送成功
        """
        try:
            import requests
            
            webhook_config = self.notification_channels.get('webhook', {})
            
            if not webhook_config.get('enabled', False):
                return False
            
            url = webhook_config.get('url', '')
            if not url:
                return False
            
            # 构建Webhook数据
            payload = {
                'alert_type': alert.alert_type,
                'level': alert.level,
                'message': alert.message,
                'source': alert.source,
                'created_at': alert.created_at.isoformat(),
                'count': alert.count,
                'details': alert.details
            }
            
            # 发送Webhook
            headers = {'Content-Type': 'application/json'}
            auth_token = webhook_config.get('auth_token')
            if auth_token:
                headers['Authorization'] = f'Bearer {auth_token}'
            
            response = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=10
            )
            
            response.raise_for_status()
            return True
            
        except Exception as e:
            logger.error(f"发送Webhook通知失败: {str(e)}")
            return False
    
    def _format_alert_details(self, details: Dict[str, Any]) -> str:
        """
        格式化告警详情
        
        Args:
            details: 详情字典
            
        Returns:
            str: 格式化后的详情
        """
        try:
            if not details:
                return "无详细信息"
            
            formatted = []
            for key, value in details.items():
                if isinstance(value, dict):
                    formatted.append(f"{key}:")
                    for sub_key, sub_value in value.items():
                        formatted.append(f"  {sub_key}: {sub_value}")
                else:
                    formatted.append(f"{key}: {value}")
            
            return "\n".join(formatted)
            
        except Exception:
            return str(details)
    
    def _load_alert_rules(self) -> Dict[str, Any]:
        """
        加载告警规则
        
        Returns:
            Dict: 告警规则
        """
        try:
            # 从配置文件或数据库加载告警规则
            # 这里使用默认规则
            return {
                'high_cpu_usage': {
                    'threshold': 1,
                    'time_window': 5  # 分钟
                },
                'high_memory_usage': {
                    'threshold': 1,
                    'time_window': 5
                },
                'high_disk_usage': {
                    'threshold': 1,
                    'time_window': 10
                },
                'slow_request': {
                    'threshold': 3,
                    'time_window': 10
                },
                'database_connection_error': {
                    'threshold': 1,
                    'time_window': 1
                }
            }
        except Exception as e:
            logger.error(f"加载告警规则失败: {str(e)}")
            return {}
    
    def _load_notification_channels(self) -> Dict[str, Any]:
        """
        加载通知渠道配置
        
        Returns:
            Dict: 通知渠道配置
        """
        try:
            # 从配置文件加载通知渠道
            return {
                'email': {
                    'enabled': getattr(Config, 'ALERT_EMAIL_ENABLED', False),
                    'smtp_server': getattr(Config, 'ALERT_SMTP_SERVER', ''),
                    'smtp_port': getattr(Config, 'ALERT_SMTP_PORT', 587),
                    'username': getattr(Config, 'ALERT_EMAIL_USERNAME', ''),
                    'password': getattr(Config, 'ALERT_EMAIL_PASSWORD', ''),
                    'from_email': getattr(Config, 'ALERT_FROM_EMAIL', ''),
                    'to_emails': getattr(Config, 'ALERT_TO_EMAILS', [])
                },
                'webhook': {
                    'enabled': getattr(Config, 'ALERT_WEBHOOK_ENABLED', False),
                    'url': getattr(Config, 'ALERT_WEBHOOK_URL', ''),
                    'auth_token': getattr(Config, 'ALERT_WEBHOOK_TOKEN', '')
                }
            }
        except Exception as e:
            logger.error(f"加载通知渠道配置失败: {str(e)}")
            return {}


# 全局告警管理器实例
alert_manager = AlertManager()


def process_monitoring_alerts(alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    处理监控告警
    
    Args:
        alerts: 告警列表
        
    Returns:
        Dict: 处理结果
    """
    return alert_manager.process_alerts(alerts)


def get_active_alerts(hours: int = 24) -> List[Dict[str, Any]]:
    """
    获取活跃告警
    
    Args:
        hours: 时间范围（小时）
        
    Returns:
        List: 活跃告警列表
    """
    try:
        start_time = datetime.now() - timedelta(hours=hours)
        
        alerts = Alert.query.filter(
            Alert.created_at >= start_time,
            Alert.resolved == False
        ).order_by(Alert.created_at.desc()).all()
        
        return [{
            'id': alert.id,
            'type': alert.alert_type,
            'level': alert.level,
            'message': alert.message,
            'source': alert.source,
            'created_at': alert.created_at.isoformat(),
            'count': alert.count,
            'last_occurrence': alert.last_occurrence.isoformat() if alert.last_occurrence else None,
            'notification_sent': alert.notification_sent,
            'details': alert.details
        } for alert in alerts]
        
    except Exception as e:
        logger.error(f"获取活跃告警失败: {str(e)}")
        return []


def resolve_alert(alert_id: int, resolution_note: str = '') -> bool:
    """
    解决告警
    
    Args:
        alert_id: 告警ID
        resolution_note: 解决说明
        
    Returns:
        bool: 是否成功
    """
    try:
        alert = Alert.query.get(alert_id)
        if not alert:
            return False
        
        alert.resolved = True
        alert.resolved_at = datetime.now()
        alert.resolution_note = resolution_note
        
        db.session.commit()
        
        logger.info(f"告警已解决: {alert.message}")
        return True
        
    except Exception as e:
        logger.error(f"解决告警失败: {str(e)}")
        db.session.rollback()
        return False


def get_alert_statistics(days: int = 7) -> Dict[str, Any]:
    """
    获取告警统计
    
    Args:
        days: 统计天数
        
    Returns:
        Dict: 告警统计
    """
    try:
        start_time = datetime.now() - timedelta(days=days)
        
        # 总告警数
        total_alerts = Alert.query.filter(
            Alert.created_at >= start_time
        ).count()
        
        # 按级别统计
        level_stats = {}
        for level in ['info', 'warning', 'critical']:
            count = Alert.query.filter(
                Alert.created_at >= start_time,
                Alert.level == level
            ).count()
            level_stats[level] = count
        
        # 按类型统计
        type_stats = {}
        type_results = db.session.query(
            Alert.alert_type,
            db.func.count(Alert.id)
        ).filter(
            Alert.created_at >= start_time
        ).group_by(Alert.alert_type).all()
        
        for alert_type, count in type_results:
            type_stats[alert_type] = count
        
        # 解决率
        resolved_count = Alert.query.filter(
            Alert.created_at >= start_time,
            Alert.resolved == True
        ).count()
        
        resolution_rate = (resolved_count / total_alerts) if total_alerts > 0 else 0
        
        return {
            'total_alerts': total_alerts,
            'level_distribution': level_stats,
            'type_distribution': type_stats,
            'resolution_rate': resolution_rate,
            'resolved_count': resolved_count,
            'active_count': total_alerts - resolved_count,
            'period_days': days
        }
        
    except Exception as e:
        logger.error(f"获取告警统计失败: {str(e)}")
        return {}