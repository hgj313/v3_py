# -*- coding: utf-8 -*-
"""
约束管理控制器
提供约束条件的RESTful接口
"""

import logging
from flask import Blueprint, request, jsonify, current_app
from marshmallow import Schema, fields, ValidationError, validate
from typing import Dict, Any, Optional

from app.services.constraint_service import ConstraintService
from app.services.validation_service import ValidationService
from app.utils.response import success_response, error_response, paginated_response
from app.utils.auth import require_auth, get_current_user
from app.utils.cache import cache_key, invalidate_cache

logger = logging.getLogger(__name__)

# 创建蓝图
constraint_bp = Blueprint('constraint', __name__)

# 初始化服务
constraint_service = ConstraintService()
validation_service = ValidationService()


# ========== 请求数据验证模式 ==========

class ConstraintSchema(Schema):
    """约束条件数据模式"""
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    type = fields.Str(required=True, validate=validate.OneOf([
        'length', 'quantity', 'specification', 'cross_section', 'material_grade',
        'quality', 'cost', 'waste_rate', 'utilization_rate', 'welding', 'batch'
    ]))
    category = fields.Str(required=True, validate=validate.OneOf(['design_steel', 'module_steel', 'optimization']))
    operator = fields.Str(required=True, validate=validate.OneOf(['eq', 'ne', 'gt', 'gte', 'lt', 'lte', 'in', 'not_in', 'contains', 'not_contains']))
    value = fields.Raw(required=True)  # 可以是任意类型的值
    description = fields.Str(allow_none=True, validate=validate.Length(max=500))
    is_active = fields.Bool(load_default=True)
    priority = fields.Int(load_default=1, validate=validate.Range(min=1, max=10))
    error_message = fields.Str(allow_none=True, validate=validate.Length(max=200))
    warning_message = fields.Str(allow_none=True, validate=validate.Length(max=200))
    metadata = fields.Dict(allow_none=True)


class ConstraintQuerySchema(Schema):
    """约束查询参数模式"""
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    type = fields.Str(allow_none=True, validate=validate.OneOf([
        'length', 'quantity', 'specification', 'cross_section', 'material_grade',
        'quality', 'cost', 'waste_rate', 'utilization_rate', 'welding', 'batch'
    ]))
    category = fields.Str(allow_none=True, validate=validate.OneOf(['design_steel', 'module_steel', 'optimization']))
    is_active = fields.Bool(allow_none=True)
    search = fields.Str(allow_none=True, validate=validate.Length(max=100))
    sort_by = fields.Str(load_default='created_at', validate=validate.OneOf(['created_at', 'updated_at', 'name', 'type', 'priority']))
    sort_order = fields.Str(load_default='desc', validate=validate.OneOf(['asc', 'desc']))


class ValidationRequestSchema(Schema):
    """验证请求数据模式"""
    data = fields.Dict(required=True)
    constraint_ids = fields.List(fields.Int(validate=validate.Range(min=1)), allow_none=True)


class BatchOperationSchema(Schema):
    """批量操作数据模式"""
    ids = fields.List(fields.Int(validate=validate.Range(min=1)), required=True, validate=validate.Length(min=1, max=100))
    operation = fields.Str(required=True, validate=validate.OneOf(['delete', 'activate', 'deactivate', 'update_priority']))
    data = fields.Dict(allow_none=True)


# ========== 约束基础路由 ==========

@constraint_bp.route('/', methods=['POST'])
@require_auth
def create_constraint():
    """创建约束条件"""
    try:
        # 验证请求数据
        schema = ConstraintSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 创建约束
        result = constraint_service.create_constraint(data)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache('constraints_*')
            
            logger.info(f"创建约束成功: {result['constraint_id']}")
            return success_response(
                '约束创建成功',
                data={
                    'constraint_id': result['constraint_id'],
                    'constraint': result['constraint']
                }
            ), 201
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"创建约束失败: {str(e)}")
        return error_response('创建约束失败', details=str(e)), 500


@constraint_bp.route('/<int:constraint_id>', methods=['GET'])
@require_auth
def get_constraint(constraint_id: int):
    """获取约束详情"""
    try:
        result = constraint_service.get_constraint(constraint_id)
        
        if result['success']:
            return success_response(
                '获取约束成功',
                data=result['constraint']
            )
        else:
            return error_response(result['error']), 404
            
    except Exception as e:
        logger.error(f"获取约束失败: {str(e)}")
        return error_response('获取约束失败', details=str(e)), 500


