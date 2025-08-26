# -*- coding: utf-8 -*-
"""
优化任务控制器
提供钢材优化相关的RESTful接口
"""

import logging
from flask import Blueprint, request, jsonify, current_app
from marshmallow import Schema, fields, ValidationError, validate
from typing import Dict, Any, Optional

from app.services.optimization_service import OptimizationService
from app.services.validation_service import ValidationService
from app.models.optimization import OptimizationTask, TaskStatus
from app.utils.response import success_response, error_response, paginated_response
from app.utils.auth import require_auth, get_current_user
from app.utils.cache import cache_key, invalidate_cache

logger = logging.getLogger(__name__)

# 创建蓝图
optimization_bp = Blueprint('optimization', __name__)

# 初始化服务
optimization_service = OptimizationService()
validation_service = ValidationService()


# ========== 请求数据验证模式 ==========

class DesignSteelSchema(Schema):
    """设计钢材数据模式"""
    specification = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    cross_section = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    length = fields.Float(required=True, validate=validate.Range(min=0.1))
    quantity = fields.Int(required=True, validate=validate.Range(min=1))
    material_grade = fields.Str(allow_none=True, validate=validate.Length(max=20))
    quality_grade = fields.Str(allow_none=True, validate=validate.Length(max=10))
    weight = fields.Float(allow_none=True, validate=validate.Range(min=0))
    unit_price = fields.Float(allow_none=True, validate=validate.Range(min=0))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=500))


class OptimizationTaskSchema(Schema):
    """优化任务数据模式"""
    name = fields.Str(required=True, validate=validate.Length(min=1, max=200))
    description = fields.Str(allow_none=True, validate=validate.Length(max=1000))
    design_steels = fields.List(fields.Nested(DesignSteelSchema), required=True, validate=validate.Length(min=1))
    algorithm_type = fields.Str(allow_none=True, validate=validate.OneOf(['greedy', 'genetic', 'simulated_annealing', 'dynamic_programming']))
    priority = fields.Str(allow_none=True, validate=validate.OneOf(['low', 'medium', 'high', 'urgent']))
    constraints_id = fields.Int(allow_none=True, validate=validate.Range(min=1))
    use_remainders = fields.Bool()
    max_execution_time = fields.Int(allow_none=True, validate=validate.Range(min=1, max=3600))
    config = fields.Dict(allow_none=True)


class TaskQuerySchema(Schema):
    """任务查询参数模式"""
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    status = fields.Str(allow_none=True, validate=validate.OneOf(['pending', 'running', 'completed', 'failed', 'cancelled']))
    algorithm_type = fields.Str(allow_none=True)
    priority = fields.Str(allow_none=True)
    created_after = fields.DateTime(allow_none=True)
    created_before = fields.DateTime(allow_none=True)
    search = fields.Str(allow_none=True, validate=validate.Length(max=100))
    sort_by = fields.Str(load_default='created_at', validate=validate.OneOf(['created_at', 'updated_at', 'name', 'priority', 'status']))
    sort_order = fields.Str(load_default='desc', validate=validate.OneOf(['asc', 'desc']))


# ========== 路由处理函数 ==========

