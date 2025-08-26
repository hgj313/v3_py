# -*- coding: utf-8 -*-
"""
余料管理控制器
提供余料数据的RESTful接口
"""

import logging
from flask import Blueprint, request, jsonify, current_app
from marshmallow import Schema, fields, ValidationError, validate
from typing import Dict, Any, Optional

from app.services.remainder_service import RemainderService
from app.services.validation_service import ValidationService
from app.utils.response import success_response, error_response, paginated_response
from app.utils.auth import require_auth, get_current_user
from app.utils.cache import cache_key, invalidate_cache

logger = logging.getLogger(__name__)

# 创建蓝图
remainder_bp = Blueprint('remainder', __name__)

# 初始化服务
remainder_service = RemainderService()
validation_service = ValidationService()


# ========== 请求数据验证模式 ==========

class RemainderSchema(Schema):
    """余料数据模式"""
    specification = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    cross_section = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    length = fields.Float(required=True, validate=validate.Range(min=0.1))
    quantity = fields.Int(required=True, validate=validate.Range(min=1))
    material_grade = fields.Str(allow_none=True, validate=validate.Length(max=20))
    quality_grade = fields.Str(allow_none=True, validate=validate.Length(max=10))
    weight = fields.Float(allow_none=True, validate=validate.Range(min=0))
    unit_price = fields.Float(allow_none=True, validate=validate.Range(min=0))
    location = fields.Str(allow_none=True, validate=validate.Length(max=100))
    source_type = fields.Str(allow_none=True, validate=validate.OneOf(['cutting', 'purchase', 'return', 'other']))
    source_reference = fields.Str(allow_none=True, validate=validate.Length(max=100))
    source_date = fields.DateTime(allow_none=True)
    usage_history = fields.Str(allow_none=True, validate=validate.Length(max=500))
    quality_status = fields.Str(allow_none=True, validate=validate.OneOf(['excellent', 'good', 'fair', 'poor']))
    surface_condition = fields.Str(allow_none=True, validate=validate.Length(max=100))
    defects = fields.Str(allow_none=True, validate=validate.Length(max=500))
    cost_basis = fields.Float(allow_none=True, validate=validate.Range(min=0))
    processing_cost = fields.Float(allow_none=True, validate=validate.Range(min=0))
    handling_requirements = fields.Str(allow_none=True, validate=validate.Length(max=200))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=500))


class RemainderQuerySchema(Schema):
    """余料查询参数模式"""
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    specification = fields.Str(allow_none=True)
    cross_section = fields.Str(allow_none=True)
    material_grade = fields.Str(allow_none=True)
    quality_grade = fields.Str(allow_none=True)
    min_length = fields.Float(allow_none=True, validate=validate.Range(min=0))
    max_length = fields.Float(allow_none=True, validate=validate.Range(min=0))
    min_quantity = fields.Int(allow_none=True, validate=validate.Range(min=0))
    max_quantity = fields.Int(allow_none=True, validate=validate.Range(min=0))
    location = fields.Str(allow_none=True)
    source_type = fields.Str(allow_none=True, validate=validate.OneOf(['cutting', 'purchase', 'return', 'other']))
    quality_status = fields.Str(allow_none=True, validate=validate.OneOf(['excellent', 'good', 'fair', 'poor']))
    sort_by = fields.Str(load_default='created_at', validate=validate.OneOf([
        'specification', 'cross_section', 'length', 'quantity', 
        'material_grade', 'weight', 'unit_price', 'created_at', 'updated_at'
    ]))
    sort_order = fields.Str(load_default='desc', validate=validate.OneOf(['asc', 'desc']))


class BatchCreateSchema(Schema):
    """批量创建余料模式"""
    remainders = fields.List(fields.Nested(RemainderSchema), required=True, validate=validate.Length(min=1, max=100))


