# -*- coding: utf-8 -*-
"""
优化任务模块
实现钢材优化的异步任务处理
"""

import logging
import time
import traceback
from datetime import datetime
from typing import Dict, List, Any, Optional
from celery import current_task
from celery.exceptions import Retry

from app.celery_app import celery_app, task_with_retry
from app.models import db, OptimizationTask, DesignSteel, ModuleSteel, Remainder
from app.services import OptimizationService
from app.core.optimizer import OptimizationEngine
from app.utils.exceptions import OptimizationError, ValidationError

logger = logging.getLogger(__name__)


# ========== 优化任务 ==========

@task_with_retry(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 3, 'countdown': 60},
    queue='optimization'
)
def optimize_steel_task(self, task_id: int, design_steels: List[Dict], 
                       module_steels: List[Dict], remainders: List[Dict] = None,
                       constraints: Dict = None, algorithm: str = 'genetic',
                       options: Dict = None) -> Dict[str, Any]:
    """
    执行钢材优化任务
    
    Args:
        task_id: 任务ID
        design_steels: 设计钢材列表
        module_steels: 模块钢材列表
        remainders: 余料列表
        constraints: 约束条件
        algorithm: 优化算法
        options: 优化选项
        
    Returns:
        Dict: 优化结果
    """
    try:
        # 更新任务状态为运行中
        _update_task_status(task_id, 'running', progress=0)
        
        logger.info(f"开始执行优化任务 {task_id}")
        
        # 验证输入数据
        _validate_optimization_input(design_steels, module_steels)
        
        # 更新进度
        _update_task_progress(task_id, 10, "输入数据验证完成")
        
        # 初始化优化引擎
        engine = OptimizationEngine(
            algorithm=algorithm,
            constraints=constraints or {},
            options=options or {}
        )
        
        # 更新进度
        _update_task_progress(task_id, 20, "优化引擎初始化完成")
        
        # 设置进度回调
        def progress_callback(progress: int, message: str = None):
            # 将优化引擎的进度映射到20-90%
            mapped_progress = 20 + int(progress * 0.7)
            _update_task_progress(task_id, mapped_progress, message)
        
        engine.set_progress_callback(progress_callback)
        
        # 执行优化
        start_time = time.time()
        
        result = engine.optimize(
            design_steels=design_steels,
            module_steels=module_steels,
            remainders=remainders or []
        )
        
        execution_time = time.time() - start_time
        
        # 更新进度
        _update_task_progress(task_id, 90, "优化计算完成")
        
        # 处理优化结果
        processed_result = _process_optimization_result(
            task_id, result, execution_time
        )
        
        # 更新任务状态为完成
        _update_task_status(
            task_id, 'completed', 
            progress=100, 
            result=processed_result,
            message="优化任务完成"
        )
        
        logger.info(f"优化任务 {task_id} 完成，耗时 {execution_time:.2f} 秒")
        
        return processed_result
        
    except ValidationError as e:
        error_msg = f"输入数据验证失败: {str(e)}"
        logger.error(f"优化任务 {task_id} 失败: {error_msg}")
        _update_task_status(task_id, 'failed', error=error_msg)
        raise
        
    except OptimizationError as e:
        error_msg = f"优化计算失败: {str(e)}"
        logger.error(f"优化任务 {task_id} 失败: {error_msg}")
        _update_task_status(task_id, 'failed', error=error_msg)
        raise
        
    except Exception as e:
        error_msg = f"未知错误: {str(e)}"
        logger.error(f"优化任务 {task_id} 失败: {error_msg}")
        logger.error(f"错误堆栈: {traceback.format_exc()}")
        _update_task_status(task_id, 'failed', error=error_msg)
        
        # 如果是可重试的错误，抛出Retry异常
        if self.request.retries < self.max_retries:
            logger.info(f"优化任务 {task_id} 将在 60 秒后重试 (第 {self.request.retries + 1} 次)")
            raise self.retry(countdown=60, exc=e)
        
        raise


