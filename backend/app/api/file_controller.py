# -*- coding: utf-8 -*-
"""
文件管理控制器
提供文件上传、下载、导入导出功能的RESTful接口
"""

import logging
import os
from flask import Blueprint, request, jsonify, send_file, current_app
from marshmallow import Schema, fields, ValidationError, validate
from werkzeug.utils import secure_filename
from typing import Dict, Any, Optional

from app.services.file_service import FileService
from app.services.validation_service import ValidationService
from app.utils.response import success_response, error_response, paginated_response
from app.utils.auth import require_auth, get_current_user
from app.utils.cache import cache_key, invalidate_cache

logger = logging.getLogger(__name__)

# 创建蓝图
file_bp = Blueprint('file', __name__)

# 初始化服务
file_service = FileService()
validation_service = ValidationService()


# ========== 请求数据验证模式 ==========

class FileUploadSchema(Schema):
    """文件上传数据模式"""
    file_type = fields.Str(required=True, validate=validate.OneOf(['design_steel', 'module_steel', 'remainder', 'constraint']))
    description = fields.Str(allow_none=True, validate=validate.Length(max=500))
    overwrite = fields.Bool(load_default=False)
    validate_data = fields.Bool(load_default=True)
    batch_size = fields.Int(load_default=1000, validate=validate.Range(min=1, max=10000))


class ImportDataSchema(Schema):
    """数据导入参数模式"""
    file_format = fields.Str(required=True, validate=validate.OneOf(['csv', 'excel', 'json']))
    data_type = fields.Str(required=True, validate=validate.OneOf(['design_steel', 'module_steel', 'remainder']))
    sheet_name = fields.Str(allow_none=True)  # Excel文件的工作表名
    encoding = fields.Str(load_default='utf-8', validate=validate.OneOf(['utf-8', 'gbk', 'gb2312']))
    delimiter = fields.Str(load_default=',', validate=validate.Length(equal=1))  # CSV分隔符
    skip_rows = fields.Int(load_default=0, validate=validate.Range(min=0, max=100))
    validate_data = fields.Bool(load_default=True)
    batch_size = fields.Int(load_default=1000, validate=validate.Range(min=1, max=10000))
    overwrite = fields.Bool(load_default=False)


class ExportDataSchema(Schema):
    """数据导出参数模式"""
    data_type = fields.Str(required=True, validate=validate.OneOf(['design_steel', 'module_steel', 'remainder', 'optimization_result']))
    file_format = fields.Str(required=True, validate=validate.OneOf(['csv', 'excel', 'json']))
    filters = fields.Dict(allow_none=True)
    columns = fields.List(fields.Str(), allow_none=True)
    include_metadata = fields.Bool(load_default=True)
    sheet_name = fields.Str(allow_none=True)
    encoding = fields.Str(load_default='utf-8', validate=validate.OneOf(['utf-8', 'gbk', 'gb2312']))
    delimiter = fields.Str(load_default=',', validate=validate.Length(equal=1))


class FileQuerySchema(Schema):
    """文件查询参数模式"""
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    file_type = fields.Str(allow_none=True, validate=validate.OneOf(['design_steel', 'module_steel', 'remainder', 'constraint', 'export']))
    file_format = fields.Str(allow_none=True, validate=validate.OneOf(['csv', 'excel', 'json', 'pdf']))
    search = fields.Str(allow_none=True, validate=validate.Length(max=100))
    sort_by = fields.Str(load_default='created_at', validate=validate.OneOf(['created_at', 'updated_at', 'filename', 'file_size']))
    sort_order = fields.Str(load_default='desc', validate=validate.OneOf(['asc', 'desc']))
    date_from = fields.DateTime(allow_none=True)
    date_to = fields.DateTime(allow_none=True)


class TemplateRequestSchema(Schema):
    """模板请求参数模式"""
    template_type = fields.Str(required=True, validate=validate.OneOf(['design_steel', 'module_steel', 'remainder', 'constraint']))
    file_format = fields.Str(required=True, validate=validate.OneOf(['csv', 'excel']))
    include_sample_data = fields.Bool(load_default=False)
    language = fields.Str(load_default='zh', validate=validate.OneOf(['zh', 'en']))


