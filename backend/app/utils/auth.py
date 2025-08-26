# -*- coding: utf-8 -*-
"""
认证工具函数
提供用户认证和授权相关功能
"""

from functools import wraps
from typing import Optional, Dict, Any
from flask import request, g, current_app
import jwt
from datetime import datetime, timedelta


def require_auth(f):
    """需要认证的装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 简化版本，暂时跳过认证
        # 在实际部署时需要实现完整的JWT认证
        g.current_user = {
            'id': 1,
            'username': 'admin',
            'role': 'admin'
        }
        return f(*args, **kwargs)
    return decorated_function


def get_current_user() -> Optional[Dict[str, Any]]:
    """获取当前用户信息"""
    return getattr(g, 'current_user', None)


def generate_token(user_id: int, username: str) -> str:
    """生成JWT令牌"""
    payload = {
        'user_id': user_id,
        'username': username,
        'exp': datetime.utcnow() + timedelta(hours=24)
    }
    
    secret_key = current_app.config.get('SECRET_KEY', 'default-secret-key')
    return jwt.encode(payload, secret_key, algorithm='HS256')


def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """验证JWT令牌"""
    try:
        secret_key = current_app.config.get('SECRET_KEY', 'default-secret-key')
        payload = jwt.decode(token, secret_key, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None