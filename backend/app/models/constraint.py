# -*- coding: utf-8 -*-
"""
约束条件数据模型
定义优化约束条件的数据结构
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, JSON
from sqlalchemy.ext.hybrid import hybrid_property

from app import db


class OptimizationConstraints(db.Model):
    """优化约束条件模型"""
    
    __tablename__ = 'optimization_constraints'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, comment='约束名称')
    description = Column(Text, comment='约束描述')
    
    # 基础约束
    waste_threshold = Column(Float, default=100.0, comment='废料阈值(mm)')
    expected_loss_rate = Column(Float, default=5.0, comment='期望损耗率(%)')
    time_limit = Column(Integer, default=30000, comment='时间限制(ms)')
    
    # 焊接约束
    max_welding_segments = Column(Integer, default=1, comment='最大焊接段数')
    min_segment_length = Column(Float, default=100.0, comment='最小段长(mm)')
    welding_cost_per_joint = Column(Float, default=50.0, comment='每个焊接点成本(元)')
    
    # 材料约束
    material_compatibility = Column(JSON, comment='材料兼容性规则')
    cross_section_compatibility = Column(JSON, comment='截面兼容性规则')
    
    # 质量约束
    min_quality_grade = Column(String(10), default='B', comment='最低质量等级')
    max_defect_rate = Column(Float, default=2.0, comment='最大缺陷率(%)')
    
    # 尺寸约束
    min_length = Column(Float, default=50.0, comment='最小长度(mm)')
    max_length = Column(Float, default=12000.0, comment='最大长度(mm)')
    length_tolerance = Column(Float, default=5.0, comment='长度公差(mm)')
    
    # 数量约束
    max_module_usage = Column(Integer, comment='最大模块使用数量')
    min_utilization_rate = Column(Float, default=85.0, comment='最小利用率(%)')
    
    # 成本约束
    max_total_cost = Column(Float, comment='最大总成本(元)')
    max_cost_per_unit = Column(Float, comment='最大单位成本(元/mm)')
    
    # 环境约束
    scenario = Column(String(50), default='default', comment='应用场景')
    priority_weights = Column(JSON, comment='优先级权重配置')
    
    # 高级约束
    custom_rules = Column(JSON, comment='自定义规则')
    validation_rules = Column(JSON, comment='验证规则')
    
    # 状态信息
    is_active = Column(Boolean, default=True, comment='是否启用')
    is_default = Column(Boolean, default=False, comment='是否默认约束')
    
    # 元数据
    created_by = Column(String(100), comment='创建者')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @hybrid_property
    def constraint_summary(self) -> Dict[str, Any]:
        """约束摘要"""
        return {
            'waste_threshold': self.waste_threshold,
            'expected_loss_rate': self.expected_loss_rate,
            'max_welding_segments': self.max_welding_segments,
            'min_segment_length': self.min_segment_length,
            'min_utilization_rate': self.min_utilization_rate
        }
    
    def validate_design_steel(self, design_steel: Dict[str, Any]) -> Dict[str, Any]:
        """验证设计钢材是否满足约束"""
        violations = []
        warnings = []
        
        length = design_steel.get('length', 0)
        quantity = design_steel.get('quantity', 0)
        
        # 长度约束检查
        if length < self.min_length:
            violations.append(f'长度 {length}mm 小于最小长度 {self.min_length}mm')
        
        if length > self.max_length:
            violations.append(f'长度 {length}mm 超过最大长度 {self.max_length}mm')
        
        # 数量约束检查
        if quantity <= 0:
            violations.append('数量必须大于0')
        
        # 材料兼容性检查
        if self.material_compatibility:
            material_grade = design_steel.get('material_grade')
            if material_grade and material_grade not in self.material_compatibility.get('allowed_grades', []):
                warnings.append(f'材质等级 {material_grade} 可能不兼容')
        
        return {
            'is_valid': len(violations) == 0,
            'violations': violations,
            'warnings': warnings
        }
    
    def validate_module_steel(self, module_steel: Dict[str, Any]) -> Dict[str, Any]:
        """验证模块钢材是否满足约束"""
        violations = []
        warnings = []
        
        length = module_steel.get('length', 0)
        quality_grade = module_steel.get('quality_grade', 'A')
        
        # 长度约束检查
        if length < self.min_length:
            violations.append(f'模块长度 {length}mm 小于最小长度 {self.min_length}mm')
        
        # 质量等级检查
        quality_levels = {'A': 4, 'B': 3, 'C': 2, 'D': 1}
        min_level = quality_levels.get(self.min_quality_grade, 3)
        current_level = quality_levels.get(quality_grade, 4)
        
        if current_level < min_level:
            violations.append(f'质量等级 {quality_grade} 低于最低要求 {self.min_quality_grade}')
        
        return {
            'is_valid': len(violations) == 0,
            'violations': violations,
            'warnings': warnings
        }
    
    def validate_solution(self, solution: Dict[str, Any]) -> Dict[str, Any]:
        """验证解决方案是否满足约束"""
        violations = []
        warnings = []
        
        waste_length = solution.get('waste_length', 0)
        cut_length = solution.get('cut_length', 0)
        welding_segments = solution.get('welding_segments', 1)
        
        # 废料约束检查
        if waste_length > self.waste_threshold:
            violations.append(f'废料长度 {waste_length}mm 超过阈值 {self.waste_threshold}mm')
        
        # 焊接约束检查
        if welding_segments > self.max_welding_segments:
            violations.append(f'焊接段数 {welding_segments} 超过最大允许 {self.max_welding_segments}')
        
        # 利用率检查
        if cut_length > 0:
            utilization_rate = ((cut_length - waste_length) / cut_length) * 100
            if utilization_rate < self.min_utilization_rate:
                warnings.append(f'利用率 {utilization_rate:.2f}% 低于最低要求 {self.min_utilization_rate}%')
        
        return {
            'is_valid': len(violations) == 0,
            'violations': violations,
            'warnings': warnings
        }
    
    def get_algorithm_config(self) -> Dict[str, Any]:
        """获取算法配置"""
        return {
            'time_limit': self.time_limit,
            'waste_threshold': self.waste_threshold,
            'expected_loss_rate': self.expected_loss_rate,
            'max_welding_segments': self.max_welding_segments,
            'min_segment_length': self.min_segment_length,
            'min_utilization_rate': self.min_utilization_rate,
            'priority_weights': self.priority_weights or {
                'waste_minimization': 0.4,
                'cost_optimization': 0.3,
                'utilization_maximization': 0.3
            }
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'waste_threshold': self.waste_threshold,
            'expected_loss_rate': self.expected_loss_rate,
            'time_limit': self.time_limit,
            'max_welding_segments': self.max_welding_segments,
            'min_segment_length': self.min_segment_length,
            'welding_cost_per_joint': self.welding_cost_per_joint,
            'material_compatibility': self.material_compatibility,
            'cross_section_compatibility': self.cross_section_compatibility,
            'min_quality_grade': self.min_quality_grade,
            'max_defect_rate': self.max_defect_rate,
            'min_length': self.min_length,
            'max_length': self.max_length,
            'length_tolerance': self.length_tolerance,
            'max_module_usage': self.max_module_usage,
            'min_utilization_rate': self.min_utilization_rate,
            'max_total_cost': self.max_total_cost,
            'max_cost_per_unit': self.max_cost_per_unit,
            'scenario': self.scenario,
            'priority_weights': self.priority_weights,
            'custom_rules': self.custom_rules,
            'validation_rules': self.validation_rules,
            'is_active': self.is_active,
            'is_default': self.is_default,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'constraint_summary': self.constraint_summary
        }
    
    @classmethod
    def get_default_constraints(cls) -> 'OptimizationConstraints':
        """获取默认约束条件"""
        return cls.query.filter_by(is_default=True, is_active=True).first()
    
    @classmethod
    def create_default(cls) -> 'OptimizationConstraints':
        """创建默认约束条件"""
        default_constraints = cls(
            name='默认约束条件',
            description='系统默认的优化约束条件',
            waste_threshold=100.0,
            expected_loss_rate=5.0,
            time_limit=30000,
            max_welding_segments=1,
            min_segment_length=100.0,
            welding_cost_per_joint=50.0,
            min_quality_grade='B',
            max_defect_rate=2.0,
            min_length=50.0,
            max_length=12000.0,
            length_tolerance=5.0,
            min_utilization_rate=85.0,
            scenario='default',
            priority_weights={
                'waste_minimization': 0.4,
                'cost_optimization': 0.3,
                'utilization_maximization': 0.3
            },
            is_active=True,
            is_default=True,
            created_by='system'
        )
        
        db.session.add(default_constraints)
        db.session.commit()
        return default_constraints
    
    def __repr__(self):
        return f'<OptimizationConstraints {self.name}: 废料阈值{self.waste_threshold}mm>'