# ========== 文件上传路由 ==========

@file_bp.route('/upload', methods=['POST'])
@require_auth
def upload_file():
    """上传文件"""
    try:
        # 检查是否有文件
        if 'file' not in request.files:
            return error_response('没有选择文件'), 400
        
        file = request.files['file']
        if file.filename == '':
            return error_response('文件名不能为空'), 400
        
        # 验证表单数据
        schema = FileUploadSchema()
        try:
            form_data = schema.load(request.form.to_dict())
        except ValidationError as e:
            return error_response('表单数据验证失败', details=e.messages), 400
        
        # 上传文件
        result = file_service.upload_file(
            file=file,
            file_type=form_data['file_type'],
            description=form_data.get('description'),
            overwrite=form_data['overwrite'],
            validate_data=form_data['validate_data'],
            batch_size=form_data['batch_size']
        )
        
        if result['success']:
            logger.info(f"文件上传成功: {result['file_id']}")
            return success_response(
                '文件上传成功',
                data={
                    'file_id': result['file_id'],
                    'filename': result['filename'],
                    'file_path': result['file_path'],
                    'validation_result': result.get('validation_result')
                }
            ), 201
        else:
            return error_response(result['error'], details=result.get('details')), 400
            
    except Exception as e:
        logger.error(f"文件上传失败: {str(e)}")
        return error_response('文件上传失败', details=str(e)), 500


@file_bp.route('/<int:file_id>/download', methods=['GET'])
@require_auth
def download_file(file_id: int):
    """下载文件"""
    try:
        result = file_service.get_file_info(file_id)
        
        if not result['success']:
            return error_response(result['error']), 404
        
        file_info = result['file_info']
        file_path = file_info['file_path']
        
        if not os.path.exists(file_path):
            return error_response('文件不存在'), 404
        
        logger.info(f"下载文件: {file_id}")
        return send_file(
            file_path,
            as_attachment=True,
            download_name=file_info['original_filename']
        )
        
    except Exception as e:
        logger.error(f"文件下载失败: {str(e)}")
        return error_response('文件下载失败', details=str(e)), 500


# ========== 数据导入路由 ==========

@file_bp.route('/import/design-steel', methods=['POST'])
@require_auth
def import_design_steel():
    """导入设计钢材数据"""
    try:
        # 检查是否有文件
        if 'file' not in request.files:
            return error_response('没有选择文件'), 400
        
        file = request.files['file']
        if file.filename == '':
            return error_response('文件名不能为空'), 400
        
        # 验证导入参数
        schema = ImportDataSchema()
        try:
            import_params = schema.load(request.form.to_dict())
        except ValidationError as e:
            return error_response('导入参数验证失败', details=e.messages), 400
        
        # 导入数据
        result = file_service.import_design_steel(
            file=file,
            file_format=import_params['file_format'],
            **{k: v for k, v in import_params.items() if k != 'file_format'}
        )
        
        if result['success']:
            logger.info(f"设计钢材导入成功: {result['imported_count']} 条记录")
            return success_response(
                f'设计钢材导入成功，共导入 {result["imported_count"]} 条记录',
                data=result
            )
        else:
            return error_response(result['error'], details=result.get('details')), 400
            
    except Exception as e:
        logger.error(f"设计钢材导入失败: {str(e)}")
        return error_response('设计钢材导入失败', details=str(e)), 500


@file_bp.route('/import/module-steel', methods=['POST'])
@require_auth
def import_module_steel():
    """导入模块钢材数据"""
    try:
        # 检查是否有文件
        if 'file' not in request.files:
            return error_response('没有选择文件'), 400
        
        file = request.files['file']
        if file.filename == '':
            return error_response('文件名不能为空'), 400
        
        # 验证导入参数
        schema = ImportDataSchema()
        try:
            import_params = schema.load(request.form.to_dict())
        except ValidationError as e:
            return error_response('导入参数验证失败', details=e.messages), 400
        
        # 导入数据
        result = file_service.import_module_steel(
            file=file,
            file_format=import_params['file_format'],
            **{k: v for k, v in import_params.items() if k != 'file_format'}
        )
        
        if result['success']:
            logger.info(f"模块钢材导入成功: {result['imported_count']} 条记录")
            return success_response(
                f'模块钢材导入成功，共导入 {result["imported_count"]} 条记录',
                data=result
            )
        else:
            return error_response(result['error'], details=result.get('details')), 400
            
    except Exception as e:
        logger.error(f"模块钢材导入失败: {str(e)}")
        return error_response('模块钢材导入失败', details=str(e)), 500


