# -*- coding: utf-8 -*-
"""
系统相关模型
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Float, Text, Boolean, ForeignKey
from sqlalchemy.orm import relationship

from app import db


class Constraint(db.Model):
    """
    约束条件模型
    """
    __tablename__ = 'constraints'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    constraint_type = Column(String(50), nullable=False)  # min_length, max_length, material_type等
    target_type = Column(String(50), nullable=False)  # design_steel, module_steel, remainder
    parameters = Column(Text)  # JSON格式的参数
    is_active = Column(Boolean, nullable=False, default=True)
    created_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    description = Column(Text)
    
    def to_dict(self):
        """
        转换为字典
        """
        return {
            'id': self.id,
            'name': self.name,
            'constraint_type': self.constraint_type,
            'target_type': self.target_type,
            'parameters': self.parameters,
            'is_active': self.is_active,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'description': self.description
        }
    
    def __repr__(self):
        return f'<Constraint {self.name}>'


class SystemMetric(db.Model):
    """
    系统指标模型
    """
    __tablename__ = 'system_metrics'
    
    id = Column(Integer, primary_key=True)
    metric_type = Column(String(50), nullable=False)  # system_performance, optimization_stats等
    cpu_usage = Column(Float)  # CPU使用率
    memory_usage = Column(Float)  # 内存使用率
    disk_usage = Column(Float)  # 磁盘使用率
    network_io = Column(Float)  # 网络IO
    load_average = Column(Float)  # 系统负载
    active_connections = Column(Integer)  # 活跃连接数
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)
    extra_data = Column(Text)  # JSON格式的额外数据
    
    def to_dict(self):
        """
        转换为字典
        """
        return {
            'id': self.id,
            'metric_type': self.metric_type,
            'cpu_usage': self.cpu_usage,
            'memory_usage': self.memory_usage,
            'disk_usage': self.disk_usage,
            'network_io': self.network_io,
            'load_average': self.load_average,
            'active_connections': self.active_connections,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }
    
    def __repr__(self):
        return f'<SystemMetric {self.metric_type} at {self.timestamp}>'


class AlertRecord(db.Model):
    """
    告警记录模型
    """
    __tablename__ = 'alert_records'
    
    id = Column(Integer, primary_key=True)
    alert_type = Column(String(50), nullable=False)  # system_error, performance_warning等
    severity = Column(String(20), nullable=False)  # low, medium, high, critical
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    source = Column(String(100))  # 告警来源
    status = Column(String(20), nullable=False, default='active')  # active, acknowledged, resolved
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    acknowledged_at = Column(DateTime)
    resolved_at = Column(DateTime)
    acknowledged_by = Column(Integer, ForeignKey('users.id'))
    resolved_by = Column(Integer, ForeignKey('users.id'))
    alert_metadata = Column(Text)  # JSON格式的额外数据
    
    def to_dict(self):
        """
        转换为字典
        """
        return {
            'id': self.id,
            'alert_type': self.alert_type,
            'severity': self.severity,
            'title': self.title,
            'message': self.message,
            'source': self.source,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'acknowledged_by': self.acknowledged_by,
            'resolved_by': self.resolved_by
        }
    
    def __repr__(self):
        return f'<AlertRecord {self.title}>'