@optimization_bp.route('/tasks', methods=['POST'])
@require_auth
def create_task():
    """创建优化任务"""
    try:
        # 记录接收到的请求数据
        request_data = request.json or {}
        logger.info(f"接收到的请求数据: {request_data}")
        
        # 验证请求数据
        schema = OptimizationTaskSchema()
        try:
            data = schema.load(request_data)
            logger.info(f"Schema验证通过，解析后的数据: {data}")
        except ValidationError as e:
            logger.error(f"Schema验证失败: {e.messages}")
            return error_response('请求数据验证失败', 400, details=e.messages)
        
        # 获取当前用户
        current_user = get_current_user()
        logger.info(f"当前用户: {current_user}")
        
        # 业务数据验证
        validation_result = validation_service.validate_optimization_task(data)
        logger.info(f"业务验证结果: {validation_result}")
        if not validation_result['valid']:
            logger.error(f"业务验证失败: {validation_result.get('errors', [])}")
            return error_response('数据验证失败', 400, details=validation_result.get('errors', []))
        
        # 创建任务
        task_data = {
            'name': data['name'],
            'description': data.get('description'),
            'design_steels': data['design_steels'],
            'algorithm_type': data.get('algorithm_type', 'greedy'),
            'priority': data.get('priority', 'medium'),
            'constraints_id': data.get('constraints_id'),
            'use_remainders': data.get('use_remainders', True),
            'max_execution_time': data.get('max_execution_time'),
            'config': data.get('config', {}),
            'user_id': current_user['id'] if current_user else None
        }
        result = optimization_service.create_optimization_task(task_data)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache('optimization_tasks_*')
            
            logger.info(f"创建优化任务成功: {result['task_id']}")
            return success_response(
                data={
                    'task_id': result['task_id'],
                    'message': result.get('message', '任务创建成功')
                },
                message='优化任务创建成功',
                code=201
            )
        else:
            return error_response(result['error'], 400)
            
    except Exception as e:
        logger.error(f"创建优化任务失败: {str(e)}")
        return error_response('创建任务失败', 500)


@optimization_bp.route('/tasks/<int:task_id>', methods=['GET'])
@require_auth
def get_task(task_id: int):
    """获取优化任务详情"""
    try:
        result = optimization_service.get_optimization_status(task_id)
        
        if result['success']:
            return success_response(
                '获取任务成功',
                data=result
            )
        else:
            return error_response(result['error'], 404)
            
    except Exception as e:
        logger.error(f"获取优化任务失败: {str(e)}")
        return error_response('获取任务失败', 500)


@optimization_bp.route('/tasks', methods=['GET'])
@require_auth
def list_tasks():
    """获取优化任务列表"""
    try:
        # 验证查询参数
        schema = TaskQuerySchema()
        try:
            params = schema.load(request.args)
        except ValidationError as e:
            return error_response('查询参数验证失败', 400)
        
        # 构建过滤条件
        filters = {}
        if params.get('status'):
            filters['status'] = params['status']
        if params.get('algorithm_type'):
            filters['algorithm_type'] = params['algorithm_type']
        if params.get('priority'):
            filters['priority'] = params['priority']
        if params.get('created_after'):
            filters['created_after'] = params['created_after']
        if params.get('created_before'):
            filters['created_before'] = params['created_before']
        if params.get('search'):
            filters['search'] = params['search']
        
        # 获取当前用户
        current_user = get_current_user()
        if current_user:
            filters['user_id'] = current_user['id']
        
        result = optimization_service.list_tasks(
            page=params['page'],
            per_page=params['per_page'],
            filters=filters,
            sort_by=params['sort_by'],
            sort_order=params['sort_order']
        )
        
        if result['success']:
            return paginated_response(
                data=result['tasks'],
                total=result['pagination']['total'],
                page=result['pagination']['page'],
                per_page=result['pagination']['per_page'],
                message='获取任务列表成功'
            )
        else:
            return error_response(result['error'], 400)
            
    except Exception as e:
        logger.error(f"获取优化任务列表失败: {str(e)}")
        return error_response('获取任务列表失败', 500)


@optimization_bp.route('/tasks/<int:task_id>/execute', methods=['POST'])
@require_auth
def execute_task(task_id: int):
    """执行优化任务"""
    try:
        # 检查任务是否存在
        task_result = optimization_service.get_optimization_status(task_id)
        if not task_result['success']:
            return error_response('任务不存在', 404)
        
        task = task_result
        
        # 检查任务状态
        if task['status'] not in ['pending', 'failed']:
            return error_response(f"任务状态为 {task['status']}，无法执行"), 400
        
        # 获取执行选项
        data = request.json or {}
        async_execution = data.get('async', True)
        
        # 执行任务
        result = optimization_service.execute_optimization(task_id)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache(f'optimization_task_{task_id}')
            invalidate_cache('optimization_tasks_*')
            
            logger.info(f"执行优化任务成功: {task_id}")
            return success_response(
                '任务执行成功',
                data={
                    'task_id': task_id,
                    'execution_id': result.get('execution_id'),
                    'async': async_execution
                }
            )
        else:
            return error_response(result['error'], 400)
            
    except Exception as e:
        logger.error(f"执行优化任务失败: {str(e)}")
        return error_response('执行任务失败', 500)