class BatchOperationSchema(Schema):
    """批量操作模式"""
    operation = fields.Str(required=True, validate=validate.OneOf(['delete', 'update_location', 'update_status']))
    ids = fields.List(fields.Int(), required=True, validate=validate.Length(min=1, max=100))
    operation_data = fields.Dict(allow_none=True)


class RemainderUpdateSchema(Schema):
    """余料更新模式"""
    specification = fields.Str(allow_none=True, validate=validate.Length(min=1, max=50))
    cross_section = fields.Str(allow_none=True, validate=validate.Length(min=1, max=50))
    length = fields.Float(allow_none=True, validate=validate.Range(min=0.1))
    quantity = fields.Int(allow_none=True, validate=validate.Range(min=1))
    material_grade = fields.Str(allow_none=True, validate=validate.Length(max=20))
    quality_grade = fields.Str(allow_none=True, validate=validate.Length(max=10))
    weight = fields.Float(allow_none=True, validate=validate.Range(min=0))
    unit_price = fields.Float(allow_none=True, validate=validate.Range(min=0))
    location = fields.Str(allow_none=True, validate=validate.Length(max=100))
    source_type = fields.Str(allow_none=True, validate=validate.OneOf(['cutting', 'purchase', 'return', 'other']))
    source_reference = fields.Str(allow_none=True, validate=validate.Length(max=100))
    source_date = fields.DateTime(allow_none=True)
    usage_history = fields.Str(allow_none=True, validate=validate.Length(max=500))
    quality_status = fields.Str(allow_none=True, validate=validate.OneOf(['excellent', 'good', 'fair', 'poor']))
    surface_condition = fields.Str(allow_none=True, validate=validate.Length(max=100))
    defects = fields.Str(allow_none=True, validate=validate.Length(max=500))
    cost_basis = fields.Float(allow_none=True, validate=validate.Range(min=0))
    processing_cost = fields.Float(allow_none=True, validate=validate.Range(min=0))
    handling_requirements = fields.Str(allow_none=True, validate=validate.Length(max=200))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=500))


class SuitableRemainderQuerySchema(Schema):
    """查找合适余料查询模式"""
    specification = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    cross_section = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    min_length = fields.Float(required=True, validate=validate.Range(min=0.1))
    quantity = fields.Int(required=True, validate=validate.Range(min=1))
    material_grade = fields.Str(allow_none=True, validate=validate.Length(max=20))
    quality_grade = fields.Str(allow_none=True, validate=validate.Length(max=10))
    max_waste_rate = fields.Float(allow_none=True, validate=validate.Range(min=0, max=1))
    allow_welding = fields.Bool(load_default=True)
    max_segments = fields.Int(allow_none=True, validate=validate.Range(min=1, max=10))


class StatusUpdateSchema(Schema):
    """状态更新数据模式"""
    quantity = fields.Int(allow_none=True, validate=validate.Range(min=1))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=500))


class BatchOperationDataSchema(Schema):
    """批量操作数据模式"""
    ids = fields.List(fields.Int(validate=validate.Range(min=1)), required=True, validate=validate.Length(min=1, max=100))
    operation = fields.Str(required=True, validate=validate.OneOf(['delete', 'reserve', 'release', 'use', 'waste', 'recycle', 'update_location']))
    data = fields.Dict(allow_none=True)


# ========== 余料基础路由 ==========

@remainder_bp.route('/', methods=['POST'])
@require_auth
def create_remainder():
    """创建余料"""
    try:
        # 验证请求数据
        schema = RemainderSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 业务数据验证
        validation_result = validation_service.validate_remainder(data)
        if not validation_result['valid']:
            return error_response(
                '数据验证失败',
                details={
                    'errors': validation_result['errors'],
                    'warnings': validation_result.get('warnings', [])
                }
            ), 400
        
        # 创建余料
        result = remainder_service.create_remainder(data)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache('remainders_*')
            
            logger.info(f"创建余料成功: {result['remainder_id']}")
            return success_response(
                '余料创建成功',
                data={
                    'remainder_id': result['remainder_id'],
                    'remainder': result['remainder']
                }
            ), 201
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"创建余料失败: {str(e)}")
        return error_response('创建余料失败', details=str(e)), 500


