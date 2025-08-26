# -*- coding: utf-8 -*-
"""
余料状态管理服务
提供余料状态变更操作
"""

import logging
from typing import Dict, Any
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.models.remainder import Remainder

logger = logging.getLogger(__name__)


class RemainderStatusService:
    """余料状态管理服务类"""
    
    def __init__(self):
        pass
    
    def reserve_remainder(self, remainder_id: int, reserved_by: str, 
                         reserved_for: str = None) -> Dict[str, Any]:
        """预留余料"""
        try:
            remainder = Remainder.query.get(remainder_id)
            if not remainder:
                return {
                    'success': False,
                    'error': f"余料记录 {remainder_id} 不存在"
                }
            
            if remainder.status != 'available':
                return {
                    'success': False,
                    'error': f"余料状态为 {remainder.status}，无法预留"
                }
            
            remainder.reserve(reserved_by, reserved_for)
            db.session.commit()
            
            logger.info(f"预留余料成功: {remainder_id} - 预留人: {reserved_by}")
            
            return {
                'success': True,
                'message': '余料预留成功'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"预留余料数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"预留余料发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"预留失败: {str(e)}"
            }
    
    def release_remainder(self, remainder_id: int) -> Dict[str, Any]:
        """释放余料预留"""
        try:
            remainder = Remainder.query.get(remainder_id)
            if not remainder:
                return {
                    'success': False,
                    'error': f"余料记录 {remainder_id} 不存在"
                }
            
            if remainder.status != 'reserved':
                return {
                    'success': False,
                    'error': f"余料状态为 {remainder.status}，无法释放"
                }
            
            remainder.release()
            db.session.commit()
            
            logger.info(f"释放余料预留成功: {remainder_id}")
            
            return {
                'success': True,
                'message': '余料预留释放成功'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"释放余料预留数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"释放余料预留发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"释放失败: {str(e)}"
            }
    
    def use_remainder(self, remainder_id: int, used_by: str, 
                     used_for: str = None, usage_notes: str = None) -> Dict[str, Any]:
        """使用余料"""
        try:
            remainder = Remainder.query.get(remainder_id)
            if not remainder:
                return {
                    'success': False,
                    'error': f"余料记录 {remainder_id} 不存在"
                }
            
            if remainder.status not in ['available', 'reserved']:
                return {
                    'success': False,
                    'error': f"余料状态为 {remainder.status}，无法使用"
                }
            
            remainder.use(used_by, used_for, usage_notes)
            db.session.commit()
            
            logger.info(f"使用余料成功: {remainder_id} - 使用人: {used_by}")
            
            return {
                'success': True,
                'message': '余料使用成功'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"使用余料数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"使用余料发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"使用失败: {str(e)}"
            }
    
    def mark_as_waste(self, remainder_id: int, waste_reason: str) -> Dict[str, Any]:
        """标记为废料"""
        try:
            remainder = Remainder.query.get(remainder_id)
            if not remainder:
                return {
                    'success': False,
                    'error': f"余料记录 {remainder_id} 不存在"
                }
            
            remainder.mark_as_waste(waste_reason)
            db.session.commit()
            
            logger.info(f"标记余料为废料成功: {remainder_id} - 原因: {waste_reason}")
            
            return {
                'success': True,
                'message': '余料已标记为废料'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"标记余料为废料数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"标记余料为废料发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"标记失败: {str(e)}"
            }
    
    def recycle_remainder(self, remainder_id: int, recycled_by: str) -> Dict[str, Any]:
        """回收余料"""
        try:
            remainder = Remainder.query.get(remainder_id)
            if not remainder:
                return {
                    'success': False,
                    'error': f"余料记录 {remainder_id} 不存在"
                }
            
            remainder.recycle(recycled_by)
            db.session.commit()
            
            logger.info(f"回收余料成功: {remainder_id} - 回收人: {recycled_by}")
            
            return {
                'success': True,
                'message': '余料回收成功'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"回收余料数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"回收余料发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"回收失败: {str(e)}"
            }
    
    def get_status_history(self, remainder_id: int) -> Dict[str, Any]:
        """获取余料状态变更历史"""
        try:
            remainder = Remainder.query.get(remainder_id)
            if not remainder:
                return {
                    'success': False,
                    'error': f"余料记录 {remainder_id} 不存在"
                }
            
            # 从usage_history中提取状态变更记录
            status_history = []
            for history_item in remainder.usage_history:
                if 'status_change' in history_item:
                    status_history.append(history_item)
            
            return {
                'success': True,
                'status_history': status_history,
                'current_status': remainder.status
            }
            
        except Exception as e:
            logger.error(f"获取状态历史失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取状态历史失败: {str(e)}"
            }
    
    def batch_update_status(self, remainder_ids: list, new_status: str, 
                           operator: str, reason: str = None) -> Dict[str, Any]:
        """批量更新余料状态"""
        try:
            updated_count = 0
            errors = []
            
            for remainder_id in remainder_ids:
                remainder = Remainder.query.get(remainder_id)
                if not remainder:
                    errors.append(f"余料记录 {remainder_id} 不存在")
                    continue
                
                try:
                    if new_status == 'waste':
                        remainder.mark_as_waste(reason or '批量操作')
                    elif new_status == 'recycled':
                        remainder.recycle(operator)
                    elif new_status == 'used':
                        remainder.use(operator, reason)
                    elif new_status == 'available':
                        remainder.release()
                    else:
                        errors.append(f"不支持的状态: {new_status}")
                        continue
                    
                    updated_count += 1
                    
                except Exception as e:
                    errors.append(f"更新余料 {remainder_id} 失败: {str(e)}")
            
            if updated_count > 0:
                db.session.commit()
            
            return {
                'success': len(errors) == 0,
                'updated_count': updated_count,
                'errors': errors,
                'message': f"成功更新 {updated_count} 条余料状态"
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"批量更新状态数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"批量更新状态发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"批量更新失败: {str(e)}"
            }