@optimization_bp.route('/tasks/<int:task_id>/status', methods=['GET'])
@require_auth
def get_task_status(task_id: int):
    """获取任务执行状态"""
    try:
        result = optimization_service.get_optimization_status(task_id)
        
        if result['success']:
            return success_response(
                '获取任务状态成功',
                data=result
            )
        else:
            return error_response(result['error'], 404)
            
    except Exception as e:
        logger.error(f"获取任务状态失败: {str(e)}")
        return error_response('获取任务状态失败', 500)


@optimization_bp.route('/tasks/<int:task_id>/cancel', methods=['POST'])
@require_auth
def cancel_task(task_id: int):
    """取消优化任务"""
    try:
        result = optimization_service.cancel_task(task_id)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache(f'optimization_task_{task_id}')
            invalidate_cache('optimization_tasks_*')
            
            logger.info(f"取消优化任务成功: {task_id}")
            return success_response('任务取消成功')
        else:
            return error_response(result['error'], 400)
            
    except Exception as e:
        logger.error(f"取消优化任务失败: {str(e)}")
        return error_response('取消任务失败', 500)


@optimization_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
@require_auth
def delete_task(task_id: int):
    """删除优化任务"""
    try:
        result = optimization_service.delete_task(task_id)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache(f'optimization_task_{task_id}')
            invalidate_cache('optimization_tasks_*')
            
            logger.info(f"删除优化任务成功: {task_id}")
            return success_response('任务删除成功')
        else:
            return error_response(result['error'], 400)
            
    except Exception as e:
        logger.error(f"删除优化任务失败: {str(e)}")
        return error_response('删除任务失败', 500)


@optimization_bp.route('/tasks/<int:task_id>/results', methods=['GET'])
@require_auth
def get_task_results(task_id: int):
    """获取优化结果"""
    try:
        result = optimization_service.get_optimization_result(task_id)
        
        if result['success']:
            return success_response(
                '获取优化结果成功',
                data=result['result']
            )
        else:
            return error_response(result['error'], 404)
            
    except Exception as e:
        logger.error(f"获取优化结果失败: {str(e)}")
        return error_response('获取优化结果失败', 500)


@optimization_bp.route('/tasks/<int:task_id>/results/<int:result_id>', methods=['GET'])
@require_auth
def get_result_detail(task_id: int, result_id: int):
    """获取优化结果详情"""
    try:
        result = optimization_service.get_optimization_result_detail(task_id, result_id)
        
        if result['success']:
            return success_response(
                '获取结果详情成功',
                data=result['result']
            )
        else:
            return error_response(result['error'], 404)
            
    except Exception as e:
        logger.error(f"获取结果详情失败: {str(e)}")
        return error_response('获取结果详情失败', 500)


@optimization_bp.route('/algorithms', methods=['GET'])
@require_auth
def get_algorithms():
    """获取可用算法列表"""
    try:
        algorithms = [
            {
                'type': 'greedy',
                'name': '贪心算法',
                'description': '快速求解，适合简单场景',
                'complexity': 'O(n log n)',
                'recommended_for': '小规模数据，快速结果'
            },
            {
                'type': 'genetic',
                'name': '遗传算法',
                'description': '全局优化，适合复杂约束',
                'complexity': 'O(n²)',
                'recommended_for': '中大规模数据，高质量结果'
            },
            {
                'type': 'simulated_annealing',
                'name': '模拟退火算法',
                'description': '避免局部最优，平衡质量和速度',
                'complexity': 'O(n log n)',
                'recommended_for': '中等规模数据，平衡性能'
            },
            {
                'type': 'dynamic_programming',
                'name': '动态规划算法',
                'description': '精确求解，适合特定问题',
                'complexity': 'O(n³)',
                'recommended_for': '小规模数据，最优解'
            }
        ]
        
        return success_response(
            '获取算法列表成功',
            data=algorithms
        )
        
    except Exception as e:
        logger.error(f"获取算法列表失败: {str(e)}")
        return error_response('获取算法列表失败', details=str(e)), 500