@remainder_bp.route('/<int:remainder_id>', methods=['GET'])
@require_auth
def get_remainder(remainder_id: int):
    """获取余料详情"""
    try:
        result = remainder_service.get_remainder(remainder_id)
        
        if result['success']:
            return success_response(
                '获取余料成功',
                data=result['remainder']
            )
        else:
            return error_response(result['error']), 404
            
    except Exception as e:
        logger.error(f"获取余料失败: {str(e)}")
        return error_response('获取余料失败', details=str(e)), 500


@remainder_bp.route('/', methods=['GET'])
@require_auth
def list_remainders():
    """获取余料列表"""
    try:
        # 验证查询参数
        schema = RemainderQuerySchema()
        try:
            params = schema.load(request.args)
        except ValidationError as e:
            return error_response('查询参数验证失败', details=e.messages), 400
        
        # 构建过滤条件
        filters = {}
        for key in ['specification', 'cross_section', 'material_grade', 'quality_grade',
                   'min_length', 'max_length', 'min_quantity', 'max_quantity',
                   'location', 'source_type', 'quality_status', 'status', 'search']:
            if params.get(key) is not None:
                filters[key] = params[key]
        
        result = remainder_service.search_remainders(
            page=params['page'],
            per_page=params['per_page'],
            filters=filters,
            sort_by=params['sort_by'],
            sort_order=params['sort_order']
        )
        
        if result['success']:
            return paginated_response(
                '获取余料列表成功',
                data=result['remainders'],
                pagination=result['pagination']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取余料列表失败: {str(e)}")
        return error_response('获取余料列表失败', details=str(e)), 500


@remainder_bp.route('/<int:remainder_id>', methods=['PUT'])
@require_auth
def update_remainder(remainder_id: int):
    """更新余料"""
    try:
        # 验证请求数据
        schema = RemainderSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 业务数据验证
        validation_result = validation_service.validate_remainder(data)
        if not validation_result['valid']:
            return error_response(
                '数据验证失败',
                details={
                    'errors': validation_result['errors'],
                    'warnings': validation_result.get('warnings', [])
                }
            ), 400
        
        # 更新余料
        result = remainder_service.update_remainder(remainder_id, data)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache(f'remainder_{remainder_id}')
            invalidate_cache('remainders_*')
            
            logger.info(f"更新余料成功: {remainder_id}")
            return success_response(
                '余料更新成功',
                data=result['remainder']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"更新余料失败: {str(e)}")
        return error_response('更新余料失败', details=str(e)), 500


@remainder_bp.route('/<int:remainder_id>', methods=['DELETE'])
@require_auth
def delete_remainder(remainder_id: int):
    """删除余料"""
    try:
        result = remainder_service.delete_remainder(remainder_id)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache(f'remainder_{remainder_id}')
            invalidate_cache('remainders_*')
            
            logger.info(f"删除余料成功: {remainder_id}")
            return success_response('余料删除成功')
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"删除余料失败: {str(e)}")
        return error_response('删除余料失败', details=str(e)), 500


# ========== 状态管理路由 ==========

@remainder_bp.route('/<int:remainder_id>/reserve', methods=['POST'])
@require_auth
def reserve_remainder(remainder_id: int):
    """预留余料"""
    try:
        # 验证请求数据
        schema = StatusUpdateSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 预留余料
        result = remainder_service.reserve_remainder(
            remainder_id=remainder_id,
            quantity=data.get('quantity'),
            notes=data.get('notes')
        )
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache(f'remainder_{remainder_id}')
            invalidate_cache('remainders_*')
            
            logger.info(f"预留余料成功: {remainder_id}")
            return success_response(
                '余料预留成功',
                data=result['remainder']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"预留余料失败: {str(e)}")
        return error_response('预留余料失败', details=str(e)), 500


