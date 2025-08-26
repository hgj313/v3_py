# -*- coding: utf-8 -*-
"""
余料数据模型
定义余料管理的数据结构
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.ext.hybrid import hybrid_property
from enum import Enum

from app import db


class RemainderStatus(Enum):
    """余料状态枚举"""
    AVAILABLE = 'available'      # 可用
    RESERVED = 'reserved'        # 预留
    USED = 'used'               # 已使用
    WASTE = 'waste'             # 废料
    RECYCLED = 'recycled'       # 已回收


class RemainderCategory(Enum):
    """余料分类枚举"""
    USABLE = 'usable'           # 可用余料
    SHORT = 'short'             # 短料
    WASTE = 'waste'             # 废料
    DEFECTIVE = 'defective'     # 缺陷料


class Remainder(db.Model):
    """余料模型"""
    
    __tablename__ = 'remainders'
    
    id = Column(Integer, primary_key=True)
    remainder_id = Column(String(50), unique=True, nullable=False, comment='余料唯一标识')
    display_id = Column(String(20), nullable=False, comment='显示ID')
    creator_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    
    # 来源信息
    source_task_id = Column(String(50), comment='来源任务ID')
    source_module_id = Column(Integer, ForeignKey('module_steels.id'), comment='来源模块ID')
    parent_remainder_id = Column(String(50), ForeignKey('remainders.remainder_id'), comment='父余料ID')
    
    # 基本信息
    specification = Column(String(100), nullable=False, comment='规格')
    cross_section = Column(String(50), nullable=False, comment='截面')
    length = Column(Float, nullable=False, comment='长度(mm)')
    original_length = Column(Float, comment='原始长度(mm)')
    
    # 材料属性
    material_type = Column(String(50), comment='材料类型')
    material_grade = Column(String(50), comment='材质等级')
    weight_per_meter = Column(Float, comment='每米重量(kg/m)')
    quality_grade = Column(String(20), default='A', comment='质量等级')
    
    # 状态信息
    status = Column(String(20), default=RemainderStatus.AVAILABLE.value, comment='状态')
    category = Column(String(20), default=RemainderCategory.USABLE.value, comment='分类')
    
    # 位置信息
    location = Column(String(200), comment='存放位置')
    warehouse = Column(String(100), comment='仓库')
    shelf_number = Column(String(50), comment='货架号')
    
    # 使用信息
    usage_count = Column(Integer, default=0, comment='使用次数')
    last_used_at = Column(DateTime, comment='最后使用时间')
    reserved_by = Column(String(100), comment='预留者')
    reserved_at = Column(DateTime, comment='预留时间')
    
    # 质量信息
    defect_description = Column(Text, comment='缺陷描述')
    surface_condition = Column(String(50), comment='表面状况')
    straightness = Column(Float, comment='直线度(mm/m)')
    
    # 成本信息
    original_cost = Column(Float, comment='原始成本(元)')
    current_value = Column(Float, comment='当前价值(元)')
    depreciation_rate = Column(Float, default=0.1, comment='折旧率')
    
    # 处理信息
    processing_required = Column(Boolean, default=False, comment='是否需要加工')
    processing_notes = Column(Text, comment='加工说明')
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True, comment='删除时间')
    
    # 关系
    source_module = relationship('ModuleSteel', foreign_keys=[source_module_id])
    parent_remainder = relationship('Remainder', remote_side=[remainder_id])
    child_remainders = relationship('Remainder', remote_side=[parent_remainder_id], overlaps="parent_remainder")
    
    @hybrid_property
    def is_available(self) -> bool:
        """是否可用"""
        return self.status == RemainderStatus.AVAILABLE.value
    
    @hybrid_property
    def is_usable(self) -> bool:
        """是否可使用"""
        return (self.category == RemainderCategory.USABLE.value and 
                self.status == RemainderStatus.AVAILABLE.value and
                self.length >= 100)  # 最小可用长度
    
    @hybrid_property
    def is_waste(self) -> bool:
        """是否为废料"""
        return (self.category == RemainderCategory.WASTE.value or 
                self.status == RemainderStatus.WASTE.value)
    
    @hybrid_property
    def utilization_potential(self) -> float:
        """利用潜力评分(0-100)"""
        score = 0.0
        
        # 长度评分 (40%)
        if self.length >= 1000:
            score += 40
        elif self.length >= 500:
            score += 30
        elif self.length >= 200:
            score += 20
        elif self.length >= 100:
            score += 10
        
        # 质量评分 (30%)
        quality_scores = {'A': 30, 'B': 25, 'C': 15, 'D': 5}
        score += quality_scores.get(self.quality_grade, 0)
        
        # 使用历史评分 (20%)
        if self.usage_count == 0:
            score += 20
        elif self.usage_count <= 2:
            score += 15
        elif self.usage_count <= 5:
            score += 10
        else:
            score += 5
        
        # 状态评分 (10%)
        if self.status == RemainderStatus.AVAILABLE.value:
            score += 10
        elif self.status == RemainderStatus.RESERVED.value:
            score += 5
        
        return min(100.0, score)
    
    @hybrid_property
    def total_weight(self) -> float:
        """总重量(kg)"""
        if self.weight_per_meter:
            return (self.length / 1000) * self.weight_per_meter
        return 0.0
    
    @hybrid_property
    def estimated_value(self) -> float:
        """估算价值"""
        if not self.current_value and self.original_cost:
            # 基于折旧率计算当前价值
            depreciation = self.original_cost * self.depreciation_rate * (self.usage_count + 1)
            return max(0, self.original_cost - depreciation)
        return self.current_value or 0.0
    
    def reserve(self, reserved_by: str) -> bool:
        """预留余料"""
        if self.status == RemainderStatus.AVAILABLE.value:
            self.status = RemainderStatus.RESERVED.value
            self.reserved_by = reserved_by
            self.reserved_at = datetime.utcnow()
            return True
        return False
    
    def release_reservation(self) -> bool:
        """释放预留"""
        if self.status == RemainderStatus.RESERVED.value:
            self.status = RemainderStatus.AVAILABLE.value
            self.reserved_by = None
            self.reserved_at = None
            return True
        return False
    
    def use(self, used_length: float = None) -> bool:
        """使用余料"""
        if self.status in [RemainderStatus.AVAILABLE.value, RemainderStatus.RESERVED.value]:
            if used_length and used_length < self.length:
                # 部分使用，创建新的余料记录
                remaining_length = self.length - used_length
                if remaining_length >= 50:  # 最小余料长度
                    self._create_child_remainder(remaining_length)
                self.length = used_length
            
            self.status = RemainderStatus.USED.value
            self.usage_count += 1
            self.last_used_at = datetime.utcnow()
            self.reserved_by = None
            self.reserved_at = None
            return True
        return False
    
    def mark_as_waste(self, reason: str = None) -> bool:
        """标记为废料"""
        if self.status != RemainderStatus.USED.value:
            self.status = RemainderStatus.WASTE.value
            self.category = RemainderCategory.WASTE.value
            if reason:
                self.defect_description = reason
            return True
        return False
    
    def recycle(self) -> bool:
        """回收余料"""
        if self.status == RemainderStatus.WASTE.value:
            self.status = RemainderStatus.RECYCLED.value
            return True
        return False
    
    def _create_child_remainder(self, remaining_length: float):
        """创建子余料记录"""
        child_remainder = Remainder(
            remainder_id=self._generate_remainder_id(),
            display_id=self._generate_display_id(),
            parent_remainder_id=self.remainder_id,
            specification=self.specification,
            cross_section=self.cross_section,
            length=remaining_length,
            original_length=self.original_length,
            material_grade=self.material_grade,
            weight_per_meter=self.weight_per_meter,
            quality_grade=self.quality_grade,
            location=self.location,
            warehouse=self.warehouse,
            original_cost=self.original_cost * (remaining_length / self.length) if self.original_cost else None
        )
        
        db.session.add(child_remainder)
    
    def _generate_remainder_id(self) -> str:
        """生成余料ID"""
        import uuid
        return f"R{datetime.now().strftime('%Y%m%d')}{str(uuid.uuid4())[:8].upper()}"
    
    def _generate_display_id(self) -> str:
        """生成显示ID"""
        # 简化的显示ID生成逻辑
        count = db.session.query(Remainder).count()
        return f"R{count + 1:04d}"
    
    def update_quality_assessment(self, quality_data: Dict[str, Any]):
        """更新质量评估"""
        if 'quality_grade' in quality_data:
            self.quality_grade = quality_data['quality_grade']
        
        if 'surface_condition' in quality_data:
            self.surface_condition = quality_data['surface_condition']
        
        if 'straightness' in quality_data:
            self.straightness = quality_data['straightness']
        
        if 'defect_description' in quality_data:
            self.defect_description = quality_data['defect_description']
        
        # 根据质量评估更新分类
        if self.quality_grade in ['D'] or self.defect_description:
            self.category = RemainderCategory.DEFECTIVE.value
        elif self.length < 200:
            self.category = RemainderCategory.SHORT.value
        else:
            self.category = RemainderCategory.USABLE.value
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'remainder_id': self.remainder_id,
            'display_id': self.display_id,
            'source_task_id': self.source_task_id,
            'source_module_id': self.source_module_id,
            'parent_remainder_id': self.parent_remainder_id,
            'specification': self.specification,
            'cross_section': self.cross_section,
            'length': self.length,
            'original_length': self.original_length,
            'material_grade': self.material_grade,
            'weight_per_meter': self.weight_per_meter,
            'quality_grade': self.quality_grade,
            'status': self.status,
            'category': self.category,
            'location': self.location,
            'warehouse': self.warehouse,
            'shelf_number': self.shelf_number,
            'usage_count': self.usage_count,
            'last_used_at': self.last_used_at.isoformat() if self.last_used_at else None,
            'reserved_by': self.reserved_by,
            'reserved_at': self.reserved_at.isoformat() if self.reserved_at else None,
            'defect_description': self.defect_description,
            'surface_condition': self.surface_condition,
            'straightness': self.straightness,
            'original_cost': self.original_cost,
            'current_value': self.current_value,
            'estimated_value': self.estimated_value,
            'depreciation_rate': self.depreciation_rate,
            'processing_required': self.processing_required,
            'processing_notes': self.processing_notes,
            'is_available': self.is_available,
            'is_usable': self.is_usable,
            'is_waste': self.is_waste,
            'utilization_potential': self.utilization_potential,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def find_suitable_remainders(cls, specification: str, cross_section: str, 
                               required_length: float, quantity: int = 1) -> List['Remainder']:
        """查找合适的余料"""
        return cls.query.filter(
            cls.specification == specification,
            cls.cross_section == cross_section,
            cls.length >= required_length,
            cls.status == RemainderStatus.AVAILABLE.value,
            cls.category.in_([RemainderCategory.USABLE.value, RemainderCategory.SHORT.value])
        ).order_by(
            cls.length.asc(),  # 优先使用长度接近的
            cls.utilization_potential.desc()  # 然后按利用潜力排序
        ).limit(quantity * 2).all()  # 返回足够的候选
    
    def __repr__(self):
        return f'<Remainder {self.display_id}: {self.specification}-{self.cross_section} {self.length}mm ({self.status})>'