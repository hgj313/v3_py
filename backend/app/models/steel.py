# -*- coding: utf-8 -*-
"""
钢材数据模型
定义设计钢材和模块钢材的数据结构
"""

from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.ext.hybrid import hybrid_property

from app import db


class DesignSteel(db.Model):
    """设计钢材模型"""
    
    __tablename__ = 'design_steels'
    
    id = Column(Integer, primary_key=True)
    task_id = Column(String(50), ForeignKey('optimization_tasks.task_id'), nullable=False)
    creator_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    
    # 钢材基本信息
    name = Column(String(200), comment='钢材名称')
    specification = Column(String(100), nullable=False, comment='规格')
    cross_section = Column(String(50), nullable=False, comment='截面')
    length = Column(Float, nullable=False, comment='长度(mm)')
    width = Column(Float, comment='宽度(mm)')
    thickness = Column(Float, comment='厚度(mm)')
    quantity = Column(Integer, nullable=False, comment='数量')
    
    # 钢材属性
    material_type = Column(String(50), comment='材料类型')
    material_grade = Column(String(50), comment='材质等级')
    weight_per_meter = Column(Float, comment='每米重量(kg/m)')
    unit_price = Column(Float, comment='单价(元/吨)')
    
    # 约束条件
    max_welding_segments = Column(Integer, default=1, comment='最大焊接段数')
    min_segment_length = Column(Float, default=100, comment='最小段长(mm)')
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True, comment='删除时间')
    
    # 关系
    task = relationship('OptimizationTask', back_populates='design_steels')
    solutions = relationship('OptimizationSolution', back_populates='design_steel')
    
    @hybrid_property
    def total_length(self) -> float:
        """总长度"""
        return self.length * self.quantity
    
    @hybrid_property
    def total_weight(self) -> float:
        """总重量(kg)"""
        if self.weight_per_meter:
            return (self.length / 1000) * self.quantity * self.weight_per_meter
        return 0.0
    
    @hybrid_property
    def total_cost(self) -> float:
        """总成本(元)"""
        if self.unit_price and self.weight_per_meter:
            return self.total_weight * (self.unit_price / 1000)  # 转换为元/kg
        return 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'task_id': self.task_id,
            'specification': self.specification,
            'cross_section': self.cross_section,
            'length': self.length,
            'quantity': self.quantity,
            'material_grade': self.material_grade,
            'weight_per_meter': self.weight_per_meter,
            'unit_price': self.unit_price,
            'max_welding_segments': self.max_welding_segments,
            'min_segment_length': self.min_segment_length,
            'total_length': self.total_length,
            'total_weight': self.total_weight,
            'total_cost': self.total_cost,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<DesignSteel {self.specification}-{self.cross_section}: {self.length}mm x {self.quantity}>'


class ModuleSteel(db.Model):
    """模块钢材模型(原材料库存)"""
    
    __tablename__ = 'module_steels'
    
    id = Column(Integer, primary_key=True)
    task_id = Column(String(50), ForeignKey('optimization_tasks.task_id'), nullable=False)
    creator_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    
    # 钢材基本信息
    specification = Column(String(100), nullable=False, comment='规格')
    cross_section = Column(String(50), nullable=False, comment='截面')
    length = Column(Float, nullable=False, comment='长度(mm)')
    quantity = Column(Integer, nullable=False, comment='数量')
    
    # 钢材属性
    material_type = Column(String(50), comment='材料类型')
    material_grade = Column(String(50), comment='材质等级')
    weight_per_meter = Column(Float, comment='每米重量(kg/m)')
    unit_price = Column(Float, comment='单价(元/吨)')
    
    # 库存信息
    supplier = Column(String(200), comment='供应商')
    batch_number = Column(String(100), comment='批次号')
    purchase_date = Column(DateTime, comment='采购日期')
    
    # 使用状态
    available_quantity = Column(Integer, comment='可用数量')
    reserved_quantity = Column(Integer, default=0, comment='预留数量')
    used_quantity = Column(Integer, default=0, comment='已使用数量')
    
    # 质量信息
    quality_grade = Column(String(20), default='A', comment='质量等级')
    is_active = Column(Boolean, default=True, comment='是否启用')
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True, comment='删除时间')

    # 关系
    task = relationship('OptimizationTask', back_populates='module_steels')
    solutions = relationship('OptimizationSolution', back_populates='module_steel')
    
    @hybrid_property
    def total_length(self) -> float:
        """总长度"""
        return self.length * self.quantity
    
    @hybrid_property
    def available_length(self) -> float:
        """可用总长度"""
        available_qty = self.available_quantity or self.quantity
        return self.length * available_qty
    
    @hybrid_property
    def total_weight(self) -> float:
        """总重量(kg)"""
        if self.weight_per_meter:
            return (self.length / 1000) * self.quantity * self.weight_per_meter
        return 0.0
    
    @hybrid_property
    def utilization_rate(self) -> float:
        """利用率"""
        if self.quantity > 0:
            return (self.used_quantity / self.quantity) * 100
        return 0.0
    
    def reserve(self, quantity: int) -> bool:
        """预留库存"""
        available = (self.available_quantity or self.quantity) - self.reserved_quantity
        if available >= quantity:
            self.reserved_quantity += quantity
            return True
        return False
    
    def release_reservation(self, quantity: int) -> bool:
        """释放预留"""
        if self.reserved_quantity >= quantity:
            self.reserved_quantity -= quantity
            return True
        return False
    
    def consume(self, quantity: int) -> bool:
        """消耗库存"""
        if self.reserved_quantity >= quantity:
            self.reserved_quantity -= quantity
            self.used_quantity += quantity
            return True
        return False
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'task_id': self.task_id,
            'specification': self.specification,
            'cross_section': self.cross_section,
            'length': self.length,
            'quantity': self.quantity,
            'material_grade': self.material_grade,
            'weight_per_meter': self.weight_per_meter,
            'unit_price': self.unit_price,
            'supplier': self.supplier,
            'batch_number': self.batch_number,
            'purchase_date': self.purchase_date.isoformat() if self.purchase_date else None,
            'available_quantity': self.available_quantity,
            'reserved_quantity': self.reserved_quantity,
            'used_quantity': self.used_quantity,
            'quality_grade': self.quality_grade,
            'is_active': self.is_active,
            'total_length': self.total_length,
            'available_length': self.available_length,
            'total_weight': self.total_weight,
            'utilization_rate': self.utilization_rate,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<ModuleSteel {self.specification}-{self.cross_section}: {self.length}mm x {self.quantity} (可用:{self.available_quantity or self.quantity})>'