@task_with_retry(
    bind=True,
    queue='optimization'
)
def batch_optimize_task(self, batch_id: str, task_configs: List[Dict]) -> Dict[str, Any]:
    """
    批量优化任务
    
    Args:
        batch_id: 批次ID
        task_configs: 任务配置列表
        
    Returns:
        Dict: 批量优化结果
    """
    try:
        logger.info(f"开始执行批量优化任务 {batch_id}，包含 {len(task_configs)} 个子任务")
        
        results = []
        total_tasks = len(task_configs)
        
        for i, config in enumerate(task_configs):
            try:
                # 更新批次进度
                progress = int((i / total_tasks) * 100)
                current_task.update_state(
                    state='PROGRESS',
                    meta={
                        'current': i,
                        'total': total_tasks,
                        'progress': progress,
                        'message': f"正在处理第 {i + 1} 个任务"
                    }
                )
                
                # 执行单个优化任务
                result = optimize_steel_task.apply_async(
                    args=[
                        config['task_id'],
                        config['design_steels'],
                        config['module_steels'],
                        config.get('remainders'),
                        config.get('constraints'),
                        config.get('algorithm', 'genetic'),
                        config.get('options')
                    ]
                ).get()
                
                results.append({
                    'task_id': config['task_id'],
                    'status': 'success',
                    'result': result
                })
                
            except Exception as e:
                logger.error(f"批量优化任务 {batch_id} 中的子任务 {config['task_id']} 失败: {str(e)}")
                results.append({
                    'task_id': config['task_id'],
                    'status': 'failed',
                    'error': str(e)
                })
        
        # 统计结果
        success_count = sum(1 for r in results if r['status'] == 'success')
        failed_count = total_tasks - success_count
        
        batch_result = {
            'batch_id': batch_id,
            'total_tasks': total_tasks,
            'success_count': success_count,
            'failed_count': failed_count,
            'results': results,
            'completed_at': datetime.now().isoformat()
        }
        
        logger.info(f"批量优化任务 {batch_id} 完成，成功 {success_count} 个，失败 {failed_count} 个")
        
        return batch_result
        
    except Exception as e:
        logger.error(f"批量优化任务 {batch_id} 失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='optimization')
def cancel_optimization_task(self, task_id: int) -> Dict[str, Any]:
    """
    取消优化任务
    
    Args:
        task_id: 任务ID
        
    Returns:
        Dict: 取消结果
    """
    try:
        logger.info(f"取消优化任务 {task_id}")
        
        # 更新任务状态为已取消
        _update_task_status(task_id, 'cancelled', message="任务已被用户取消")
        
        # 这里可以添加更多的清理逻辑
        # 例如：停止正在运行的优化计算、清理临时文件等
        
        return {
            'task_id': task_id,
            'status': 'cancelled',
            'cancelled_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"取消优化任务 {task_id} 失败: {str(e)}")
        raise


# ========== 辅助函数 ==========

def _validate_optimization_input(design_steels: List[Dict], module_steels: List[Dict]):
    """
    验证优化输入数据
    
    Args:
        design_steels: 设计钢材列表
        module_steels: 模块钢材列表
        
    Raises:
        ValidationError: 验证失败时抛出
    """
    if not design_steels:
        raise ValidationError("设计钢材列表不能为空")
    
    if not module_steels:
        raise ValidationError("模块钢材列表不能为空")
    
    # 验证设计钢材数据
    for i, steel in enumerate(design_steels):
        if not isinstance(steel, dict):
            raise ValidationError(f"设计钢材 {i} 数据格式错误")
        
        required_fields = ['length', 'quantity', 'material']
        for field in required_fields:
            if field not in steel:
                raise ValidationError(f"设计钢材 {i} 缺少必需字段: {field}")
        
        if steel['length'] <= 0:
            raise ValidationError(f"设计钢材 {i} 长度必须大于0")
        
        if steel['quantity'] <= 0:
            raise ValidationError(f"设计钢材 {i} 数量必须大于0")
    
    # 验证模块钢材数据
    for i, steel in enumerate(module_steels):
        if not isinstance(steel, dict):
            raise ValidationError(f"模块钢材 {i} 数据格式错误")
        
        required_fields = ['length', 'quantity', 'material']
        for field in required_fields:
            if field not in steel:
                raise ValidationError(f"模块钢材 {i} 缺少必需字段: {field}")
        
        if steel['length'] <= 0:
            raise ValidationError(f"模块钢材 {i} 长度必须大于0")
        
        if steel['quantity'] <= 0:
            raise ValidationError(f"模块钢材 {i} 数量必须大于0")


def _update_task_status(task_id: int, status: str, progress: int = None, 
                       result: Dict = None, error: str = None, message: str = None):
    """
    更新任务状态
    
    Args:
        task_id: 任务ID
        status: 任务状态
        progress: 进度百分比
        result: 任务结果
        error: 错误信息
        message: 状态消息
    """
    try:
        task = OptimizationTask.query.get(task_id)
        if task:
            task.status = status
            if progress is not None:
                task.progress = progress
            if result is not None:
                task.result = result
            if error is not None:
                task.error_message = error
            if message is not None:
                task.status_message = message
            
            task.updated_at = datetime.now()
            
            if status in ['completed', 'failed', 'cancelled']:
                task.completed_at = datetime.now()
            
            db.session.commit()
            
    except Exception as e:
        logger.error(f"更新任务状态失败: {str(e)}")
        db.session.rollback()


def _update_task_progress(task_id: int, progress: int, message: str = None):
    """
    更新任务进度
    
    Args:
        task_id: 任务ID
        progress: 进度百分比
        message: 进度消息
    """
    # 更新Celery任务状态
    if current_task:
        current_task.update_state(
            state='PROGRESS',
            meta={
                'progress': progress,
                'message': message or f"进度: {progress}%"
            }
        )
    
    # 更新数据库中的任务状态
    _update_task_status(task_id, 'running', progress=progress, message=message)


def _process_optimization_result(task_id: int, result: Dict, execution_time: float) -> Dict[str, Any]:
    """
    处理优化结果
    
    Args:
        task_id: 任务ID
        result: 原始优化结果
        execution_time: 执行时间
        
    Returns:
        Dict: 处理后的结果
    """
    try:
        processed_result = {
            'task_id': task_id,
            'execution_time': execution_time,
            'optimization_result': result,
            'statistics': {
                'total_design_steels': len(result.get('design_steels', [])),
                'total_module_steels': len(result.get('module_steels', [])),
                'total_cuts': len(result.get('cutting_plan', [])),
                'material_utilization': result.get('statistics', {}).get('material_utilization', 0),
                'waste_rate': result.get('statistics', {}).get('waste_rate', 0),
                'cost_savings': result.get('statistics', {}).get('cost_savings', 0)
            },
            'generated_at': datetime.now().isoformat()
        }
        
        return processed_result
        
    except Exception as e:
        logger.error(f"处理优化结果失败: {str(e)}")
        return {
            'task_id': task_id,
            'execution_time': execution_time,
            'optimization_result': result,
            'error': f"结果处理失败: {str(e)}",
            'generated_at': datetime.now().isoformat()
        }


# ========== 任务监控函数 ==========

def get_optimization_task_status(task_id: int) -> Dict[str, Any]:
    """
    获取优化任务状态
    
    Args:
        task_id: 任务ID
        
    Returns:
        Dict: 任务状态信息
    """
    try:
        task = OptimizationTask.query.get(task_id)
        if not task:
            return {'error': '任务不存在'}
        
        return {
            'task_id': task_id,
            'status': task.status,
            'progress': task.progress,
            'message': task.status_message,
            'created_at': task.created_at.isoformat() if task.created_at else None,
            'updated_at': task.updated_at.isoformat() if task.updated_at else None,
            'completed_at': task.completed_at.isoformat() if task.completed_at else None,
            'error': task.error_message
        }
        
    except Exception as e:
        logger.error(f"获取任务状态失败: {str(e)}")
        return {'error': f"获取任务状态失败: {str(e)}"}


def get_active_optimization_tasks() -> List[Dict[str, Any]]:
    """
    获取活跃的优化任务列表
    
    Returns:
        List: 活跃任务列表
    """
    try:
        active_tasks = OptimizationTask.query.filter(
            OptimizationTask.status.in_(['pending', 'running'])
        ).all()
        
        return [
            {
                'task_id': task.id,
                'status': task.status,
                'progress': task.progress,
                'created_at': task.created_at.isoformat() if task.created_at else None,
                'algorithm': task.algorithm,
                'priority': task.priority
            }
            for task in active_tasks
        ]
        
    except Exception as e:
        logger.error(f"获取活跃任务失败: {str(e)}")
        return []