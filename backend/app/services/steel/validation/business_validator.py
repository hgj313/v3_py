# -*- coding: utf-8 -*-
"""
业务验证器

负责钢材数据的业务规则验证，包括：
- 设计钢材业务规则验证
- 模块钢材业务规则验证
- 使用状态检查
- 预留状态检查
- 余料关联检查
"""

from typing import Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
import logging

from app.models.steel import DesignSteel, ModuleSteel
from app.models.remainder import Remainder
from app.models.optimization import OptimizationTask
from app.core.database import get_db, get_session

logger = logging.getLogger(__name__)

class BusinessValidator:
    """
    业务验证器类
    """
    
    def validate_design_steel_business_rules(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证设计钢材业务规则
        
        Args:
            data: 数据
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        # 设计钢材特定的业务规则
        # 例如：设计钢材通常需要精确的尺寸
        if not data.get('width') or not data.get('thickness'):
            warnings.append({
                'field': 'dimensions',
                'message': '设计钢材建议提供完整的尺寸信息（长度、宽度、厚度）',
                'severity': 'low'
            })
        
        # 设计钢材应该有明确的用途说明
        if not data.get('description') or len(data.get('description', '').strip()) < 10:
            warnings.append({
                'field': 'description',
                'message': '设计钢材建议提供详细的用途说明',
                'severity': 'low'
            })
        
        # 设计钢材的数量通常较小
        quantity = data.get('quantity', 0)
        if quantity > 1000:
            warnings.append({
                'field': 'quantity',
                'message': '设计钢材数量较大，请确认是否正确',
                'severity': 'medium'
            })
        
        return {'errors': errors, 'warnings': warnings}
    
    def validate_module_steel_business_rules(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证模块钢材业务规则
        
        Args:
            data: 数据
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        # 模块钢材特定的业务规则
        # 例如：模块钢材必须有库存信息
        if data.get('total_quantity') is None:
            errors.append({
                'field': 'total_quantity',
                'message': '模块钢材必须设置总数量',
                'severity': 'critical'
            })
        
        if data.get('available_quantity') is None:
            errors.append({
                'field': 'available_quantity',
                'message': '模块钢材必须设置可用数量',
                'severity': 'critical'
            })
        
        # 模块钢材应该有位置信息
        if not data.get('location'):
            warnings.append({
                'field': 'location',
                'message': '模块钢材建议设置存储位置',
                'severity': 'medium'
            })
        
        # 模块钢材的单价应该合理
        unit_price = data.get('unit_price')
        if unit_price and unit_price > 50000:
            warnings.append({
                'field': 'unit_price',
                'message': '模块钢材单价较高，请确认是否正确',
                'severity': 'medium'
            })
        
        return {'errors': errors, 'warnings': warnings}
    
    def check_steel_in_use(self, steel_id: int, steel_type: str) -> Dict[str, Any]:
        """
        检查钢材是否正在使用中
        
        Args:
            steel_id: 钢材ID
            steel_type: 钢材类型
            
        Returns:
            使用状态检查结果
        """
        try:
            db = get_session()
            
            # 检查优化任务中的使用情况
            optimization_usage = self._check_optimization_usage(db, steel_id, steel_type)
            
            # 检查预留状态
            reservation_status = self._check_reservation_status(db, steel_id, steel_type)
            
            # 检查余料关联
            remainder_links = self._check_remainder_links(db, steel_id, steel_type)
            
            in_use = (
                optimization_usage['in_use'] or 
                reservation_status['is_reserved'] or 
                remainder_links['has_links']
            )
            
            return {
                'in_use': in_use,
                'can_delete': not in_use,
                'can_modify': not optimization_usage['in_active_task'],
                'usage_details': {
                    'optimization': optimization_usage,
                    'reservation': reservation_status,
                    'remainder': remainder_links
                },
                'warnings': self._generate_usage_warnings(
                    optimization_usage, reservation_status, remainder_links
                )
            }
            
        except Exception as e:
            logger.error(f"检查钢材使用状态失败: {str(e)}")
            return {
                'in_use': True,  # 安全起见，假设正在使用
                'can_delete': False,
                'can_modify': False,
                'usage_details': {},
                'warnings': [f'检查使用状态时出错: {str(e)}']
            }
    
    def _check_optimization_usage(self, db: Session, steel_id: int, 
                                steel_type: str) -> Dict[str, Any]:
        """
        检查优化任务中的使用情况
        
        Args:
            db: 数据库会话
            steel_id: 钢材ID
            steel_type: 钢材类型
            
        Returns:
            使用情况
        """
        # 查询相关的优化任务
        # 这里简化实现，实际需要根据具体的关联关系查询
        active_tasks = db.query(OptimizationTask).filter(
            OptimizationTask.status.in_(['pending', 'running']),
            OptimizationTask.deleted_at.is_(None)
        ).count()
        
        return {
            'in_use': active_tasks > 0,
            'in_active_task': active_tasks > 0,
            'active_task_count': active_tasks
        }
    
    def _check_reservation_status(self, db: Session, steel_id: int, 
                                steel_type: str) -> Dict[str, Any]:
        """
        检查预留状态
        
        Args:
            db: 数据库会话
            steel_id: 钢材ID
            steel_type: 钢材类型
            
        Returns:
            预留状态
        """
        # 检查是否有预留
        # 这里简化实现
        if steel_type == 'module':
            steel = db.query(ModuleSteel).filter(
                ModuleSteel.id == steel_id,
                ModuleSteel.deleted_at.is_(None)
            ).first()
            
            if steel:
                reserved_qty = steel.reserved_quantity or 0
                return {
                    'is_reserved': reserved_qty > 0,
                    'reserved_quantity': reserved_qty
                }
        
        return {
            'is_reserved': False,
            'reserved_quantity': 0
        }
    
    def _check_remainder_links(self, db: Session, steel_id: int, 
                             steel_type: str) -> Dict[str, Any]:
        """
        检查余料关联
        
        Args:
            db: 数据库会话
            steel_id: 钢材ID
            steel_type: 钢材类型
            
        Returns:
            关联情况
        """
        # 检查是否有关联的余料
        # 这里简化实现
        remainder_count = 0
        if steel_type == 'module':
            remainder_count = db.query(Remainder).filter(
                Remainder.source_steel_id == steel_id,
                Remainder.deleted_at.is_(None)
            ).count()
        
        return {
            'has_links': remainder_count > 0,
            'remainder_count': remainder_count
        }
    
    def _generate_usage_warnings(self, optimization_usage: Dict[str, Any],
                               reservation_status: Dict[str, Any],
                               remainder_links: Dict[str, Any]) -> list:
        """
        生成使用状态警告
        
        Args:
            optimization_usage: 优化任务使用情况
            reservation_status: 预留状态
            remainder_links: 余料关联情况
            
        Returns:
            警告列表
        """
        warnings = []
        
        if optimization_usage['in_active_task']:
            warnings.append('该钢材正在优化任务中使用，无法删除或修改关键信息')
        
        if reservation_status['is_reserved']:
            reserved_qty = reservation_status['reserved_quantity']
            warnings.append(f'该钢材有 {reserved_qty} 单位已被预留')
        
        if remainder_links['has_links']:
            remainder_count = remainder_links['remainder_count']
            warnings.append(f'该钢材关联了 {remainder_count} 个余料记录')
        
        return warnings
    
    def validate_business_constraints(self, data: Dict[str, Any], 
                                    steel_type: str) -> Dict[str, Any]:
        """
        验证业务约束
        
        Args:
            data: 钢材数据
            steel_type: 钢材类型
            
        Returns:
            验证结果
        """
        errors = []
        warnings = []
        
        # 通用业务约束
        # 检查材料类型与尺寸的合理性
        material_type = data.get('material_type', '')
        length = data.get('length', 0)
        width = data.get('width', 0)
        thickness = data.get('thickness', 0)
        
        # 不锈钢材料的厚度限制
        if material_type in ['304', '316', '316L', '321', '310S']:
            if thickness and thickness > 100:
                warnings.append({
                    'field': 'thickness',
                    'message': '不锈钢材料厚度较大，请确认规格是否正确',
                    'severity': 'medium'
                })
        
        # 碳钢材料的长度建议
        if material_type in ['Q235', 'Q345', 'Q390', 'Q420', 'Q460']:
            if length and length > 12000:
                warnings.append({
                    'field': 'length',
                    'message': '碳钢材料长度较大，建议确认运输和加工条件',
                    'severity': 'low'
                })
        
        # 价格合理性检查
        unit_price = data.get('unit_price')
        if unit_price:
            # 根据材料类型检查价格合理性
            if material_type in ['304', '316', '316L'] and unit_price < 15:
                warnings.append({
                    'field': 'unit_price',
                    'message': '不锈钢材料价格偏低，请确认是否正确',
                    'severity': 'medium'
                })
            elif material_type in ['Q235', 'Q345'] and unit_price > 10:
                warnings.append({
                    'field': 'unit_price',
                    'message': '普通碳钢价格偏高，请确认是否正确',
                    'severity': 'medium'
                })
        
        return {'errors': errors, 'warnings': warnings}