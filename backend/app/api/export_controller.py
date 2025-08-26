# -*- coding: utf-8 -*-
"""
导出服务控制器
提供数据导出和报告生成的RESTful接口
"""

import logging
import os
from flask import Blueprint, request, jsonify, send_file, current_app
from marshmallow import Schema, fields, ValidationError, validate
from typing import Dict, Any, Optional

from app.services.export_service import ExportService
from app.services.validation_service import ValidationService
from app.utils.response import success_response, error_response, paginated_response
from app.utils.auth import require_auth, get_current_user
from app.utils.cache import cache_key, invalidate_cache

logger = logging.getLogger(__name__)

# 创建蓝图
export_bp = Blueprint('export', __name__)

# 初始化服务
export_service = ExportService()
validation_service = ValidationService()


# ========== 请求数据验证模式 ==========

class OptimizationReportSchema(Schema):
    """优化报告导出参数模式"""
    task_id = fields.Int(required=True, validate=validate.Range(min=1))
    file_format = fields.Str(required=True, validate=validate.OneOf(['excel', 'pdf', 'json', 'csv']))
    include_charts = fields.Bool(load_default=True)
    include_details = fields.Bool(load_default=True)
    include_statistics = fields.Bool(load_default=True)
    language = fields.Str(load_default='zh', validate=validate.OneOf(['zh', 'en']))
    template = fields.Str(allow_none=True, validate=validate.OneOf(['standard', 'detailed', 'summary']))
    custom_title = fields.Str(allow_none=True, validate=validate.Length(max=200))
    watermark = fields.Str(allow_none=True, validate=validate.Length(max=100))


class InventoryReportSchema(Schema):
    """库存报告导出参数模式"""
    file_format = fields.Str(required=True, validate=validate.OneOf(['excel', 'csv', 'json']))
    data_type = fields.Str(required=True, validate=validate.OneOf(['module_steel', 'remainder', 'all']))
    filters = fields.Dict(allow_none=True)
    include_statistics = fields.Bool(load_default=True)
    include_aging_analysis = fields.Bool(load_default=True)
    include_utilization_report = fields.Bool(load_default=True)
    group_by = fields.Str(allow_none=True, validate=validate.OneOf(['specification', 'location', 'material_grade', 'cross_section']))
    date_range = fields.Dict(allow_none=True)
    language = fields.Str(load_default='zh', validate=validate.OneOf(['zh', 'en']))


class StatisticalReportSchema(Schema):
    """统计报告导出参数模式"""
    file_format = fields.Str(required=True, validate=validate.OneOf(['excel', 'csv', 'json']))
    report_type = fields.Str(required=True, validate=validate.OneOf(['optimization', 'inventory', 'utilization', 'cost', 'waste']))
    date_range = fields.Dict(required=True)
    filters = fields.Dict(allow_none=True)
    include_charts = fields.Bool(load_default=True)
    include_trends = fields.Bool(load_default=True)
    aggregation_level = fields.Str(load_default='daily', validate=validate.OneOf(['hourly', 'daily', 'weekly', 'monthly']))
    language = fields.Str(load_default='zh', validate=validate.OneOf(['zh', 'en']))


class ExportQuerySchema(Schema):
    """导出文件查询参数模式"""
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    export_type = fields.Str(allow_none=True, validate=validate.OneOf(['optimization_report', 'inventory_report', 'statistical_report']))
    file_format = fields.Str(allow_none=True, validate=validate.OneOf(['excel', 'pdf', 'json', 'csv']))
    search = fields.Str(allow_none=True, validate=validate.Length(max=100))
    sort_by = fields.Str(load_default='created_at', validate=validate.OneOf(['created_at', 'updated_at', 'filename', 'file_size']))
    sort_order = fields.Str(load_default='desc', validate=validate.OneOf(['asc', 'desc']))
    date_from = fields.DateTime(allow_none=True)
    date_to = fields.DateTime(allow_none=True)