@constraint_bp.route('/', methods=['GET'])
@require_auth
def list_constraints():
    """获取约束列表"""
    try:
        # 验证查询参数
        schema = ConstraintQuerySchema()
        try:
            params = schema.load(request.args)
        except ValidationError as e:
            return error_response('查询参数验证失败', details=e.messages), 400
        
        # 构建过滤条件
        filters = {}
        for key in ['type', 'category', 'is_active', 'search']:
            if params.get(key) is not None:
                filters[key] = params[key]
        
        result = constraint_service.list_constraints(
            page=params['page'],
            per_page=params['per_page'],
            filters=filters,
            sort_by=params['sort_by'],
            sort_order=params['sort_order']
        )
        
        if result['success']:
            return paginated_response(
                '获取约束列表成功',
                data=result['constraints'],
                pagination=result['pagination']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取约束列表失败: {str(e)}")
        return error_response('获取约束列表失败', details=str(e)), 500


@constraint_bp.route('/<int:constraint_id>', methods=['PUT'])
@require_auth
def update_constraint(constraint_id: int):
    """更新约束条件"""
    try:
        # 验证请求数据
        schema = ConstraintSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 更新约束
        result = constraint_service.update_constraint(constraint_id, data)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache(f'constraint_{constraint_id}')
            invalidate_cache('constraints_*')
            
            logger.info(f"更新约束成功: {constraint_id}")
            return success_response(
                '约束更新成功',
                data=result['constraint']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"更新约束失败: {str(e)}")
        return error_response('更新约束失败', details=str(e)), 500


@constraint_bp.route('/<int:constraint_id>', methods=['DELETE'])
@require_auth
def delete_constraint(constraint_id: int):
    """删除约束条件"""
    try:
        result = constraint_service.delete_constraint(constraint_id)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache(f'constraint_{constraint_id}')
            invalidate_cache('constraints_*')
            
            logger.info(f"删除约束成功: {constraint_id}")
            return success_response('约束删除成功')
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"删除约束失败: {str(e)}")
        return error_response('删除约束失败', details=str(e)), 500


# ========== 验证路由 ==========

@constraint_bp.route('/validate/design-steel', methods=['POST'])
@require_auth
def validate_design_steel():
    """验证设计钢材数据"""
    try:
        # 验证请求数据
        schema = ValidationRequestSchema()
        try:
            request_data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 执行验证
        result = constraint_service.validate_design_steel(
            data=request_data['data'],
            constraint_ids=request_data.get('constraint_ids')
        )
        
        return success_response(
            '设计钢材验证完成',
            data=result
        )
        
    except Exception as e:
        logger.error(f"验证设计钢材失败: {str(e)}")
        return error_response('验证设计钢材失败', details=str(e)), 500


@constraint_bp.route('/validate/module-steel', methods=['POST'])
@require_auth
def validate_module_steel():
    """验证模块钢材数据"""
    try:
        # 验证请求数据
        schema = ValidationRequestSchema()
        try:
            request_data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 执行验证
        result = constraint_service.validate_module_steel(
            data=request_data['data'],
            constraint_ids=request_data.get('constraint_ids')
        )
        
        return success_response(
            '模块钢材验证完成',
            data=result
        )
        
    except Exception as e:
        logger.error(f"验证模块钢材失败: {str(e)}")
        return error_response('验证模块钢材失败', details=str(e)), 500


@constraint_bp.route('/validate/solution', methods=['POST'])
@require_auth
def validate_solution():
    """验证优化解决方案"""
    try:
        # 验证请求数据
        schema = ValidationRequestSchema()
        try:
            request_data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 执行验证
        result = constraint_service.validate_solution(
            solution=request_data['data'],
            constraint_ids=request_data.get('constraint_ids')
        )
        
        return success_response(
            '解决方案验证完成',
            data=result
        )
        
    except Exception as e:
        logger.error(f"验证解决方案失败: {str(e)}")
        return error_response('验证解决方案失败', details=str(e)), 500


# ========== 模板和默认约束路由 ==========

