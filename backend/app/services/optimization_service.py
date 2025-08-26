# -*- coding: utf-8 -*-
"""
优化服务
提供钢材优化的业务逻辑和流程管理
"""

import time
import logging
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.core.optimization_engine import OptimizationEngine, OptimizationConfig, OptimizationStrategy, OptimizationPriority
from app.models.optimization import OptimizationTask, OptimizationResult as OptimizationResultModel, OptimizationSolution as OptimizationSolutionModel, TaskStatus
from app.models.constraint import OptimizationConstraints
from app.models.steel import DesignSteel, ModuleSteel
from app.services.constraint_service import ConstraintService
from app.services.steel_service import SteelService

logger = logging.getLogger(__name__)


class OptimizationService:
    """优化服务类"""
    
    def __init__(self):
        self.constraint_service = ConstraintService()
        self.steel_service = SteelService()
        self._active_optimizations = {}
    
    def create_optimization_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建优化任务"""
        try:
            # 验证输入数据
            validation_result = self._validate_task_data(task_data)
            if not validation_result['is_valid']:
                return {
                    'success': False,
                    'error': f"任务数据验证失败: {validation_result['errors']}"
                }
            
            # 生成任务ID
            import uuid
            task_id = str(uuid.uuid4())[:8]
            display_id = f"OPT{datetime.now().strftime('%Y%m%d')}{task_id[:4].upper()}"
            
            # 创建任务记录
            task = OptimizationTask(
                task_id=task_id,
                display_id=display_id,
                name=task_data.get('name', f"优化任务_{datetime.now().strftime('%Y%m%d_%H%M%S')}"),
                description=task_data.get('description', ''),
                constraints=task_data.get('constraints', {}),
                algorithm_config=task_data.get('config', {}),
                status=TaskStatus.PENDING.value,
                created_by=task_data.get('user_id')
            )
            
            db.session.add(task)
            db.session.commit()
            
            logger.info(f"创建优化任务成功: {task.id} - {task.name}")
            
            return {
                'success': True,
                'task_id': task.id,
                'message': '优化任务创建成功'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"创建优化任务数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"创建优化任务发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"创建任务失败: {str(e)}"
            }
    
    def list_tasks(self, page: int = 1, per_page: int = 10, filters: Optional[Dict] = None, 
                   sort_by: str = 'id', sort_order: str = 'desc') -> Dict[str, Any]:
        """获取优化任务列表"""
        try:
            query = OptimizationTask.query
            
            # 应用过滤条件
            if filters:
                # 状态过滤
                if filters.get('status'):
                    try:
                        status_enum = TaskStatus(filters['status'])
                        query = query.filter(OptimizationTask.status == status_enum)
                    except ValueError:
                        return {
                            'success': False,
                            'error': f"无效的状态值: {filters['status']}"
                        }
                
                # 用户ID过滤
                if filters.get('user_id'):
                    query = query.filter(OptimizationTask.creator_id == filters['user_id'])
                
                # 算法类型过滤
                if filters.get('algorithm_type'):
                    query = query.filter(OptimizationTask.algorithm_type == filters['algorithm_type'])
                
                # 优先级过滤
                if filters.get('priority'):
                    query = query.filter(OptimizationTask.priority == filters['priority'])
                
                # 创建时间范围过滤
                if filters.get('created_after'):
                    query = query.filter(OptimizationTask.created_at >= filters['created_after'])
                if filters.get('created_before'):
                    query = query.filter(OptimizationTask.created_at <= filters['created_before'])
                
                # 搜索过滤
                if filters.get('search'):
                    search_term = f"%{filters['search']}%"
                    query = query.filter(
                        db.or_(
                            OptimizationTask.name.ilike(search_term),
                            OptimizationTask.description.ilike(search_term)
                        )
                    )
            
            # 排序
            if hasattr(OptimizationTask, sort_by):
                order_column = getattr(OptimizationTask, sort_by)
                if sort_order.lower() == 'asc':
                    query = query.order_by(order_column.asc())
                else:
                    query = query.order_by(order_column.desc())
            else:
                query = query.order_by(OptimizationTask.id.desc())
            
            # 分页
            total = query.count()
            tasks = query.offset((page - 1) * per_page).limit(per_page).all()
            
            # 转换为字典格式
            task_list = []
            for task in tasks:
                task_dict = {
                    'id': task.id,
                    'task_id': task.task_id,
                    'display_id': task.display_id,
                    'name': task.name,
                    'description': task.description,
                    'status': task.status.value if task.status else None,
                    'created_at': task.created_at.isoformat() if task.created_at else None,
                    'started_at': task.started_at.isoformat() if task.started_at else None,
                    'completed_at': task.completed_at.isoformat() if task.completed_at else None,
                    'progress': task.progress,
                    'current_step': task.current_step,
                    'total_steps': task.total_steps
                }
                task_list.append(task_dict)
            
            return {
                'success': True,
                'tasks': task_list,
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total': total,
                    'pages': (total + per_page - 1) // per_page
                }
            }
            
        except Exception as e:
            logger.error(f"获取任务列表失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取任务列表失败: {str(e)}"
            }
    
    def execute_optimization(self, task_id: int, 
                           progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
        """执行优化任务"""
        try:
            # 获取任务
            task = OptimizationTask.query.get(task_id)
            if not task:
                return {
                    'success': False,
                    'error': f"任务 {task_id} 不存在"
                }
            
            if task.status != TaskStatus.PENDING:
                return {
                    'success': False,
                    'error': f"任务状态不允许执行: {task.status.value}"
                }
            
            # 更新任务状态
            task.status = TaskStatus.RUNNING
            task.started_at = datetime.utcnow()
            db.session.commit()
            
            logger.info(f"开始执行优化任务: {task_id}")
            
            # 准备优化数据
            optimization_data = self._prepare_optimization_data(task)
            if not optimization_data['success']:
                task.status = TaskStatus.FAILED
                task.error_message = optimization_data['error']
                task.completed_at = datetime.utcnow()
                db.session.commit()
                return optimization_data
            
            # 创建优化引擎
            constraints = self._build_constraints(task.constraint_data)
            config = self._build_optimization_config(task.optimization_config)
            engine = OptimizationEngine(constraints, config)
            
            # 执行优化
            self._active_optimizations[task_id] = {
                'engine': engine,
                'start_time': time.time(),
                'status': 'running'
            }
            
            # 创建进度回调
            def internal_progress_callback(progress_info):
                try:
                    task.progress = progress_info.progress_percentage
                    task.status_message = progress_info.status_message
                    db.session.commit()
                    
                    if progress_callback:
                        progress_callback(progress_info)
                        
                except Exception as e:
                    logger.error(f"更新任务进度失败: {str(e)}")
            
            # 执行优化算法
            optimization_result = engine.optimize(
                optimization_data['design_steels'],
                optimization_data['module_steels'],
                internal_progress_callback
            )
            
            # 保存优化结果
            result_data = self._save_optimization_result(task, optimization_result)
            
            # 更新任务状态
            if optimization_result.success:
                task.status = TaskStatus.COMPLETED
                task.progress = 100.0
                task.status_message = "优化完成"
            else:
                task.status = TaskStatus.FAILED
                task.error_message = optimization_result.error_message
            
            task.completed_at = datetime.utcnow()
            task.execution_time = optimization_result.execution_time
            db.session.commit()
            
            # 清理活动优化记录
            if task_id in self._active_optimizations:
                del self._active_optimizations[task_id]
            
            logger.info(f"优化任务 {task_id} 执行完成 - 成功: {optimization_result.success}")
            
            return {
                'success': optimization_result.success,
                'task_id': task_id,
                'result_id': result_data.get('result_id') if optimization_result.success else None,
                'execution_time': optimization_result.execution_time,
                'solutions_count': len(optimization_result.solutions),
                'waste_rate': optimization_result.waste_rate,
                'error_message': optimization_result.error_message
            }
            
        except Exception as e:
            logger.error(f"执行优化任务 {task_id} 发生错误: {str(e)}")
            
            # 更新任务状态为失败
            try:
                task = OptimizationTask.query.get(task_id)
                if task:
                    task.status = TaskStatus.FAILED
                    task.error_message = str(e)
                    task.completed_at = datetime.utcnow()
                    db.session.commit()
            except:
                pass
            
            # 清理活动优化记录
            if task_id in self._active_optimizations:
                del self._active_optimizations[task_id]
            
            return {
                'success': False,
                'error': f"执行优化失败: {str(e)}"
            }
    
    def get_optimization_status(self, task_id: int) -> Dict[str, Any]:
        """获取优化任务状态"""
        try:
            task = OptimizationTask.query.get(task_id)
            if not task:
                return {
                    'success': False,
                    'error': f"任务 {task_id} 不存在"
                }
            
            status_data = {
                'success': True,
                'task_id': task_id,
                'name': task.name,
                'status': task.status.value,
                'progress': task.progress,
                'status_message': task.status_message,
                'created_at': task.created_at.isoformat() if task.created_at else None,
                'started_at': task.started_at.isoformat() if task.started_at else None,
                'completed_at': task.completed_at.isoformat() if task.completed_at else None,
                'execution_time': task.execution_time,
                'error_message': task.error_message
            }
            
            # 如果任务正在运行，添加实时信息
            if task_id in self._active_optimizations:
                active_info = self._active_optimizations[task_id]
                elapsed_time = time.time() - active_info['start_time']
                status_data['elapsed_time'] = elapsed_time
                status_data['engine_status'] = active_info['status']
            
            return status_data
            
        except Exception as e:
            logger.error(f"获取优化任务状态失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取任务状态失败: {str(e)}"
            }
    
    def cancel_optimization(self, task_id: int) -> Dict[str, Any]:
        """取消优化任务"""
        try:
            task = OptimizationTask.query.get(task_id)
            if not task:
                return {
                    'success': False,
                    'error': f"任务 {task_id} 不存在"
                }
            
            if task.status not in [TaskStatus.PENDING, TaskStatus.RUNNING]:
                return {
                    'success': False,
                    'error': f"任务状态不允许取消: {task.status.value}"
                }
            
            # 如果任务正在运行，尝试取消
            if task_id in self._active_optimizations:
                active_info = self._active_optimizations[task_id]
                engine = active_info.get('engine')
                if engine:
                    # 这里可以实现引擎的取消逻辑
                    pass
                del self._active_optimizations[task_id]
            
            # 更新任务状态
            task.status = TaskStatus.CANCELLED
            task.status_message = "任务已取消"
            task.completed_at = datetime.utcnow()
            db.session.commit()
            
            logger.info(f"优化任务 {task_id} 已取消")
            
            return {
                'success': True,
                'message': '任务已成功取消'
            }
            
        except Exception as e:
            logger.error(f"取消优化任务失败: {str(e)}")
            return {
                'success': False,
                'error': f"取消任务失败: {str(e)}"
            }
    
    def get_optimization_result(self, task_id: int) -> Dict[str, Any]:
        """获取优化结果"""
        try:
            task = OptimizationTask.query.get(task_id)
            if not task:
                return {
                    'success': False,
                    'error': f"任务 {task_id} 不存在"
                }
            
            if task.status != TaskStatus.COMPLETED:
                return {
                    'success': False,
                    'error': f"任务尚未完成: {task.status.value}"
                }
            
            # 获取优化结果
            result = OptimizationResultModel.query.filter_by(task_id=task_id).first()
            if not result:
                return {
                    'success': False,
                    'error': "未找到优化结果"
                }
            
            # 获取解决方案
            solutions = OptimizationSolutionModel.query.filter_by(result_id=result.id).all()
            
            return {
                'success': True,
                'task_id': task_id,
                'result': {
                    'id': result.id,
                    'total_waste_length': result.total_waste_length,
                    'total_cost': result.total_cost,
                    'waste_rate': result.waste_rate,
                    'execution_time': result.execution_time,
                    'statistics': result.statistics,
                    'solutions_count': len(solutions),
                    'solutions': [solution.to_dict() for solution in solutions]
                }
            }
            
        except Exception as e:
            logger.error(f"获取优化结果失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取结果失败: {str(e)}"
            }
    
    def list_optimization_tasks(self, page: int = 1, per_page: int = 20, 
                              status_filter: Optional[str] = None) -> Dict[str, Any]:
        """获取优化任务列表"""
        try:
            query = OptimizationTask.query
            
            # 状态过滤
            if status_filter:
                try:
                    status_enum = TaskStatus(status_filter)
                    query = query.filter(OptimizationTask.status == status_enum)
                except ValueError:
                    return {
                        'success': False,
                        'error': f"无效的状态过滤器: {status_filter}"
                    }
            
            # 分页
            pagination = query.order_by(OptimizationTask.created_at.desc()).paginate(
                page=page, per_page=per_page, error_out=False
            )
            
            tasks = []
            for task in pagination.items:
                task_data = {
                    'id': task.id,
                    'name': task.name,
                    'description': task.description,
                    'status': task.status.value,
                    'progress': task.progress,
                    'created_at': task.created_at.isoformat() if task.created_at else None,
                    'started_at': task.started_at.isoformat() if task.started_at else None,
                    'completed_at': task.completed_at.isoformat() if task.completed_at else None,
                    'execution_time': task.execution_time,
                    'design_steels_count': len(task.design_steel_data),
                    'module_steels_count': len(task.module_steel_data)
                }
                tasks.append(task_data)
            
            return {
                'success': True,
                'tasks': tasks,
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
            logger.error(f"获取优化任务列表失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取任务列表失败: {str(e)}"
            }
    
    def delete_optimization_task(self, task_id: int) -> Dict[str, Any]:
        """删除优化任务"""
        try:
            task = OptimizationTask.query.get(task_id)
            if not task:
                return {
                    'success': False,
                    'error': f"任务 {task_id} 不存在"
                }
            
            # 检查任务状态
            if task.status == TaskStatus.RUNNING:
                return {
                    'success': False,
                    'error': "无法删除正在运行的任务，请先取消任务"
                }
            
            # 删除相关的结果和解决方案
            results = OptimizationResultModel.query.filter_by(task_id=task_id).all()
            for result in results:
                OptimizationSolutionModel.query.filter_by(result_id=result.id).delete()
                db.session.delete(result)
            
            # 删除任务
            db.session.delete(task)
            db.session.commit()
            
            logger.info(f"优化任务 {task_id} 已删除")
            
            return {
                'success': True,
                'message': '任务已成功删除'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"删除优化任务数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"删除优化任务失败: {str(e)}")
            return {
                'success': False,
                'error': f"删除任务失败: {str(e)}"
            }
    
    def _validate_task_data(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """验证任务数据"""
        errors = []
        
        # 检查必需字段
        if 'design_steels' not in task_data or not task_data['design_steels']:
            errors.append("缺少设计钢材数据")
        
        # module_steels是可选的，如果没有提供则使用空列表
        if 'module_steels' not in task_data:
            task_data['module_steels'] = []
        
        # 验证数据格式
        if 'design_steels' in task_data:
            if not isinstance(task_data['design_steels'], list):
                errors.append("设计钢材数据必须是列表格式")
        
        if 'module_steels' in task_data:
            if not isinstance(task_data['module_steels'], list):
                errors.append("模块钢材数据必须是列表格式")
        
        return {
            'is_valid': len(errors) == 0,
            'errors': errors
        }
    
    def _prepare_optimization_data(self, task: OptimizationTask) -> Dict[str, Any]:
        """准备优化数据"""
        try:
            # 验证和处理设计钢材数据
            design_steels = []
            for i, design_data in enumerate(task.design_steel_data):
                if not self._validate_steel_data(design_data, 'design'):
                    return {
                        'success': False,
                        'error': f"设计钢材数据 {i+1} 格式错误"
                    }
                design_steels.append(design_data)
            
            # 验证和处理模块钢材数据
            module_steels = []
            for i, module_data in enumerate(task.module_steel_data):
                if not self._validate_steel_data(module_data, 'module'):
                    return {
                        'success': False,
                        'error': f"模块钢材数据 {i+1} 格式错误"
                    }
                module_steels.append(module_data)
            
            return {
                'success': True,
                'design_steels': design_steels,
                'module_steels': module_steels
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"准备优化数据失败: {str(e)}"
            }
    
    def _validate_steel_data(self, steel_data: Dict[str, Any], steel_type: str) -> bool:
        """验证钢材数据格式"""
        required_fields = ['specification', 'cross_section', 'length', 'quantity']
        
        for field in required_fields:
            if field not in steel_data:
                return False
        
        try:
            float(steel_data['length'])
            int(steel_data['quantity'])
            return True
        except (ValueError, TypeError):
            return False
    
    def _build_constraints(self, constraint_data: Dict[str, Any]) -> OptimizationConstraints:
        """构建约束条件对象"""
        # 使用约束服务获取默认约束，然后应用用户自定义约束
        default_constraints = self.constraint_service.get_default_constraints()
        
        # 应用用户自定义约束
        for key, value in constraint_data.items():
            if hasattr(default_constraints, key):
                setattr(default_constraints, key, value)
        
        return default_constraints
    
    def _build_optimization_config(self, config_data: Dict[str, Any]) -> OptimizationConfig:
        """构建优化配置对象"""
        config = OptimizationConfig()
        
        # 应用用户配置
        if 'strategy' in config_data:
            try:
                config.strategy = OptimizationStrategy(config_data['strategy'])
            except ValueError:
                pass  # 使用默认策略
        
        if 'priority' in config_data:
            try:
                config.priority = OptimizationPriority(config_data['priority'])
            except ValueError:
                pass  # 使用默认优先级
        
        if 'max_iterations' in config_data:
            config.max_iterations = int(config_data['max_iterations'])
        
        if 'timeout_seconds' in config_data:
            config.timeout_seconds = int(config_data['timeout_seconds'])
        
        return config
    
    def _save_optimization_result(self, task: OptimizationTask, 
                                optimization_result) -> Dict[str, Any]:
        """保存优化结果"""
        try:
            # 创建结果记录
            result = OptimizationResultModel(
                task_id=task.id,
                total_waste_length=optimization_result.total_waste_length,
                total_cost=optimization_result.total_cost,
                waste_rate=optimization_result.waste_rate,
                execution_time=optimization_result.execution_time,
                statistics=optimization_result.statistics,
                success=optimization_result.success,
                error_message=optimization_result.error_message,
                created_at=datetime.utcnow()
            )
            
            db.session.add(result)
            db.session.flush()  # 获取result.id
            
            # 保存解决方案
            for solution in optimization_result.solutions:
                solution_model = OptimizationSolutionModel(
                    result_id=result.id,
                    design_steel_id=solution.design_steel_id,
                    module_steel_id=solution.module_steel_id,
                    cut_length=solution.cut_length,
                    waste_length=solution.waste_length,
                    welding_segments=solution.welding_segments,
                    welding_positions=solution.welding_positions,
                    quality_score=solution.quality_score,
                    cost=solution.cost
                )
                db.session.add(solution_model)
            
            db.session.commit()
            
            return {
                'success': True,
                'result_id': result.id
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"保存优化结果数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"保存结果失败: {str(e)}"
            }
    
    def get_active_optimizations_count(self) -> int:
        """获取活动优化任务数量"""
        return len(self._active_optimizations)
    
    def get_service_statistics(self) -> Dict[str, Any]:
        """获取服务统计信息"""
        try:
            total_tasks = OptimizationTask.query.count()
            completed_tasks = OptimizationTask.query.filter_by(status=TaskStatus.COMPLETED).count()
            failed_tasks = OptimizationTask.query.filter_by(status=TaskStatus.FAILED).count()
            running_tasks = OptimizationTask.query.filter_by(status=TaskStatus.RUNNING).count()
            
            return {
                'total_tasks': total_tasks,
                'completed_tasks': completed_tasks,
                'failed_tasks': failed_tasks,
                'running_tasks': running_tasks,
                'active_optimizations': len(self._active_optimizations),
                'success_rate': (completed_tasks / max(1, total_tasks)) * 100
            }
            
        except Exception as e:
            logger.error(f"获取服务统计信息失败: {str(e)}")
            return {
                'error': f"获取统计信息失败: {str(e)}"
            }