class BatchExportSchema(Schema):
    """批量导出参数模式"""
    exports = fields.List(fields.Dict(), required=True, validate=validate.Length(min=1, max=10))
    compress = fields.Bool(load_default=True)
    archive_name = fields.Str(allow_none=True, validate=validate.Length(max=100))


# ========== 优化报告导出路由 ==========

@export_bp.route('/optimization-report', methods=['POST'])
@require_auth
def export_optimization_report():
    """导出优化报告"""
    try:
        # 验证请求数据
        schema = OptimizationReportSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 导出报告
        result = export_service.export_optimization_report(**data)
        
        if result['success']:
            logger.info(f"优化报告导出成功: {result['file_id']}")
            return success_response(
                '优化报告导出成功',
                data={
                    'file_id': result['file_id'],
                    'filename': result['filename'],
                    'file_path': result['file_path'],
                    'download_url': f"/api/exports/{result['file_id']}/download",
                    'file_size': result.get('file_size'),
                    'export_time': result.get('export_time')
                }
            ), 201
        else:
            return error_response(result['error'], details=result.get('details')), 400
            
    except Exception as e:
        logger.error(f"优化报告导出失败: {str(e)}")
        return error_response('优化报告导出失败', details=str(e)), 500


@export_bp.route('/optimization-report/<int:task_id>/download/<file_format>', methods=['GET'])
@require_auth
def download_optimization_report(task_id: int, file_format: str):
    """直接下载优化报告"""
    try:
        if file_format not in ['excel', 'pdf', 'json', 'csv']:
            return error_response('不支持的文件格式'), 400
        
        # 获取报告参数
        params = {
            'task_id': task_id,
            'file_format': file_format,
            'include_charts': request.args.get('include_charts', 'true').lower() == 'true',
            'include_details': request.args.get('include_details', 'true').lower() == 'true',
            'include_statistics': request.args.get('include_statistics', 'true').lower() == 'true',
            'language': request.args.get('language', 'zh'),
            'template': request.args.get('template'),
            'custom_title': request.args.get('custom_title'),
            'watermark': request.args.get('watermark')
        }
        
        # 导出报告
        result = export_service.export_optimization_report(**params)
        
        if result['success']:
            file_path = result['file_path']
            
            if not os.path.exists(file_path):
                return error_response('报告文件不存在'), 404
            
            logger.info(f"下载优化报告: {task_id}")
            return send_file(
                file_path,
                as_attachment=True,
                download_name=result['filename']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"下载优化报告失败: {str(e)}")
        return error_response('下载优化报告失败', details=str(e)), 500


# ========== 库存报告导出路由 ==========

@export_bp.route('/inventory-report', methods=['POST'])
@require_auth
def export_inventory_report():
    """导出库存报告"""
    try:
        # 验证请求数据
        schema = InventoryReportSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 导出报告
        result = export_service.export_inventory_report(**data)
        
        if result['success']:
            logger.info(f"库存报告导出成功: {result['file_id']}")
            return success_response(
                '库存报告导出成功',
                data={
                    'file_id': result['file_id'],
                    'filename': result['filename'],
                    'file_path': result['file_path'],
                    'download_url': f"/api/exports/{result['file_id']}/download",
                    'file_size': result.get('file_size'),
                    'export_time': result.get('export_time')
                }
            ), 201
        else:
            return error_response(result['error'], details=result.get('details')), 400
            
    except Exception as e:
        logger.error(f"库存报告导出失败: {str(e)}")
        return error_response('库存报告导出失败', details=str(e)), 500


# ========== 统计报告导出路由 ==========