@constraint_bp.route('/templates', methods=['GET'])
@require_auth
def get_constraint_templates():
    """获取约束模板"""
    try:
        category = request.args.get('category')
        
        result = constraint_service.get_constraint_templates(category)
        
        if result['success']:
            return success_response(
                '获取约束模板成功',
                data=result['templates']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取约束模板失败: {str(e)}")
        return error_response('获取约束模板失败', details=str(e)), 500


@constraint_bp.route('/defaults', methods=['GET'])
@require_auth
def get_default_constraints():
    """获取默认约束"""
    try:
        category = request.args.get('category')
        
        result = constraint_service.get_default_constraints(category)
        
        if result['success']:
            return success_response(
                '获取默认约束成功',
                data=result['constraints']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取默认约束失败: {str(e)}")
        return error_response('获取默认约束失败', details=str(e)), 500


@constraint_bp.route('/defaults', methods=['POST'])
@require_auth
def create_default_constraints():
    """创建默认约束"""
    try:
        data = request.json or {}
        category = data.get('category')
        
        if not category:
            return error_response('必须指定约束类别'), 400
        
        result = constraint_service.create_default_constraints(category)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache('constraints_*')
            
            logger.info(f"创建默认约束成功: {category}")
            return success_response(
                '默认约束创建成功',
                data=result
            ), 201
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"创建默认约束失败: {str(e)}")
        return error_response('创建默认约束失败', details=str(e)), 500


# ========== 批量操作路由 ==========

@constraint_bp.route('/batch', methods=['POST'])
@require_auth
def batch_create_constraints():
    """批量创建约束"""
    try:
        data = request.json or {}
        constraints_data = data.get('constraints', [])
        
        if not constraints_data:
            return error_response('约束列表不能为空'), 400
        
        if len(constraints_data) > 50:  # 限制批量数量
            return error_response('批量约束数量不能超过50个'), 400
        
        # 验证每个约束数据
        schema = ConstraintSchema(many=True)
        try:
            validated_constraints = schema.load(constraints_data)
        except ValidationError as e:
            return error_response('约束数据验证失败', details=e.messages), 400
        
        # 批量创建
        result = constraint_service.batch_create_constraints(validated_constraints)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache('constraints_*')
            
            logger.info(f"批量创建约束成功: {result['success_count']}/{len(constraints_data)}")
            return success_response(
                f'批量创建完成，成功 {result["success_count"]}/{len(constraints_data)} 个',
                data=result
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"批量创建约束失败: {str(e)}")
        return error_response('批量创建失败', details=str(e)), 500


@constraint_bp.route('/batch-operation', methods=['POST'])
@require_auth
def batch_operation():
    """批量操作约束"""
    try:
        # 验证请求数据
        schema = BatchOperationSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 执行批量操作
        result = constraint_service.batch_operation(
            ids=data['ids'],
            operation=data['operation'],
            operation_data=data.get('data', {})
        )
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache('constraints_*')
            
            logger.info(f"批量操作成功: {data['operation']}, 影响 {result['affected_count']} 条记录")
            return success_response(
                f'批量操作完成，影响 {result["affected_count"]} 条记录',
                data=result
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"批量操作失败: {str(e)}")
        return error_response('批量操作失败', details=str(e)), 500


# ========== 约束统计路由 ==========

@constraint_bp.route('/statistics', methods=['GET'])
@require_auth
def get_constraint_statistics():
    """获取约束统计信息"""
    try:
        result = constraint_service.get_statistics()
        
        if result['success']:
            return success_response(
                '获取约束统计成功',
                data=result['statistics']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取约束统计失败: {str(e)}")
        return error_response('获取约束统计失败', details=str(e)), 500


# ========== 约束测试路由 ==========

@constraint_bp.route('/<int:constraint_id>/test', methods=['POST'])
@require_auth
def test_constraint(constraint_id: int):
    """测试约束条件"""
    try:
        data = request.json or {}
        test_data = data.get('test_data')
        
        if not test_data:
            return error_response('必须提供测试数据'), 400
        
        # 测试约束
        result = constraint_service.test_constraint(constraint_id, test_data)
        
        if result['success']:
            return success_response(
                '约束测试完成',
                data=result['test_result']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"测试约束失败: {str(e)}")
        return error_response('测试约束失败', details=str(e)), 500


# ========== 错误处理 ==========

@constraint_bp.errorhandler(ValidationError)
def handle_validation_error(e):
    """处理数据验证错误"""
    return error_response('数据验证失败', details=e.messages), 400


@constraint_bp.errorhandler(404)
def handle_not_found(e):
    """处理404错误"""
    return error_response('资源不存在'), 404


@constraint_bp.errorhandler(500)
def handle_internal_error(e):
    """处理500错误"""
    logger.error(f"内部服务器错误: {str(e)}")
    return error_response('内部服务器错误'), 500