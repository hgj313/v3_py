# -*- coding: utf-8 -*-
"""
用户模型
"""

from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.orm import relationship

from app import db


class User(db.Model):
    """
    用户模型
    """
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(80), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default='user')  # user, admin
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime)
    profile = Column(Text)  # JSON格式的用户配置信息
    
    # 关系
    design_steels = relationship('DesignSteel', backref='creator', lazy='dynamic')
    module_steels = relationship('ModuleSteel', backref='creator', lazy='dynamic')
    remainders = relationship('Remainder', backref='creator', lazy='dynamic')
    optimization_tasks = relationship('OptimizationTask', backref='creator', lazy='dynamic')
    file_records = relationship('FileRecord', foreign_keys='FileRecord.uploaded_by', backref='uploader', lazy='dynamic')
    
    def set_password(self, password):
        """
        设置密码
        """
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """
        检查密码
        """
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        """
        检查是否为管理员
        """
        return self.role == 'admin'
    
    def to_dict(self):
        """
        转换为字典
        """
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }
    
    def __repr__(self):
        return f'<User {self.username}>'