@export_bp.route('/statistical-report', methods=['POST'])
@require_auth
def export_statistical_report():
    """导出统计报告"""
    try:
        # 验证请求数据
        schema = StatisticalReportSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 导出报告
        result = export_service.export_statistical_report(**data)
        
        if result['success']:
            logger.info(f"统计报告导出成功: {result['file_id']}")
            return success_response(
                '统计报告导出成功',
                data={
                    'file_id': result['file_id'],
                    'filename': result['filename'],
                    'file_path': result['file_path'],
                    'download_url': f"/api/exports/{result['file_id']}/download",
                    'file_size': result.get('file_size'),
                    'export_time': result.get('export_time')
                }
            ), 201
        else:
            return error_response(result['error'], details=result.get('details')), 400
            
    except Exception as e:
        logger.error(f"统计报告导出失败: {str(e)}")
        return error_response('统计报告导出失败', details=str(e)), 500


# ========== 文件管理路由 ==========

@export_bp.route('/', methods=['GET'])
@require_auth
def list_exported_files():
    """获取导出文件列表"""
    try:
        # 验证查询参数
        schema = ExportQuerySchema()
        try:
            params = schema.load(request.args)
        except ValidationError as e:
            return error_response('查询参数验证失败', details=e.messages), 400
        
        # 构建过滤条件
        filters = {}
        for key in ['export_type', 'file_format', 'search', 'date_from', 'date_to']:
            if params.get(key) is not None:
                filters[key] = params[key]
        
        result = export_service.list_exported_files(
            page=params['page'],
            per_page=params['per_page'],
            filters=filters,
            sort_by=params['sort_by'],
            sort_order=params['sort_order']
        )
        
        if result['success']:
            return paginated_response(
                '获取导出文件列表成功',
                data=result['files'],
                pagination=result['pagination']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取导出文件列表失败: {str(e)}")
        return error_response('获取导出文件列表失败', details=str(e)), 500


@export_bp.route('/<int:file_id>', methods=['GET'])
@require_auth
def get_exported_file_info(file_id: int):
    """获取导出文件信息"""
    try:
        result = export_service.get_exported_file_info(file_id)
        
        if result['success']:
            return success_response(
                '获取导出文件信息成功',
                data=result['file_info']
            )
        else:
            return error_response(result['error']), 404
            
    except Exception as e:
        logger.error(f"获取导出文件信息失败: {str(e)}")
        return error_response('获取导出文件信息失败', details=str(e)), 500


@export_bp.route('/<int:file_id>/download', methods=['GET'])
@require_auth
def download_exported_file(file_id: int):
    """下载导出文件"""
    try:
        result = export_service.get_exported_file_info(file_id)
        
        if not result['success']:
            return error_response(result['error']), 404
        
        file_info = result['file_info']
        file_path = file_info['file_path']
        
        if not os.path.exists(file_path):
            return error_response('文件不存在'), 404
        
        logger.info(f"下载导出文件: {file_id}")
        return send_file(
            file_path,
            as_attachment=True,
            download_name=file_info['filename']
        )
        
    except Exception as e:
        logger.error(f"下载导出文件失败: {str(e)}")
        return error_response('下载导出文件失败', details=str(e)), 500


@export_bp.route('/<int:file_id>', methods=['DELETE'])
@require_auth
def delete_exported_file(file_id: int):
    """删除导出文件"""
    try:
        result = export_service.delete_exported_file(file_id)
        
        if result['success']:
            logger.info(f"删除导出文件成功: {file_id}")
            return success_response('导出文件删除成功')
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"删除导出文件失败: {str(e)}")
        return error_response('删除导出文件失败', details=str(e)), 500


# ========== 批量操作路由 ==========

@export_bp.route('/batch-export', methods=['POST'])
@require_auth
def batch_export():
    """批量导出"""
    try:
        # 验证请求数据
        schema = BatchExportSchema()
        try:
            data = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('请求数据验证失败', details=e.messages), 400
        
        # 批量导出
        result = export_service.batch_export(
            exports=data['exports'],
            compress=data['compress'],
            archive_name=data.get('archive_name')
        )
        
        if result['success']:
            logger.info(f"批量导出成功: {result['archive_id']}")
            return success_response(
                '批量导出成功',
                data={
                    'archive_id': result['archive_id'],
                    'archive_name': result['archive_name'],
                    'archive_path': result['archive_path'],
                    'download_url': f"/api/exports/{result['archive_id']}/download",
                    'exported_count': result['exported_count'],
                    'total_size': result.get('total_size')
                }
            ), 201
        else:
            return error_response(result['error'], details=result.get('details')), 400
            
    except Exception as e:
        logger.error(f"批量导出失败: {str(e)}")
        return error_response('批量导出失败', details=str(e)), 500


