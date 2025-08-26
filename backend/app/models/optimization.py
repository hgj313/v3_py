# -*- coding: utf-8 -*-
"""
优化任务数据模型
定义优化任务、结果和解决方案的数据结构
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.ext.hybrid import hybrid_property
from enum import Enum

from app import db


class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = 'pending'          # 等待中
    RUNNING = 'running'          # 运行中
    COMPLETED = 'completed'      # 已完成
    FAILED = 'failed'           # 失败
    CANCELLED = 'cancelled'      # 已取消


class OptimizationTask(db.Model):
    """优化任务模型"""
    
    __tablename__ = 'optimization_tasks'
    
    id = Column(Integer, primary_key=True)
    task_id = Column(String(50), unique=True, nullable=False, comment='任务唯一标识')
    display_id = Column(String(20), nullable=False, comment='显示ID')
    creator_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    
    # 任务基本信息
    name = Column(String(200), comment='任务名称')
    description = Column(Text, comment='任务描述')
    status = Column(String(20), default=TaskStatus.PENDING.value, comment='任务状态')
    
    # 任务配置
    constraints = Column(JSON, comment='约束条件配置')
    algorithm_config = Column(JSON, comment='算法配置')
    
    # 执行信息
    started_at = Column(DateTime, comment='开始时间')
    completed_at = Column(DateTime, comment='完成时间')
    execution_time = Column(Float, comment='执行时间(秒)')
    
    # 进度信息
    progress = Column(Float, default=0.0, comment='进度百分比')
    current_step = Column(String(100), comment='当前步骤')
    total_steps = Column(Integer, comment='总步骤数')
    
    # 结果统计
    total_design_length = Column(Float, comment='设计总长度(mm)')
    total_module_length = Column(Float, comment='模块总长度(mm)')
    total_waste_length = Column(Float, comment='总废料长度(mm)')
    waste_rate = Column(Float, comment='废料率(%)')
    cost_savings = Column(Float, comment='成本节约(元)')
    
    # 错误信息
    error_message = Column(Text, comment='错误信息')
    error_details = Column(JSON, comment='错误详情')
    
    # 元数据
    created_by = Column(String(100), comment='创建者')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True, comment='删除时间')
    
    # 关系
    design_steels = relationship('DesignSteel', back_populates='task', cascade='all, delete-orphan')
    module_steels = relationship('ModuleSteel', back_populates='task', cascade='all, delete-orphan')
    results = relationship('OptimizationResult', back_populates='task', cascade='all, delete-orphan')
    
    @hybrid_property
    def is_running(self) -> bool:
        """是否正在运行"""
        return self.status == TaskStatus.RUNNING.value
    
    @hybrid_property
    def is_completed(self) -> bool:
        """是否已完成"""
        return self.status == TaskStatus.COMPLETED.value
    
    @hybrid_property
    def is_failed(self) -> bool:
        """是否失败"""
        return self.status == TaskStatus.FAILED.value
    
    @hybrid_property
    def duration(self) -> Optional[float]:
        """任务持续时间(秒)"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        elif self.started_at:
            return (datetime.utcnow() - self.started_at).total_seconds()
        return None
    
    def start(self):
        """开始任务"""
        self.status = TaskStatus.RUNNING.value
        self.started_at = datetime.utcnow()
        self.progress = 0.0
    
    def complete(self, results: Dict[str, Any] = None):
        """完成任务"""
        self.status = TaskStatus.COMPLETED.value
        self.completed_at = datetime.utcnow()
        self.progress = 100.0
        
        if results:
            self.total_design_length = results.get('total_design_length')
            self.total_module_length = results.get('total_module_length')
            self.total_waste_length = results.get('total_waste_length')
            self.waste_rate = results.get('waste_rate')
            self.cost_savings = results.get('cost_savings')
        
        if self.started_at:
            self.execution_time = (self.completed_at - self.started_at).total_seconds()
    
    def fail(self, error_message: str, error_details: Dict[str, Any] = None):
        """任务失败"""
        self.status = TaskStatus.FAILED.value
        self.completed_at = datetime.utcnow()
        self.error_message = error_message
        self.error_details = error_details
        
        if self.started_at:
            self.execution_time = (self.completed_at - self.started_at).total_seconds()
    
    def cancel(self):
        """取消任务"""
        self.status = TaskStatus.CANCELLED.value
        self.completed_at = datetime.utcnow()
        
        if self.started_at:
            self.execution_time = (self.completed_at - self.started_at).total_seconds()
    
    def update_progress(self, progress: float, current_step: str = None):
        """更新进度"""
        self.progress = min(100.0, max(0.0, progress))
        if current_step:
            self.current_step = current_step
        self.updated_at = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'task_id': self.task_id,
            'display_id': self.display_id,
            'name': self.name,
            'description': self.description,
            'status': self.status,
            'constraints': self.constraints,
            'algorithm_config': self.algorithm_config,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'execution_time': self.execution_time,
            'progress': self.progress,
            'current_step': self.current_step,
            'total_steps': self.total_steps,
            'total_design_length': self.total_design_length,
            'total_module_length': self.total_module_length,
            'total_waste_length': self.total_waste_length,
            'waste_rate': self.waste_rate,
            'cost_savings': self.cost_savings,
            'error_message': self.error_message,
            'error_details': self.error_details,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'duration': self.duration
        }
    
    def __repr__(self):
        return f'<OptimizationTask {self.display_id}: {self.status}>'


