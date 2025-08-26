# -*- coding: utf-8 -*-
"""
余料CRUD服务
提供余料的基本增删改查操作
"""

import logging
from typing import Dict, List, Any
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import and_, or_

from app import db
from app.models.remainder import Remainder
from .validation import RemainderValidationService
from .utils import RemainderUtilsService

logger = logging.getLogger(__name__)


class RemainderCRUDService:
    """余料CRUD服务类"""
    
    def __init__(self):
        self.validation = RemainderValidationService()
        self.utils = RemainderUtilsService()
    
    def create_remainder(self, remainder_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建余料记录"""
        try:
            # 验证余料数据
            validation_result = self.validation.validate_remainder_data(remainder_data)
            if not validation_result['is_valid']:
                return {
                    'success': False,
                    'error': f"余料数据验证失败: {validation_result['errors']}"
                }
            
            # 创建余料记录
            remainder = Remainder(
                specification=remainder_data['specification'],
                cross_section=remainder_data['cross_section'],
                length=float(remainder_data['length']),
                quantity=int(remainder_data['quantity']),
                material_grade=remainder_data.get('material_grade', 'Q235'),
                unit_price=float(remainder_data.get('unit_price', 0.0)),
                source_type=remainder_data.get('source_type', 'cutting'),
                source_task_id=remainder_data.get('source_task_id'),
                source_steel_id=remainder_data.get('source_steel_id'),
                parent_specification=remainder_data.get('parent_specification'),
                parent_length=remainder_data.get('parent_length'),
                cutting_date=remainder_data.get('cutting_date', datetime.utcnow()),
                category=remainder_data.get('category', 'standard'),
                surface_condition=remainder_data.get('surface_condition', 'good'),
                storage_location=remainder_data.get('storage_location'),
                storage_zone=remainder_data.get('storage_zone'),
                storage_position=remainder_data.get('storage_position'),
                usage_history=remainder_data.get('usage_history', []),
                quality_grade=remainder_data.get('quality_grade', 'A'),
                defect_description=remainder_data.get('defect_description'),
                inspection_date=remainder_data.get('inspection_date'),
                inspector_id=remainder_data.get('inspector_id'),
                acquisition_cost=float(remainder_data.get('acquisition_cost', 0.0)),
                storage_cost=float(remainder_data.get('storage_cost', 0.0)),
                handling_cost=float(remainder_data.get('handling_cost', 0.0)),
                processing_required=remainder_data.get('processing_required', False),
                processing_type=remainder_data.get('processing_type'),
                processing_cost=float(remainder_data.get('processing_cost', 0.0)),
                processing_time=remainder_data.get('processing_time'),
                notes=remainder_data.get('notes'),
                tags=remainder_data.get('tags', []),
                created_at=datetime.utcnow()
            )
            
            db.session.add(remainder)
            db.session.commit()
            
            logger.info(f"创建余料记录成功: {remainder.id} - {remainder.specification}")
            
            return {
                'success': True,
                'remainder_id': remainder.id,
                'message': '余料记录创建成功'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"创建余料记录数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"创建余料记录发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"创建余料失败: {str(e)}"
            }
    
    def batch_create_remainders(self, remainders_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """批量创建余料记录"""
        try:
            created_remainders = []
            errors = []
            
            for i, remainder_data in enumerate(remainders_data):
                result = self.create_remainder(remainder_data)
                if result['success']:
                    created_remainders.append(result['remainder_id'])
                else:
                    errors.append(f"第 {i+1} 条记录: {result['error']}")
            
            return {
                'success': len(errors) == 0,
                'created_count': len(created_remainders),
                'created_ids': created_remainders,
                'errors': errors,
                'message': f"成功创建 {len(created_remainders)} 条余料记录"
            }
            
        except Exception as e:
            logger.error(f"批量创建余料记录发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"批量创建失败: {str(e)}"
            }
    
    def get_remainder(self, remainder_id: int) -> Dict[str, Any]:
        """获取余料记录"""
        try:
            remainder = Remainder.query.get(remainder_id)
            if not remainder:
                return {
                    'success': False,
                    'error': f"余料记录 {remainder_id} 不存在"
                }
            
            return {
                'success': True,
                'remainder': remainder.to_dict()
            }
            
        except Exception as e:
            logger.error(f"获取余料记录失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取余料失败: {str(e)}"
            }
    
    def search_remainders(self, filters: Dict[str, Any], 
                         page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """搜索余料记录"""
        try:
            query = Remainder.query
            
            # 应用过滤条件
            query = self.utils.apply_remainder_filters(query, filters)
            
            # 分页
            pagination = query.order_by(Remainder.created_at.desc()).paginate(
                page=page, per_page=per_page, error_out=False
            )
            
            remainders = [remainder.to_dict() for remainder in pagination.items]
            
            return {
                'success': True,
                'remainders': remainders,
                'pagination': {
                    'page': pagination.page,
                    'per_page': pagination.per_page,
                    'total': pagination.total,
                    'pages': pagination.pages,
                    'has_prev': pagination.has_prev,
                    'has_next': pagination.has_next
                }
            }
            
        except Exception as e:
            logger.error(f"搜索余料记录失败: {str(e)}")
            return {
                'success': False,
                'error': f"搜索失败: {str(e)}"
            }
    
    def update_remainder(self, remainder_id: int, remainder_data: Dict[str, Any]) -> Dict[str, Any]:
        """更新余料记录"""
        try:
            remainder = Remainder.query.get(remainder_id)
            if not remainder:
                return {
                    'success': False,
                    'error': f"余料记录 {remainder_id} 不存在"
                }
            
            # 验证更新数据
            validation_result = self.validation.validate_remainder_data(remainder_data, is_update=True)
            if not validation_result['is_valid']:
                return {
                    'success': False,
                    'error': f"余料数据验证失败: {validation_result['errors']}"
                }
            
            # 更新字段
            for field, value in remainder_data.items():
                if hasattr(remainder, field) and field not in ['id', 'created_at']:
                    setattr(remainder, field, value)
            
            remainder.updated_at = datetime.utcnow()
            db.session.commit()
            
            logger.info(f"更新余料记录成功: {remainder_id}")
            
            return {
                'success': True,
                'message': '余料记录更新成功'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"更新余料记录数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"更新余料记录发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"更新余料失败: {str(e)}"
            }
    
    def delete_remainder(self, remainder_id: int) -> Dict[str, Any]:
        """删除余料记录"""
        try:
            remainder = Remainder.query.get(remainder_id)
            if not remainder:
                return {
                    'success': False,
                    'error': f"余料记录 {remainder_id} 不存在"
                }
            
            # 检查余料状态
            if remainder.status == 'reserved':
                return {
                    'success': False,
                    'error': "余料已被预留，无法删除"
                }
            
            db.session.delete(remainder)
            db.session.commit()
            
            logger.info(f"删除余料记录成功: {remainder_id}")
            
            return {
                'success': True,
                'message': '余料记录删除成功'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"删除余料记录数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"删除余料记录发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"删除余料失败: {str(e)}"
            }