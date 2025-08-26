# -*- coding: utf-8 -*-
"""
设计钢材管理模块

处理设计钢材的创建、查询、更新、删除等操作
"""

from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from datetime import datetime, timedelta
import logging

from app.models.steel import DesignSteel
from app.models.optimization import OptimizationTask
from app.core.database import get_session
from .validation import SteelValidator
from .utils import SteelUtils

logger = logging.getLogger(__name__)

class DesignSteelService:
    """设计钢材服务类"""
    
    def __init__(self):
        self.validator = SteelValidator()
        self.utils = SteelUtils()
    
    def create_design_steel(self, steel_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        创建设计钢材
        
        Args:
            steel_data: 钢材数据
            
        Returns:
            创建结果
        """
        try:
            # 验证数据
            validation_result = self.validator.validate_design_steel(steel_data)
            if not validation_result['valid']:
                return {
                    'success': False,
                    'message': "数据验证失败",
                    'errors': validation_result.get('errors', [])
                }
            
            from app.core.database import get_session
            db = get_session()
            
            # 检查是否已存在相同规格的钢材
            existing = self._check_existing_design_steel(db, steel_data)
            if existing:
                return {
                    'success': False,
                    'message': '已存在相同规格的设计钢材',
                    'existing_id': existing.id
                }
            
            # 创建钢材记录
            design_steel = DesignSteel(
                task_id=steel_data.get('task_id', 'DEFAULT_TASK'),
                creator_id=steel_data.get('creator_id'),
                name=steel_data['name'],
                specification=steel_data.get('specification'),
                cross_section=steel_data.get('cross_section'),
                length=steel_data['length'],
                width=steel_data.get('width'),
                thickness=steel_data.get('thickness'),
                material_type=steel_data.get('material_type'),
                material_grade=steel_data.get('material_grade'),
                weight_per_meter=steel_data.get('weight_per_meter'),
                quantity=steel_data.get('quantity', 1),
                unit_price=steel_data.get('unit_price', 0.0),
                max_welding_segments=steel_data.get('max_welding_segments', 1),
                min_segment_length=steel_data.get('min_segment_length', 100),
                created_at=datetime.utcnow()
            )
            
            db.add(design_steel)
            db.commit()
            db.refresh(design_steel)
            
            logger.info(f"创建设计钢材成功: {design_steel.id}")
            
            return {
                'success': True,
                'message': '设计钢材创建成功',
                'steel_id': design_steel.id,
                'steel': self._format_design_steel(design_steel)
            }
            
        except Exception as e:
            logger.error(f"创建设计钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'创建失败: {str(e)}'
            }
    
    def get_design_steel_by_id(self, steel_id: int) -> Optional[Dict[str, Any]]:
        """
        根据ID获取设计钢材
        
        Args:
            steel_id: 钢材ID
            
        Returns:
            钢材信息
        """
        try:
            db = get_session()
            
            design_steel = db.query(DesignSteel).filter(
                DesignSteel.id == steel_id,
                DesignSteel.deleted_at.is_(None)
            ).first()
            
            if not design_steel:
                return None
            
            return self._format_design_steel(design_steel)
            
        except Exception as e:
            logger.error(f"获取设计钢材失败: {str(e)}")
            return None
    
    def search_design_steels(self, filters: Dict[str, Any] = None, 
                           page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """
        搜索设计钢材
        
        Args:
            filters: 过滤条件
            page: 页码
            per_page: 每页数量
            
        Returns:
            搜索结果
        """
        try:
            db = get_session()
            
            query = db.query(DesignSteel).filter(
                DesignSteel.deleted_at.is_(None)
            )
            
            # 应用过滤条件
            if filters:
                query = self._apply_design_steel_filters(query, filters)
            
            # 计算总数
            total = query.count()
            
            # 分页
            offset = (page - 1) * per_page
            steels = query.offset(offset).limit(per_page).all()
            
            return {
                'success': True,
                'steels': [self._format_design_steel(steel) for steel in steels],
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
            
        except Exception as e:
            logger.error(f"搜索设计钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'搜索失败: {str(e)}',
                'steels': [],
                'total': 0
            }
    
    def update_design_steel(self, steel_id: int, 
                          update_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        更新设计钢材
        
        Args:
            steel_id: 钢材ID
            update_data: 更新数据
            
        Returns:
            更新结果
        """
        try:
            # 验证更新数据
            validation_result = self.validator.validate_design_steel_update(update_data)
            if not validation_result['valid']:
                return {
                    'success': False,
                    'message': f"数据验证失败: {validation_result['message']}",
                    'errors': validation_result.get('errors', [])
                }
            
            db = get_session()
            
            design_steel = db.query(DesignSteel).filter(
                DesignSteel.id == steel_id,
                DesignSteel.deleted_at.is_(None)
            ).first()
            
            if not design_steel:
                return {
                    'success': False,
                    'message': '设计钢材不存在'
                }
            
            # 检查是否被优化任务使用
            if self._is_design_steel_in_use(db, steel_id):
                return {
                    'success': False,
                    'message': '钢材正在被优化任务使用，无法修改'
                }
            
            # 更新字段
            for field, value in update_data.items():
                if hasattr(design_steel, field) and field != 'id':
                    setattr(design_steel, field, value)
            
            design_steel.updated_at = datetime.utcnow()
            
            db.commit()
            db.refresh(design_steel)
            
            logger.info(f"更新设计钢材成功: {steel_id}")
            
            return {
                'success': True,
                'message': '设计钢材更新成功',
                'steel': self._format_design_steel(design_steel)
            }
            
        except Exception as e:
            logger.error(f"更新设计钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'更新失败: {str(e)}'
            }
    
    def delete_design_steel(self, steel_id: int) -> Dict[str, Any]:
        """
        删除设计钢材
        
        Args:
            steel_id: 钢材ID
            
        Returns:
            删除结果
        """
        try:
            db = get_session()
            
            design_steel = db.query(DesignSteel).filter(
                DesignSteel.id == steel_id,
                DesignSteel.deleted_at.is_(None)
            ).first()
            
            if not design_steel:
                return {
                    'success': False,
                    'message': '设计钢材不存在'
                }
            
            # 检查是否被优化任务使用
            if self._is_design_steel_in_use(db, steel_id):
                return {
                    'success': False,
                    'message': '钢材正在被优化任务使用，无法删除'
                }
            
            # 软删除
            design_steel.deleted_at = datetime.utcnow()
            db.commit()
            
            logger.info(f"删除设计钢材成功: {steel_id}")
            
            return {
                'success': True,
                'message': '设计钢材删除成功'
            }
            
        except Exception as e:
            logger.error(f"删除设计钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'删除失败: {str(e)}'
            }
    
    def batch_create_design_steels(self, steels_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        批量创建设计钢材
        
        Args:
            steels_data: 钢材数据列表
            
        Returns:
            创建结果
        """
        try:
            db = get_session()
            
            created_steels = []
            failed_steels = []
            
            for i, steel_data in enumerate(steels_data):
                try:
                    # 验证数据
                    validation_result = self.validator.validate_design_steel_data(steel_data)
                    if not validation_result.get('is_valid', False):
                        errors = validation_result.get('errors', ['验证失败'])
                        error_message = '; '.join(errors) if isinstance(errors, list) else str(errors)
                        failed_steels.append({
                            'index': i,
                            'data': steel_data,
                            'error': error_message
                        })
                        continue
                    
                    # 检查是否已存在
                    existing = self._check_existing_design_steel(db, steel_data)
                    if existing:
                        failed_steels.append({
                            'index': i,
                            'data': steel_data,
                            'error': f'已存在相同构件编号的钢材: {steel_data.get("name", "")}'
                        })
                        continue
                    
                    # 创建钢材
                    design_steel = DesignSteel(
                        task_id=steel_data.get('task_id', 'UPLOAD_' + datetime.utcnow().strftime('%Y%m%d_%H%M%S')),
                        name=steel_data['name'],
                        specification=steel_data.get('specification', ''),
                        cross_section=steel_data.get('cross_section', ''),
                        length=steel_data['length'],
                        width=steel_data.get('width'),
                        thickness=steel_data.get('thickness'),
                        material_type=steel_data.get('material_type', 'Q235'),
                        material_grade=steel_data.get('material_grade'),
                        weight_per_meter=steel_data.get('weight_per_meter'),
                        quantity=steel_data.get('quantity', 1),
                        unit_price=steel_data.get('unit_price', 0.0),
                        max_welding_segments=steel_data.get('max_welding_segments', 1),
                        min_segment_length=steel_data.get('min_segment_length', 100),
                        created_at=datetime.utcnow()
                    )
                    
                    db.add(design_steel)
                    created_steels.append(design_steel)
                    
                except Exception as e:
                    failed_steels.append({
                        'index': i,
                        'data': steel_data,
                        'error': str(e)
                    })
            
            db.commit()
            
            # 刷新创建的钢材
            for steel in created_steels:
                db.refresh(steel)
            
            logger.info(f"批量创建设计钢材完成: 成功{len(created_steels)}个，失败{len(failed_steels)}个")
            
            return {
                'success': True,
                'message': f'批量创建完成: 成功{len(created_steels)}个，失败{len(failed_steels)}个',
                'created_count': len(created_steels),
                'failed_count': len(failed_steels),
                'created_steels': [self._format_design_steel(steel) for steel in created_steels],
                'failed_steels': failed_steels
            }
            
        except Exception as e:
            logger.error(f"批量创建设计钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'批量创建失败: {str(e)}'
            }
    
    def get_design_steel_statistics(self) -> Dict[str, Any]:
        """
        获取设计钢材统计信息
        
        Returns:
            统计信息
        """
        try:
            db = get_session()
            
            # 基本统计
            total_count = db.query(DesignSteel).filter(
                DesignSteel.deleted_at.is_(None)
            ).count()
            
            # 按材料类型统计
            material_stats = db.query(
                DesignSteel.material_type,
                func.count(DesignSteel.id).label('count'),
                func.sum(DesignSteel.quantity).label('total_quantity')
            ).filter(
                DesignSteel.deleted_at.is_(None)
            ).group_by(DesignSteel.material_type).all()
            
            # 按供应商统计
            supplier_stats = db.query(
                DesignSteel.supplier,
                func.count(DesignSteel.id).label('count')
            ).filter(
                DesignSteel.deleted_at.is_(None),
                DesignSteel.supplier.isnot(None)
            ).group_by(DesignSteel.supplier).all()
            
            # 总价值
            total_value = db.query(
                func.sum(DesignSteel.unit_price * DesignSteel.quantity)
            ).filter(
                DesignSteel.deleted_at.is_(None)
            ).scalar() or 0
            
            return {
                'success': True,
                'statistics': {
                    'total_count': total_count,
                    'total_value': float(total_value),
                    'material_distribution': [
                        {
                            'material_type': stat.material_type,
                            'count': stat.count,
                            'total_quantity': stat.total_quantity or 0
                        }
                        for stat in material_stats
                    ],
                    'supplier_distribution': [
                        {
                            'supplier': stat.supplier,
                            'count': stat.count
                        }
                        for stat in supplier_stats
                    ]
                }
            }
            
        except Exception as e:
            logger.error(f"获取设计钢材统计失败: {str(e)}")
            return {
                'success': False,
                'message': f'获取统计失败: {str(e)}'
            }
    
    def _check_existing_design_steel(self, db: Session, 
                                   steel_data: Dict[str, Any]) -> Optional[DesignSteel]:
        """
        检查是否存在相同的设计钢材
        
        Args:
            db: 数据库会话
            steel_data: 钢材数据
            
        Returns:
            存在的钢材记录
        """
        # 修改重复检查逻辑：只检查构件编号(name)是否重复
        # 同一规格的钢材可以有不同的长度，这是正常的
        query = db.query(DesignSteel).filter(
            DesignSteel.deleted_at.is_(None),
            DesignSteel.name == steel_data.get('name', '')
        )
        
        return query.first()
    
    def _apply_design_steel_filters(self, query, filters: Dict[str, Any]):
        """
        应用设计钢材过滤条件
        
        Args:
            query: 查询对象
            filters: 过滤条件
            
        Returns:
            过滤后的查询对象
        """
        if filters.get('name'):
            query = query.filter(DesignSteel.name.ilike(f"%{filters['name']}%"))
        
        if filters.get('material_type'):
            query = query.filter(DesignSteel.material_type == filters['material_type'])
        
        if filters.get('supplier'):
            query = query.filter(DesignSteel.supplier.ilike(f"%{filters['supplier']}%"))
        
        if filters.get('min_length'):
            query = query.filter(DesignSteel.length >= filters['min_length'])
        
        if filters.get('max_length'):
            query = query.filter(DesignSteel.length <= filters['max_length'])
        
        if filters.get('min_width'):
            query = query.filter(DesignSteel.width >= filters['min_width'])
        
        if filters.get('max_width'):
            query = query.filter(DesignSteel.width <= filters['max_width'])
        
        if filters.get('min_thickness'):
            query = query.filter(DesignSteel.thickness >= filters['min_thickness'])
        
        if filters.get('max_thickness'):
            query = query.filter(DesignSteel.thickness <= filters['max_thickness'])
        
        # 排序
        sort_by = filters.get('sort_by', 'created_at')
        sort_order = filters.get('sort_order', 'desc')
        
        if hasattr(DesignSteel, sort_by):
            if sort_order == 'desc':
                query = query.order_by(desc(getattr(DesignSteel, sort_by)))
            else:
                query = query.order_by(getattr(DesignSteel, sort_by))
        
        return query
    
    def _is_design_steel_in_use(self, db: Session, steel_id: int) -> bool:
        """
        检查设计钢材是否被优化任务使用
        
        Args:
            db: 数据库会话
            steel_id: 钢材ID
            
        Returns:
            是否被使用
        """
        # 检查是否有进行中的优化任务使用了这个钢材
        active_task = db.query(OptimizationTask).filter(
            OptimizationTask.status.in_(['pending', 'running']),
            OptimizationTask.design_steels.any(id=steel_id)
        ).first()
        
        return active_task is not None
    
    def _format_design_steel(self, design_steel: DesignSteel) -> Dict[str, Any]:
        """
        格式化设计钢材数据
        
        Args:
            design_steel: 设计钢材对象
            
        Returns:
            格式化后的数据
        """
        return {
            'id': design_steel.id,
            'name': design_steel.name,
            'length': design_steel.length,
            'width': design_steel.width,
            'thickness': design_steel.thickness,
            'material_type': design_steel.material_type,
            'weight_per_meter': design_steel.weight_per_meter,
            'quantity': design_steel.quantity,
            'unit_price': design_steel.unit_price,
            'specification': design_steel.specification,
            'cross_section': design_steel.cross_section,
            'material_grade': design_steel.material_grade,
            'max_welding_segments': design_steel.max_welding_segments,
            'min_segment_length': design_steel.min_segment_length,
            'task_id': design_steel.task_id,
            'creator_id': design_steel.creator_id,
            'created_at': design_steel.created_at.isoformat() if design_steel.created_at else None,
            'updated_at': design_steel.updated_at.isoformat() if design_steel.updated_at else None
        }