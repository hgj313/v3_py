# -*- coding: utf-8 -*-
"""
文件记录模型
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, BigInteger, ForeignKey
from sqlalchemy.orm import relationship

from app import db


class FileRecord(db.Model):
    """
    文件记录模型
    """
    __tablename__ = 'file_records'
    
    id = Column(Integer, primary_key=True)
    file_id = Column(String(50), unique=True, nullable=False, comment='文件唯一标识')
    filename = Column(String(255), nullable=False)  # 存储的文件名
    original_filename = Column(String(255), nullable=False)  # 原始文件名
    file_path = Column(String(500), nullable=False)  # 文件路径
    file_size = Column(BigInteger, nullable=False)  # 文件大小（字节）
    file_type = Column(String(100))  # MIME类型
    upload_type = Column(String(50), nullable=False)  # 上传类型：design_steel_import, module_steel_import等
    status = Column(String(20), nullable=False, default='uploaded')  # uploaded, processing, processed, failed
    uploaded_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    processed_at = Column(DateTime)  # 处理完成时间
    error_message = Column(String(500))  # 错误信息
    file_metadata = Column(String(1000))  # JSON格式的元数据
    
    def format_file_size(self):
        """
        格式化文件大小
        """
        size = self.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
    
    def to_dict(self):
        """
        转换为字典
        """
        return {
            'id': self.id,
            'filename': self.filename,
            'original_filename': self.original_filename,
            'file_path': self.file_path,
            'file_size': self.file_size,
            'formatted_size': self.format_file_size(),
            'file_type': self.file_type,
            'upload_type': self.upload_type,
            'status': self.status,
            'uploaded_by': self.uploaded_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'processed_at': self.processed_at.isoformat() if self.processed_at else None,
            'error_message': self.error_message
        }
    
    def __repr__(self):
        return f'<FileRecord {self.original_filename}>'