# -*- coding: utf-8 -*-
"""
API响应工具函数
提供统一的API响应格式
"""

from typing import Any, Dict, Optional
from flask import jsonify


def success_response(data: Any = None, message: str = "操作成功", code: int = 200) -> Dict[str, Any]:
    """成功响应"""
    response = {
        'success': True,
        'code': code,
        'message': message
    }
    
    if data is not None:
        response['data'] = data
        
    return jsonify(response), code


def error_response(message: str = "操作失败", code: int = 400, error_code: Optional[str] = None, details: Any = None) -> Dict[str, Any]:
    """错误响应"""
    response = {
        'success': False,
        'code': code,
        'message': message
    }
    
    if error_code:
        response['error_code'] = error_code
        
    if details:
        response['details'] = details
        
    return jsonify(response), code


def paginated_response(data: Any, total: int, page: int = 1, per_page: int = 20, 
                      message: str = "获取成功") -> Dict[str, Any]:
    """分页响应"""
    response = {
        'success': True,
        'code': 200,
        'message': message,
        'data': data,
        'pagination': {
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page
        }
    }
    
    return jsonify(response), 200