@remainder_bp.route('/<int:remainder_id>/release', methods=['POST'])
@require_auth
def release_remainder(remainder_id: int):
    """释放余料预留"""
    try:
        # 验证请求数据
        schema = StatusUpdateSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 释放预留
        result = remainder_service.release_remainder(
            remainder_id=remainder_id,
            quantity=data.get('quantity'),
            notes=data.get('notes')
        )
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache(f'remainder_{remainder_id}')
            invalidate_cache('remainders_*')
            
            logger.info(f"释放余料预留成功: {remainder_id}")
            return success_response(
                '预留释放成功',
                data=result['remainder']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"释放余料预留失败: {str(e)}")
        return error_response('释放预留失败', details=str(e)), 500


@remainder_bp.route('/<int:remainder_id>/use', methods=['POST'])
@require_auth
def use_remainder(remainder_id: int):
    """使用余料"""
    try:
        # 验证请求数据
        schema = StatusUpdateSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 使用余料
        result = remainder_service.use_remainder(
            remainder_id=remainder_id,
            quantity=data.get('quantity'),
            notes=data.get('notes')
        )
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache(f'remainder_{remainder_id}')
            invalidate_cache('remainders_*')
            
            logger.info(f"使用余料成功: {remainder_id}")
            return success_response(
                '余料使用成功',
                data=result['remainder']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"使用余料失败: {str(e)}")
        return error_response('使用余料失败', details=str(e)), 500


@remainder_bp.route('/<int:remainder_id>/waste', methods=['POST'])
@require_auth
def mark_remainder_as_waste(remainder_id: int):
    """标记余料为废料"""
    try:
        # 验证请求数据
        schema = StatusUpdateSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 标记为废料
        result = remainder_service.mark_as_waste(
            remainder_id=remainder_id,
            notes=data.get('notes')
        )
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache(f'remainder_{remainder_id}')
            invalidate_cache('remainders_*')
            
            logger.info(f"标记余料为废料成功: {remainder_id}")
            return success_response(
                '余料已标记为废料',
                data=result['remainder']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"标记余料为废料失败: {str(e)}")
        return error_response('标记废料失败', details=str(e)), 500


@remainder_bp.route('/<int:remainder_id>/recycle', methods=['POST'])
@require_auth
def recycle_remainder(remainder_id: int):
    """回收余料"""
    try:
        # 验证请求数据
        schema = StatusUpdateSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 回收余料
        result = remainder_service.recycle_remainder(
            remainder_id=remainder_id,
            notes=data.get('notes')
        )
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache(f'remainder_{remainder_id}')
            invalidate_cache('remainders_*')
            
            logger.info(f"回收余料成功: {remainder_id}")
            return success_response(
                '余料回收成功',
                data=result['remainder']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"回收余料失败: {str(e)}")
        return error_response('回收余料失败', details=str(e)), 500


# ========== 查找和推荐路由 ==========

@remainder_bp.route('/suitable', methods=['POST'])
@require_auth
def find_suitable_remainders():
    """查找合适的余料"""
    try:
        # 验证请求数据
        schema = SuitableRemainderQuerySchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 查找合适余料
        result = remainder_service.find_suitable_remainders(
            specification=data['specification'],
            cross_section=data['cross_section'],
            min_length=data['min_length'],
            quantity=data['quantity'],
            material_grade=data.get('material_grade'),
            quality_grade=data.get('quality_grade'),
            max_waste_rate=data.get('max_waste_rate'),
            allow_welding=data['allow_welding'],
            max_segments=data.get('max_segments')
        )
        
        if result['success']:
            return success_response(
                '查找合适余料成功',
                data=result['remainders']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"查找合适余料失败: {str(e)}")
        return error_response('查找合适余料失败', details=str(e)), 500


