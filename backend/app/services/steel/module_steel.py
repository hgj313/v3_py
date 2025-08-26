# -*- coding: utf-8 -*-
"""
模块钢材管理模块

处理模块钢材的创建、查询、更新、删除等操作
"""

from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from datetime import datetime, timedelta
import logging

from app.models.steel import ModuleSteel
from app.models.optimization import OptimizationTask
from app.core.database import get_db, get_session
from .validation import SteelValidator
from .utils import SteelUtils

logger = logging.getLogger(__name__)

class ModuleSteelService:
    """模块钢材服务类"""
    
    def __init__(self):
        self.validator = SteelValidator()
        self.utils = SteelUtils()
    
    def create_module_steel(self, steel_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        创建模块钢材
        
        Args:
            steel_data: 钢材数据
            
        Returns:
            创建结果
        """
        try:
            # 验证数据
            validation_result = self.validator.validate_module_steel_data(steel_data)
            if not validation_result['valid']:
                return {
                    'success': False,
                    'message': f"数据验证失败: {validation_result['message']}",
                    'errors': validation_result.get('errors', [])
                }
            
            db = get_session()
            
            # 检查是否已存在相同规格的钢材
            existing = self._check_existing_module_steel(db, steel_data)
            if existing:
                return {
                    'success': False,
                    'message': '已存在相同规格的模块钢材',
                    'existing_id': existing.id
                }
            
            # 创建钢材记录
            module_steel = ModuleSteel(
                name=steel_data['name'],
                length=steel_data['length'],
                width=steel_data.get('width'),
                thickness=steel_data.get('thickness'),
                material_type=steel_data.get('material_type', 'Q235'),
                weight=steel_data.get('weight'),
                quantity=steel_data.get('quantity', 1),
                available_quantity=steel_data.get('quantity', 1),
                reserved_quantity=0,
                unit_price=steel_data.get('unit_price', 0.0),
                supplier=steel_data.get('supplier'),
                location=steel_data.get('location'),
                notes=steel_data.get('notes'),
                created_at=datetime.utcnow()
            )
            
            db.add(module_steel)
            db.commit()
            db.refresh(module_steel)
            
            logger.info(f"创建模块钢材成功: {module_steel.id}")
            
            return {
                'success': True,
                'message': '模块钢材创建成功',
                'steel_id': module_steel.id,
                'steel': self._format_module_steel(module_steel)
            }
            
        except Exception as e:
            logger.error(f"创建模块钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'创建失败: {str(e)}'
            }
    
    def get_module_steel_by_id(self, steel_id: int) -> Optional[Dict[str, Any]]:
        """
        根据ID获取模块钢材
        
        Args:
            steel_id: 钢材ID
            
        Returns:
            钢材信息
        """
        try:
            db = get_session()
            
            module_steel = db.query(ModuleSteel).filter(
                ModuleSteel.id == steel_id,
                ModuleSteel.deleted_at.is_(None)
            ).first()
            
            if not module_steel:
                return None
            
            return self._format_module_steel(module_steel)
            
        except Exception as e:
            logger.error(f"获取模块钢材失败: {str(e)}")
            return None
    
    def search_module_steels(self, filters: Dict[str, Any] = None, 
                           page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """
        搜索模块钢材
        
        Args:
            filters: 过滤条件
            page: 页码
            per_page: 每页数量
            
        Returns:
            搜索结果
        """
        try:
            db = get_session()
            
            query = db.query(ModuleSteel).filter(
                ModuleSteel.deleted_at.is_(None)
            )
            
            # 应用过滤条件
            if filters:
                query = self._apply_module_steel_filters(query, filters)
            
            # 计算总数
            total = query.count()
            
            # 分页
            offset = (page - 1) * per_page
            steels = query.offset(offset).limit(per_page).all()
            
            return {
                'success': True,
                'steels': [self._format_module_steel(steel) for steel in steels],
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
            
        except Exception as e:
            logger.error(f"搜索模块钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'搜索失败: {str(e)}',
                'steels': [],
                'total': 0
            }
    
    def update_module_steel(self, steel_id: int, 
                          update_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        更新模块钢材
        
        Args:
            steel_id: 钢材ID
            update_data: 更新数据
            
        Returns:
            更新结果
        """
        try:
            # 验证更新数据
            validation_result = self.validator.validate_module_steel_update(update_data)
            if not validation_result['valid']:
                return {
                    'success': False,
                    'message': f"数据验证失败: {validation_result['message']}",
                    'errors': validation_result.get('errors', [])
                }
            
            db = get_session()
            
            module_steel = db.query(ModuleSteel).filter(
                ModuleSteel.id == steel_id,
                ModuleSteel.deleted_at.is_(None)
            ).first()
            
            if not module_steel:
                return {
                    'success': False,
                    'message': '模块钢材不存在'
                }
            
            # 检查库存约束
            if 'quantity' in update_data:
                new_quantity = update_data['quantity']
                if new_quantity < module_steel.reserved_quantity:
                    return {
                        'success': False,
                        'message': f'新数量({new_quantity})不能小于已预留数量({module_steel.reserved_quantity})'
                    }
            
            # 更新字段
            for field, value in update_data.items():
                if hasattr(module_steel, field) and field not in ['id', 'reserved_quantity']:
                    setattr(module_steel, field, value)
            
            # 更新可用数量
            if 'quantity' in update_data:
                module_steel.available_quantity = update_data['quantity'] - module_steel.reserved_quantity
            
            module_steel.updated_at = datetime.utcnow()
            
            db.commit()
            db.refresh(module_steel)
            
            logger.info(f"更新模块钢材成功: {steel_id}")
            
            return {
                'success': True,
                'message': '模块钢材更新成功',
                'steel': self._format_module_steel(module_steel)
            }
            
        except Exception as e:
            logger.error(f"更新模块钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'更新失败: {str(e)}'
            }
    
    def delete_module_steel(self, steel_id: int) -> Dict[str, Any]:
        """
        删除模块钢材
        
        Args:
            steel_id: 钢材ID
            
        Returns:
            删除结果
        """
        try:
            db = get_session()
            
            module_steel = db.query(ModuleSteel).filter(
                ModuleSteel.id == steel_id,
                ModuleSteel.deleted_at.is_(None)
            ).first()
            
            if not module_steel:
                return {
                    'success': False,
                    'message': '模块钢材不存在'
                }
            
            # 检查是否有预留库存
            if module_steel.reserved_quantity > 0:
                return {
                    'success': False,
                    'message': f'钢材有{module_steel.reserved_quantity}个预留库存，无法删除'
                }
            
            # 软删除
            module_steel.deleted_at = datetime.utcnow()
            db.commit()
            
            logger.info(f"删除模块钢材成功: {steel_id}")
            
            return {
                'success': True,
                'message': '模块钢材删除成功'
            }
            
        except Exception as e:
            logger.error(f"删除模块钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'删除失败: {str(e)}'
            }
    
    def reserve_module_steel(self, steel_id: int, quantity: int, 
                           task_id: Optional[int] = None) -> Dict[str, Any]:
        """
        预留模块钢材
        
        Args:
            steel_id: 钢材ID
            quantity: 预留数量
            task_id: 任务ID
            
        Returns:
            预留结果
        """
        try:
            if quantity <= 0:
                return {
                    'success': False,
                    'message': '预留数量必须大于0'
                }
            
            db = get_session()
            
            module_steel = db.query(ModuleSteel).filter(
                ModuleSteel.id == steel_id,
                ModuleSteel.deleted_at.is_(None)
            ).first()
            
            if not module_steel:
                return {
                    'success': False,
                    'message': '模块钢材不存在'
                }
            
            # 检查可用库存
            if module_steel.available_quantity < quantity:
                return {
                    'success': False,
                    'message': f'可用库存不足，当前可用: {module_steel.available_quantity}，需要: {quantity}'
                }
            
            # 更新库存
            module_steel.reserved_quantity += quantity
            module_steel.available_quantity -= quantity
            module_steel.updated_at = datetime.utcnow()
            
            db.commit()
            
            logger.info(f"预留模块钢材成功: {steel_id}, 数量: {quantity}")
            
            return {
                'success': True,
                'message': f'成功预留{quantity}个钢材',
                'steel': self._format_module_steel(module_steel)
            }
            
        except Exception as e:
            logger.error(f"预留模块钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'预留失败: {str(e)}'
            }
    
    def release_module_steel(self, steel_id: int, quantity: int) -> Dict[str, Any]:
        """
        释放模块钢材预留
        
        Args:
            steel_id: 钢材ID
            quantity: 释放数量
            
        Returns:
            释放结果
        """
        try:
            if quantity <= 0:
                return {
                    'success': False,
                    'message': '释放数量必须大于0'
                }
            
            db = get_session()
            
            module_steel = db.query(ModuleSteel).filter(
                ModuleSteel.id == steel_id,
                ModuleSteel.deleted_at.is_(None)
            ).first()
            
            if not module_steel:
                return {
                    'success': False,
                    'message': '模块钢材不存在'
                }
            
            # 检查预留库存
            if module_steel.reserved_quantity < quantity:
                return {
                    'success': False,
                    'message': f'预留库存不足，当前预留: {module_steel.reserved_quantity}，要释放: {quantity}'
                }
            
            # 更新库存
            module_steel.reserved_quantity -= quantity
            module_steel.available_quantity += quantity
            module_steel.updated_at = datetime.utcnow()
            
            db.commit()
            
            logger.info(f"释放模块钢材成功: {steel_id}, 数量: {quantity}")
            
            return {
                'success': True,
                'message': f'成功释放{quantity}个钢材',
                'steel': self._format_module_steel(module_steel)
            }
            
        except Exception as e:
            logger.error(f"释放模块钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'释放失败: {str(e)}'
            }
    
    def batch_create_module_steels(self, steels_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        批量创建模块钢材
        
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
                    validation_result = self.validator.validate_module_steel_data(steel_data)
                    if not validation_result['valid']:
                        failed_steels.append({
                            'index': i,
                            'data': steel_data,
                            'error': validation_result['message']
                        })
                        continue
                    
                    # 检查是否已存在
                    existing = self._check_existing_module_steel(db, steel_data)
                    if existing:
                        # 如果已存在，更新数量
                        existing.quantity += steel_data.get('quantity', 1)
                        existing.available_quantity += steel_data.get('quantity', 1)
                        existing.updated_at = datetime.utcnow()
                        created_steels.append(existing)
                        continue
                    
                    # 创建钢材
                    quantity = steel_data.get('quantity', 1)
                    module_steel = ModuleSteel(
                        name=steel_data['name'],
                        length=steel_data['length'],
                        width=steel_data.get('width'),
                        thickness=steel_data.get('thickness'),
                        material_type=steel_data.get('material_type', 'Q235'),
                        weight=steel_data.get('weight'),
                        quantity=quantity,
                        available_quantity=quantity,
                        reserved_quantity=0,
                        unit_price=steel_data.get('unit_price', 0.0),
                        supplier=steel_data.get('supplier'),
                        location=steel_data.get('location'),
                        notes=steel_data.get('notes'),
                        created_at=datetime.utcnow()
                    )
                    
                    db.add(module_steel)
                    created_steels.append(module_steel)
                    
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
            
            logger.info(f"批量创建模块钢材完成: 成功{len(created_steels)}个，失败{len(failed_steels)}个")
            
            return {
                'success': True,
                'message': f'批量创建完成: 成功{len(created_steels)}个，失败{len(failed_steels)}个',
                'created_count': len(created_steels),
                'failed_count': len(failed_steels),
                'created_steels': [self._format_module_steel(steel) for steel in created_steels],
                'failed_steels': failed_steels
            }
            
        except Exception as e:
            logger.error(f"批量创建模块钢材失败: {str(e)}")
            return {
                'success': False,
                'message': f'批量创建失败: {str(e)}'
            }
    
    def get_module_steel_statistics(self) -> Dict[str, Any]:
        """
        获取模块钢材统计信息
        
        Returns:
            统计信息
        """
        try:
            db = get_session()
            
            # 基本统计
            total_count = db.query(ModuleSteel).filter(
                ModuleSteel.deleted_at.is_(None)
            ).count()
            
            # 库存统计
            inventory_stats = db.query(
                func.sum(ModuleSteel.quantity).label('total_quantity'),
                func.sum(ModuleSteel.available_quantity).label('available_quantity'),
                func.sum(ModuleSteel.reserved_quantity).label('reserved_quantity')
            ).filter(
                ModuleSteel.deleted_at.is_(None)
            ).first()
            
            # 按材料类型统计
            material_stats = db.query(
                ModuleSteel.material_type,
                func.count(ModuleSteel.id).label('count'),
                func.sum(ModuleSteel.quantity).label('total_quantity'),
                func.sum(ModuleSteel.available_quantity).label('available_quantity')
            ).filter(
                ModuleSteel.deleted_at.is_(None)
            ).group_by(ModuleSteel.material_type).all()
            
            # 按位置统计
            location_stats = db.query(
                ModuleSteel.location,
                func.count(ModuleSteel.id).label('count'),
                func.sum(ModuleSteel.quantity).label('total_quantity')
            ).filter(
                ModuleSteel.deleted_at.is_(None),
                ModuleSteel.location.isnot(None)
            ).group_by(ModuleSteel.location).all()
            
            # 总价值
            total_value = db.query(
                func.sum(ModuleSteel.unit_price * ModuleSteel.quantity)
            ).filter(
                ModuleSteel.deleted_at.is_(None)
            ).scalar() or 0
            
            return {
                'success': True,
                'statistics': {
                    'total_count': total_count,
                    'total_quantity': inventory_stats.total_quantity or 0,
                    'available_quantity': inventory_stats.available_quantity or 0,
                    'reserved_quantity': inventory_stats.reserved_quantity or 0,
                    'total_value': float(total_value),
                    'utilization_rate': (
                        (inventory_stats.reserved_quantity or 0) / 
                        (inventory_stats.total_quantity or 1) * 100
                    ),
                    'material_distribution': [
                        {
                            'material_type': stat.material_type,
                            'count': stat.count,
                            'total_quantity': stat.total_quantity or 0,
                            'available_quantity': stat.available_quantity or 0
                        }
                        for stat in material_stats
                    ],
                    'location_distribution': [
                        {
                            'location': stat.location,
                            'count': stat.count,
                            'total_quantity': stat.total_quantity or 0
                        }
                        for stat in location_stats
                    ]
                }
            }
            
        except Exception as e:
            logger.error(f"获取模块钢材统计失败: {str(e)}")
            return {
                'success': False,
                'message': f'获取统计失败: {str(e)}'
            }
    
    def get_low_stock_alerts(self, threshold: int = 10) -> Dict[str, Any]:
        """
        获取低库存警告
        
        Args:
            threshold: 库存阈值
            
        Returns:
            低库存钢材列表
        """
        try:
            db = get_session()
            
            low_stock_steels = db.query(ModuleSteel).filter(
                ModuleSteel.deleted_at.is_(None),
                ModuleSteel.available_quantity <= threshold
            ).all()
            
            return {
                'success': True,
                'low_stock_steels': [
                    {
                        **self._format_module_steel(steel),
                        'alert_level': 'critical' if steel.available_quantity == 0 else 'warning'
                    }
                    for steel in low_stock_steels
                ],
                'total_alerts': len(low_stock_steels)
            }
            
        except Exception as e:
            logger.error(f"获取低库存警告失败: {str(e)}")
            return {
                'success': False,
                'message': f'获取警告失败: {str(e)}'
            }
    
    def _check_existing_module_steel(self, db: Session, 
                                   steel_data: Dict[str, Any]) -> Optional[ModuleSteel]:
        """
        检查是否存在相同规格的模块钢材
        
        Args:
            db: 数据库会话
            steel_data: 钢材数据
            
        Returns:
            存在的钢材记录
        """
        query = db.query(ModuleSteel).filter(
            ModuleSteel.deleted_at.is_(None),
            ModuleSteel.name == steel_data['name'],
            ModuleSteel.length == steel_data['length']
        )
        
        if steel_data.get('width'):
            query = query.filter(ModuleSteel.width == steel_data['width'])
        
        if steel_data.get('thickness'):
            query = query.filter(ModuleSteel.thickness == steel_data['thickness'])
        
        if steel_data.get('material_type'):
            query = query.filter(ModuleSteel.material_type == steel_data['material_type'])
        
        if steel_data.get('location'):
            query = query.filter(ModuleSteel.location == steel_data['location'])
        
        return query.first()
    
    def _apply_module_steel_filters(self, query, filters: Dict[str, Any]):
        """
        应用模块钢材过滤条件
        
        Args:
            query: 查询对象
            filters: 过滤条件
            
        Returns:
            过滤后的查询对象
        """
        if filters.get('name'):
            query = query.filter(ModuleSteel.name.ilike(f"%{filters['name']}%"))
        
        if filters.get('material_type'):
            query = query.filter(ModuleSteel.material_type == filters['material_type'])
        
        if filters.get('supplier'):
            query = query.filter(ModuleSteel.supplier.ilike(f"%{filters['supplier']}%"))
        
        if filters.get('location'):
            query = query.filter(ModuleSteel.location.ilike(f"%{filters['location']}%"))
        
        if filters.get('min_length'):
            query = query.filter(ModuleSteel.length >= filters['min_length'])
        
        if filters.get('max_length'):
            query = query.filter(ModuleSteel.length <= filters['max_length'])
        
        if filters.get('min_available'):
            query = query.filter(ModuleSteel.available_quantity >= filters['min_available'])
        
        if filters.get('max_available'):
            query = query.filter(ModuleSteel.available_quantity <= filters['max_available'])
        
        if filters.get('has_stock'):
            query = query.filter(ModuleSteel.available_quantity > 0)
        
        if filters.get('low_stock'):
            threshold = filters.get('stock_threshold', 10)
            query = query.filter(ModuleSteel.available_quantity <= threshold)
        
        # 排序
        sort_by = filters.get('sort_by', 'created_at')
        sort_order = filters.get('sort_order', 'desc')
        
        if hasattr(ModuleSteel, sort_by):
            if sort_order == 'desc':
                query = query.order_by(desc(getattr(ModuleSteel, sort_by)))
            else:
                query = query.order_by(getattr(ModuleSteel, sort_by))
        
        return query
    
    def _format_module_steel(self, module_steel: ModuleSteel) -> Dict[str, Any]:
        """
        格式化模块钢材数据
        
        Args:
            module_steel: 模块钢材对象
            
        Returns:
            格式化后的数据
        """
        return {
            'id': module_steel.id,
            'name': module_steel.name,
            'length': module_steel.length,
            'width': module_steel.width,
            'thickness': module_steel.thickness,
            'material_type': module_steel.material_type,
            'weight': module_steel.weight,
            'quantity': module_steel.quantity,
            'available_quantity': module_steel.available_quantity,
            'reserved_quantity': module_steel.reserved_quantity,
            'unit_price': module_steel.unit_price,
            'supplier': module_steel.supplier,
            'location': module_steel.location,
            'notes': module_steel.notes,
            'created_at': module_steel.created_at.isoformat() if module_steel.created_at else None,
            'updated_at': module_steel.updated_at.isoformat() if module_steel.updated_at else None
        }