@file_bp.route('/import/remainder', methods=['POST'])
@require_auth
def import_remainder():
    """导入余料数据"""
    try:
        # 检查是否有文件
        if 'file' not in request.files:
            return error_response('没有选择文件'), 400
        
        file = request.files['file']
        if file.filename == '':
            return error_response('文件名不能为空'), 400
        
        # 验证导入参数
        schema = ImportDataSchema()
        try:
            import_params = schema.load(request.form.to_dict())
        except ValidationError as e:
            return error_response('导入参数验证失败', details=e.messages), 400
        
        # 导入数据
        result = file_service.import_remainder(
            file=file,
            file_format=import_params['file_format'],
            **{k: v for k, v in import_params.items() if k != 'file_format'}
        )
        
        if result['success']:
            logger.info(f"余料导入成功: {result['imported_count']} 条记录")
            return success_response(
                f'余料导入成功，共导入 {result["imported_count"]} 条记录',
                data=result
            )
        else:
            return error_response(result['error'], details=result.get('details')), 400
            
    except Exception as e:
        logger.error(f"余料导入失败: {str(e)}")
        return error_response('余料导入失败', details=str(e)), 500


# ========== 数据导出路由 ==========

@file_bp.route('/export', methods=['POST'])
@require_auth
def export_data():
    """导出数据"""
    try:
        # 验证导出参数
        schema = ExportDataSchema()
        try:
            export_params = schema.load(request.json or {})
        except ValidationError as e:
            return error_response('导出参数验证失败', details=e.messages), 400
        
        # 导出数据
        result = file_service.export_data(**export_params)
        
        if result['success']:
            logger.info(f"数据导出成功: {result['file_path']}")
            return success_response(
                '数据导出成功',
                data={
                    'file_id': result['file_id'],
                    'filename': result['filename'],
                    'file_path': result['file_path'],
                    'download_url': f"/api/files/{result['file_id']}/download"
                }
            )
        else:
            return error_response(result['error'], details=result.get('details')), 400
            
    except Exception as e:
        logger.error(f"数据导出失败: {str(e)}")
        return error_response('数据导出失败', details=str(e)), 500


# ========== 模板路由 ==========

