# -*- coding: utf-8 -*-
"""
异常处理模块
提供全局错误处理器
"""

import logging
from flask import jsonify, request
from marshmallow import ValidationError as MarshmallowValidationError
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)


# 自定义异常类
class ValidationError(Exception):
    """数据验证错误"""
    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class OptimizationError(Exception):
    """优化计算错误"""
    def __init__(self, message, error_code=None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code


class FileProcessingError(Exception):
    """文件处理错误"""
    def __init__(self, message, file_path=None):
        super().__init__(message)
        self.message = message
        self.file_path = file_path


def register_error_handlers(app):
    """注册全局错误处理器"""
    
    @app.errorhandler(MarshmallowValidationError)
    def handle_marshmallow_validation_error(error):
        """处理Marshmallow数据验证错误"""
        logger.warning(f"数据验证错误: {error.messages}")
        return jsonify({
            'success': False,
            'error': '数据验证失败',
            'details': error.messages
        }), 400
    
    @app.errorhandler(ValidationError)
    def handle_validation_error(error):
        """处理自定义数据验证错误"""
        logger.warning(f"数据验证错误: {error.message}")
        return jsonify({
            'success': False,
            'error': '数据验证失败',
            'message': error.message,
            'details': error.details
        }), 400
    
    @app.errorhandler(OptimizationError)
    def handle_optimization_error(error):
        """处理优化计算错误"""
        logger.error(f"优化计算错误: {error.message}")
        return jsonify({
            'success': False,
            'error': '优化计算失败',
            'message': error.message,
            'error_code': error.error_code
        }), 500
    
    @app.errorhandler(FileProcessingError)
    def handle_file_processing_error(error):
        """处理文件处理错误"""
        logger.error(f"文件处理错误: {error.message}")
        return jsonify({
            'success': False,
            'error': '文件处理失败',
            'message': error.message,
            'file_path': error.file_path
        }), 400
    
    @app.errorhandler(SQLAlchemyError)
    def handle_database_error(error):
        """处理数据库错误"""
        logger.error(f"数据库错误: {str(error)}")
        return jsonify({
            'success': False,
            'error': '数据库操作失败',
            'message': '请稍后重试或联系管理员'
        }), 500
    
    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        """处理HTTP错误"""
        logger.warning(f"HTTP错误 {error.code}: {error.description}")
        return jsonify({
            'success': False,
            'error': error.name,
            'message': error.description
        }), error.code
    
    @app.errorhandler(404)
    def handle_not_found(error):
        """处理404错误"""
        return jsonify({
            'success': False,
            'error': '资源未找到',
            'message': f'请求的资源 {request.path} 不存在'
        }), 404
    
    @app.errorhandler(405)
    def handle_method_not_allowed(error):
        """处理405错误"""
        return jsonify({
            'success': False,
            'error': '方法不允许',
            'message': f'请求方法 {request.method} 不被允许'
        }), 405
    
    @app.errorhandler(500)
    def handle_internal_error(error):
        """处理500错误"""
        logger.error(f"内部服务器错误: {str(error)}")
        return jsonify({
            'success': False,
            'error': '内部服务器错误',
            'message': '服务器遇到了一个错误，请稍后重试'
        }), 500
    
    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        """处理未预期的错误"""
        logger.error(f"未预期的错误: {str(error)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': '未知错误',
            'message': '发生了未知错误，请联系管理员'
        }), 500