class OptimizationResult(db.Model):
    """优化结果模型"""
    
    __tablename__ = 'optimization_results'
    
    id = Column(Integer, primary_key=True)
    task_id = Column(String(50), ForeignKey('optimization_tasks.task_id'), nullable=False)
    
    # 结果统计
    total_design_count = Column(Integer, comment='设计钢材总数')
    total_design_length = Column(Float, comment='设计总长度(mm)')
    total_module_count = Column(Integer, comment='模块钢材总数')
    total_module_length = Column(Float, comment='模块总长度(mm)')
    
    # 优化效果
    used_module_count = Column(Integer, comment='使用的模块数量')
    used_module_length = Column(Float, comment='使用的模块长度(mm)')
    total_waste_length = Column(Float, comment='总废料长度(mm)')
    waste_rate = Column(Float, comment='废料率(%)')
    
    # 成本分析
    total_cost = Column(Float, comment='总成本(元)')
    material_cost = Column(Float, comment='材料成本(元)')
    processing_cost = Column(Float, comment='加工成本(元)')
    cost_savings = Column(Float, comment='成本节约(元)')
    
    # 质量指标
    solution_quality = Column(Float, comment='解决方案质量评分')
    constraint_violations = Column(Integer, default=0, comment='约束违反次数')
    
    # 详细结果
    solutions_data = Column(JSON, comment='详细解决方案数据')
    statistics = Column(JSON, comment='统计信息')
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    task = relationship('OptimizationTask', back_populates='results')
    solutions = relationship('OptimizationSolution', back_populates='result', cascade='all, delete-orphan')
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'task_id': self.task_id,
            'total_design_count': self.total_design_count,
            'total_design_length': self.total_design_length,
            'total_module_count': self.total_module_count,
            'total_module_length': self.total_module_length,
            'used_module_count': self.used_module_count,
            'used_module_length': self.used_module_length,
            'total_waste_length': self.total_waste_length,
            'waste_rate': self.waste_rate,
            'total_cost': self.total_cost,
            'material_cost': self.material_cost,
            'processing_cost': self.processing_cost,
            'cost_savings': self.cost_savings,
            'solution_quality': self.solution_quality,
            'constraint_violations': self.constraint_violations,
            'solutions_data': self.solutions_data,
            'statistics': self.statistics,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<OptimizationResult {self.task_id}: 废料率{self.waste_rate:.2f}%>'


class OptimizationSolution(db.Model):
    """优化解决方案模型"""
    
    __tablename__ = 'optimization_solutions'
    
    id = Column(Integer, primary_key=True)
    result_id = Column(Integer, ForeignKey('optimization_results.id'), nullable=False)
    design_steel_id = Column(Integer, ForeignKey('design_steels.id'), nullable=False)
    module_steel_id = Column(Integer, ForeignKey('module_steels.id'), nullable=False)
    
    # 切割方案
    cut_length = Column(Float, nullable=False, comment='切割长度(mm)')
    cut_position = Column(Float, default=0.0, comment='切割位置(mm)')
    waste_length = Column(Float, default=0.0, comment='废料长度(mm)')
    
    # 焊接信息
    welding_segments = Column(Integer, default=1, comment='焊接段数')
    welding_positions = Column(JSON, comment='焊接位置')
    welding_cost = Column(Float, default=0.0, comment='焊接成本(元)')
    
    # 质量信息
    quality_score = Column(Float, comment='质量评分')
    is_optimal = Column(Boolean, default=False, comment='是否最优解')
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    result = relationship('OptimizationResult', back_populates='solutions')
    design_steel = relationship('DesignSteel', back_populates='solutions')
    module_steel = relationship('ModuleSteel', back_populates='solutions')
    
    @hybrid_property
    def utilization_rate(self) -> float:
        """利用率"""
        if self.cut_length > 0:
            return ((self.cut_length - self.waste_length) / self.cut_length) * 100
        return 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id,
            'result_id': self.result_id,
            'design_steel_id': self.design_steel_id,
            'module_steel_id': self.module_steel_id,
            'cut_length': self.cut_length,
            'cut_position': self.cut_position,
            'waste_length': self.waste_length,
            'welding_segments': self.welding_segments,
            'welding_positions': self.welding_positions,
            'welding_cost': self.welding_cost,
            'quality_score': self.quality_score,
            'is_optimal': self.is_optimal,
            'utilization_rate': self.utilization_rate,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<OptimizationSolution 设计{self.design_steel_id} -> 模块{self.module_steel_id}: {self.cut_length}mm>'