@remainder_bp.route('/recommendations', methods=['POST'])
@require_auth
def get_remainder_recommendations():
    """获取余料使用建议"""
    try:
        data = request.json or {}
        design_steels = data.get('design_steels', [])
        
        if not design_steels:
            return error_response('设计钢材列表不能为空'), 400
        
        # 获取余料使用建议
        result = remainder_service.get_recommendations(design_steels)
        
        if result['success']:
            return success_response(
                '获取余料建议成功',
                data=result['recommendations']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取余料建议失败: {str(e)}")
        return error_response('获取余料建议失败', details=str(e)), 500


# ========== 统计分析路由 ==========

@remainder_bp.route('/statistics/summary', methods=['GET'])
@require_auth
def get_remainder_summary():
    """获取余料统计摘要"""
    try:
        result = remainder_service.get_summary()
        
        if result['success']:
            return success_response(
                '获取余料摘要成功',
                data=result['summary']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取余料摘要失败: {str(e)}")
        return error_response('获取余料摘要失败', details=str(e)), 500


@remainder_bp.route('/statistics/aging', methods=['GET'])
@require_auth
def get_aging_analysis():
    """获取余料老化分析"""
    try:
        result = remainder_service.get_aging_analysis()
        
        if result['success']:
            return success_response(
                '获取老化分析成功',
                data=result['analysis']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取老化分析失败: {str(e)}")
        return error_response('获取老化分析失败', details=str(e)), 500


@remainder_bp.route('/statistics/utilization', methods=['GET'])
@require_auth
def get_utilization_report():
    """获取余料利用率报告"""
    try:
        # 获取查询参数
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        result = remainder_service.get_utilization_report(
            start_date=start_date,
            end_date=end_date
        )
        
        if result['success']:
            return success_response(
                '获取利用率报告成功',
                data=result['report']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取利用率报告失败: {str(e)}")
        return error_response('获取利用率报告失败', details=str(e)), 500


# ========== 批量操作路由 ==========

@remainder_bp.route('/batch', methods=['POST'])
@require_auth
def batch_create_remainders():
    """批量创建余料"""
    try:
        data = request.json or {}
        remainders_data = data.get('remainders', [])
        
        if not remainders_data:
            return error_response('余料列表不能为空'), 400
        
        if len(remainders_data) > 100:  # 限制批量数量
            return error_response('批量余料数量不能超过100个'), 400
        
        # 验证每个余料数据
        schema = RemainderSchema(many=True)
        try:
            validated_remainders = schema.load(remainders_data)
        except ValidationError as e:
            return error_response('余料数据验证失败', details=e.messages), 400
        
        # 批量创建
        result = remainder_service.batch_create_remainders(validated_remainders)
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache('remainders_*')
            
            logger.info(f"批量创建余料成功: {result['success_count']}/{len(remainders_data)}")
            return success_response(
                f'批量创建完成，成功 {result["success_count"]}/{len(remainders_data)} 个',
                data=result
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"批量创建余料失败: {str(e)}")
        return error_response('批量创建失败', details=str(e)), 500


@remainder_bp.route('/batch-operation', methods=['POST'])
@require_auth
def batch_operation():
    """批量操作余料"""
    try:
        # 验证请求数据
        schema = BatchOperationDataSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 执行批量操作
        result = remainder_service.batch_operation(
            ids=data['ids'],
            operation=data['operation'],
            operation_data=data.get('data', {})
        )
        
        if result['success']:
            # 清除相关缓存
            invalidate_cache('remainders_*')
            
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


# ========== 错误处理 ==========

@remainder_bp.errorhandler(ValidationError)
def handle_validation_error(e):
    """处理数据验证错误"""
    return error_response('数据验证失败', details=e.messages), 400


@remainder_bp.errorhandler(404)
def handle_not_found(e):
    """处理404错误"""
    return error_response('资源不存在'), 404


@remainder_bp.errorhandler(500)
def handle_internal_error(e):
    """处理500错误"""
    logger.error(f"内部服务器错误: {str(e)}")
    return error_response('内部服务器错误'), 500