@file_bp.route('/templates', methods=['GET'])
@require_auth
def get_template():
    """获取数据模板"""
    try:
        # 验证模板参数
        schema = TemplateRequestSchema()
        try:
            template_params = schema.load(request.args)
        except ValidationError as e:
            return error_response('模板参数验证失败', details=e.messages), 400
        
        # 生成模板
        result = file_service.generate_template(**template_params)
        
        if result['success']:
            template_path = result['template_path']
            
            if not os.path.exists(template_path):
                return error_response('模板文件不存在'), 404
            
            logger.info(f"生成模板成功: {template_params['template_type']}")
            return send_file(
                template_path,
                as_attachment=True,
                download_name=result['filename']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取模板失败: {str(e)}")
        return error_response('获取模板失败', details=str(e)), 500


@file_bp.route('/templates/list', methods=['GET'])
@require_auth
def list_templates():
    """获取可用模板列表"""
    try:
        result = file_service.list_templates()
        
        if result['success']:
            return success_response(
                '获取模板列表成功',
                data=result['templates']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取模板列表失败: {str(e)}")
        return error_response('获取模板列表失败', details=str(e)), 500


# ========== 文件管理路由 ==========

@file_bp.route('/', methods=['GET'])
@require_auth
def list_files():
    """获取文件列表"""
    try:
        # 验证查询参数
        schema = FileQuerySchema()
        try:
            params = schema.load(request.args)
        except ValidationError as e:
            return error_response('查询参数验证失败', details=e.messages), 400
        
        # 构建过滤条件
        filters = {}
        for key in ['file_type', 'file_format', 'search', 'date_from', 'date_to']:
            if params.get(key) is not None:
                filters[key] = params[key]
        
        result = file_service.list_files(
            page=params['page'],
            per_page=params['per_page'],
            filters=filters,
            sort_by=params['sort_by'],
            sort_order=params['sort_order']
        )
        
        if result['success']:
            return paginated_response(
                '获取文件列表成功',
                data=result['files'],
                pagination=result['pagination']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取文件列表失败: {str(e)}")
        return error_response('获取文件列表失败', details=str(e)), 500


@file_bp.route('/<int:file_id>', methods=['GET'])
@require_auth
def get_file_info(file_id: int):
    """获取文件信息"""
    try:
        result = file_service.get_file_info(file_id)
        
        if result['success']:
            return success_response(
                '获取文件信息成功',
                data=result['file_info']
            )
        else:
            return error_response(result['error']), 404
            
    except Exception as e:
        logger.error(f"获取文件信息失败: {str(e)}")
        return error_response('获取文件信息失败', details=str(e)), 500


@file_bp.route('/<int:file_id>', methods=['DELETE'])
@require_auth
def delete_file(file_id: int):
    """删除文件"""
    try:
        result = file_service.delete_file(file_id)
        
        if result['success']:
            logger.info(f"删除文件成功: {file_id}")
            return success_response('文件删除成功')
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"删除文件失败: {str(e)}")
        return error_response('删除文件失败', details=str(e)), 500


@file_bp.route('/cleanup', methods=['POST'])
@require_auth
def cleanup_files():
    """清理过期文件"""
    try:
        data = request.json or {}
        days = data.get('days', 30)  # 默认清理30天前的文件
        
        if days < 1 or days > 365:
            return error_response('清理天数必须在1-365之间'), 400
        
        result = file_service.cleanup_files(days)
        
        if result['success']:
            logger.info(f"文件清理成功: 删除 {result['deleted_count']} 个文件")
            return success_response(
                f'文件清理完成，删除 {result["deleted_count"]} 个文件',
                data=result
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"文件清理失败: {str(e)}")
        return error_response('文件清理失败', details=str(e)), 500


# ========== 文件验证路由 ==========

@file_bp.route('/validate', methods=['POST'])
@require_auth
def validate_file():
    """验证文件格式和内容"""
    try:
        # 检查是否有文件
        if 'file' not in request.files:
            return error_response('没有选择文件'), 400
        
        file = request.files['file']
        if file.filename == '':
            return error_response('文件名不能为空'), 400
        
        # 获取验证参数
        data_type = request.form.get('data_type')
        file_format = request.form.get('file_format')
        
        if not data_type or not file_format:
            return error_response('必须指定数据类型和文件格式'), 400
        
        # 验证文件
        result = file_service.validate_file(
            file=file,
            data_type=data_type,
            file_format=file_format
        )
        
        return success_response(
            '文件验证完成',
            data=result
        )
        
    except Exception as e:
        logger.error(f"文件验证失败: {str(e)}")
        return error_response('文件验证失败', details=str(e)), 500


# ========== 统计信息路由 ==========

@file_bp.route('/statistics', methods=['GET'])
@require_auth
def get_file_statistics():
    """获取文件统计信息"""
    try:
        result = file_service.get_statistics()
        
        if result['success']:
            return success_response(
                '获取文件统计成功',
                data=result['statistics']
            )
        else:
            return error_response(result['error']), 400
            
    except Exception as e:
        logger.error(f"获取文件统计失败: {str(e)}")
        return error_response('获取文件统计失败', details=str(e)), 500


# ========== 错误处理 ==========

@file_bp.errorhandler(ValidationError)
def handle_validation_error(e):
    """处理数据验证错误"""
    return error_response('数据验证失败', details=e.messages), 400


@file_bp.errorhandler(413)
def handle_file_too_large(e):
    """处理文件过大错误"""
    return error_response('文件大小超过限制'), 413


@file_bp.errorhandler(404)
def handle_not_found(e):
    """处理404错误"""
    return error_response('资源不存在'), 404


@file_bp.errorhandler(500)
def handle_internal_error(e):
    """处理500错误"""
    logger.error(f"内部服务器错误: {str(e)}")
    return error_response('内部服务器错误'), 500