@export_bp.route('/batch-delete', methods=['POST'])
@require_auth
def batch_delete_exported_files():
    """批量删除导出文件"""
    try:
        data = request.json or {}
        file_ids = data.get('file_ids', [])
        
        if not file_ids:
            return error_response('文件ID列表不能为空'), 400
        
        if len(file_ids) > 50:  # 限制批量数量
            return error_response('批量删除数量不能超过50个'), 400
        
        # 批量删除
        result = export_service.batch_delete_exported_files(file_ids)
        
        if result['success']:
            logger.info(f"批量删除导出文件成功: {result['deleted_count']}/{len(file_ids)}")
            return success_response(
                f'批量删除完成，成功删除 {result["deleted_count"]}/{len(file_ids)} 个文件',
                data=result
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"批量删除导出文件失败: {str(e)}")
        return error_response('批量删除失败', details=str(e)), 500


# ========== 清理和维护路由 ==========

@export_bp.route('/cleanup', methods=['POST'])
@require_auth
def cleanup_exported_files():
    """清理过期导出文件"""
    try:
        data = request.json or {}
        days = data.get('days', 7)  # 默认清理7天前的文件
        
        if days < 1 or days > 365:
            return error_response('清理天数必须在1-365之间'), 400
        
        result = export_service.cleanup_exported_files(days)
        
        if result['success']:
            logger.info(f"导出文件清理成功: 删除 {result['deleted_count']} 个文件")
            return success_response(
                f'导出文件清理完成，删除 {result["deleted_count"]} 个文件',
                data=result
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"导出文件清理失败: {str(e)}")
        return error_response('导出文件清理失败', details=str(e)), 500


# ========== 统计信息路由 ==========

@export_bp.route('/statistics', methods=['GET'])
@require_auth
def get_export_statistics():
    """获取导出统计信息"""
    try:
        result = export_service.get_export_statistics()
        
        if result['success']:
            return success_response(
                '获取导出统计成功',
                data=result['statistics']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取导出统计失败: {str(e)}")
        return error_response('获取导出统计失败', details=str(e)), 500


# ========== 模板和配置路由 ==========

@export_bp.route('/templates', methods=['GET'])
@require_auth
def get_export_templates():
    """获取导出模板列表"""
    try:
        export_type = request.args.get('export_type')
        
        result = export_service.get_export_templates(export_type)
        
        if result['success']:
            return success_response(
                '获取导出模板成功',
                data=result['templates']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取导出模板失败: {str(e)}")
        return error_response('获取导出模板失败', details=str(e)), 500


@export_bp.route('/formats', methods=['GET'])
@require_auth
def get_supported_formats():
    """获取支持的导出格式"""
    try:
        result = export_service.get_supported_formats()
        
        if result['success']:
            return success_response(
                '获取支持格式成功',
                data=result['formats']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取支持格式失败: {str(e)}")
        return error_response('获取支持格式失败', details=str(e)), 500


# ========== 错误处理 ==========

@export_bp.errorhandler(ValidationError)
def handle_validation_error(e):
    """处理数据验证错误"""
    return error_response('数据验证失败', details=e.messages), 400


@export_bp.errorhandler(404)
def handle_not_found(e):
    """处理404错误"""
    return error_response('资源不存在'), 404


@export_bp.errorhandler(500)
def handle_internal_error(e):
    """处理500错误"""
    logger.error(f"内部服务器错误: {str(e)}")
    return error_response('内部服务器错误'), 500