@optimization_bp.route('/statistics', methods=['GET'])
@require_auth
def get_statistics():
    """获取优化统计信息"""
    try:
        result = optimization_service.get_service_statistics()
        
        if result['success']:
            return success_response(
                '获取统计信息成功',
                data=result['statistics']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取统计信息失败: {str(e)}")
        return error_response('获取统计信息失败', details=str(e)), 500


@optimization_bp.route('/tasks/batch', methods=['POST'])
@require_auth
def create_batch_tasks():
    """批量创建优化任务"""
    try:
        data = request.json or {}
        tasks_data = data.get('tasks', [])
        
        if not tasks_data:
            return error_response('任务列表不能为空'), 400
        
        if len(tasks_data) > 50:  # 限制批量数量
            return error_response('批量任务数量不能超过50个'), 400
        
        # 验证每个任务数据
        schema = OptimizationTaskSchema()
        validated_tasks = []
        
        for i, task_data in enumerate(tasks_data):
            try:
                validated_task = schema.load(task_data)
                validated_tasks.append(validated_task)
            except ValidationError as e:
                return error_response(
                    f'第 {i+1} 个任务数据验证失败',
                    details=e.messages
                ), 400
        
        # 获取当前用户
        current_user = get_current_user()
        
        # 批量创建任务
        results = []
        success_count = 0
        
        for i, task_data in enumerate(validated_tasks):
            try:
                result = optimization_service.create_task(
                    name=task_data['name'],
                    description=task_data.get('description'),
                    design_steels=task_data['design_steels'],
                    algorithm_type=task_data.get('algorithm_type', 'greedy'),
                    priority=task_data.get('priority', 'medium'),
                    constraints_id=task_data.get('constraints_id'),
                    use_remainders=task_data.get('use_remainders', True),
                    max_execution_time=task_data.get('max_execution_time'),
                    config=task_data.get('config', {}),
                    user_id=current_user['id'] if current_user else None
                )
                
                if result['success']:
                    success_count += 1
                    results.append({
                        'index': i,
                        'success': True,
                        'task_id': result['task_id']
                    })
                else:
                    results.append({
                        'index': i,
                        'success': False,
                        'error': result['error']
                    })
                    
            except Exception as e:
                results.append({
                    'index': i,
                    'success': False,
                    'error': str(e)
                })
        
        # 清除相关缓存
        if success_count > 0:
            invalidate_cache('optimization_tasks_*')
        
        logger.info(f"批量创建任务完成: 成功 {success_count}/{len(tasks_data)}")
        
        return success_response(
            f'批量创建任务完成，成功 {success_count}/{len(tasks_data)} 个',
            data={
                'total_count': len(tasks_data),
                'success_count': success_count,
                'failed_count': len(tasks_data) - success_count,
                'results': results
            }
        )
        
    except Exception as e:
        logger.error(f"批量创建任务失败: {str(e)}")
        return error_response('批量创建任务失败', details=str(e)), 500


# ========== 错误处理 ==========

@optimization_bp.errorhandler(ValidationError)
def handle_validation_error(e):
    """处理数据验证错误"""
    return error_response('数据验证失败', details=e.messages), 400


@optimization_bp.errorhandler(404)
def handle_not_found(e):
    """处理404错误"""
    return error_response('资源不存在', 404)


@optimization_bp.errorhandler(500)
def handle_internal_error(e):
    """处理500错误"""
    logger.error(f"内部服务器错误: {str(e)}")
    return error_response('内部服务器错误', 500)