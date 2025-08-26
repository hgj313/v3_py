# -*- coding: utf-8 -*-
"""
认证控制器
处理用户认证相关的API接口
"""

from flask import Blueprint, request, jsonify, current_app
from werkzeug.security import check_password_hash
from datetime import datetime, timedelta
import jwt

from app import db
from app.models.user import User
from app.utils.exceptions import ValidationError

# 创建蓝图
auth_bp = Blueprint('auth', __name__)


def generate_tokens(user):
    """
    生成访问令牌和刷新令牌
    """
    # 访问令牌（1小时有效）
    access_payload = {
        'user_id': user.id,
        'username': user.username,
        'role': user.role,
        'sub': str(user.id),  # Subject claim required by flask_jwt_extended
        'exp': datetime.utcnow() + timedelta(hours=1),
        'iat': datetime.utcnow(),
        'type': 'access'
    }
    
    # 刷新令牌（7天有效）
    refresh_payload = {
        'user_id': user.id,
        'exp': datetime.utcnow() + timedelta(days=7),
        'iat': datetime.utcnow(),
        'type': 'refresh'
    }
    
    access_token = jwt.encode(
        access_payload,
        current_app.config['SECRET_KEY'],
        algorithm='HS256'
    )
    
    refresh_token = jwt.encode(
        refresh_payload,
        current_app.config['SECRET_KEY'],
        algorithm='HS256'
    )
    
    return access_token, refresh_token


@auth_bp.route('/auth/login', methods=['POST'])
def login():
    """
    用户登录
    """
    try:
        data = request.get_json()
        
        if not data:
            raise ValidationError('请求数据不能为空')
        
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            raise ValidationError('用户名和密码不能为空')
        
        # 查找用户
        user = User.query.filter_by(username=username).first()
        
        if not user or not user.check_password(password):
            return jsonify({
                'success': False,
                'message': '用户名或密码错误'
            }), 401
        
        if not user.is_active:
            return jsonify({
                'success': False,
                'message': '账户已被禁用'
            }), 401
        
        # 更新最后登录时间
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        # 生成令牌
        access_token, refresh_token = generate_tokens(user)
        
        return jsonify({
            'success': True,
            'message': '登录成功',
            'data': {
                'access_token': access_token,
                'refresh_token': refresh_token,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'role': user.role,
                    'last_login': user.last_login.isoformat() if user.last_login else None
                }
            }
        })
        
    except ValidationError as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 400
    except Exception as e:
        current_app.logger.error(f'登录错误: {str(e)}')
        return jsonify({
            'success': False,
            'message': '登录失败，请稍后重试'
        }), 500


@auth_bp.route('/auth/refresh', methods=['POST'])
def refresh():
    """
    刷新访问令牌
    """
    try:
        data = request.get_json()
        
        if not data or 'refresh_token' not in data:
            raise ValidationError('刷新令牌不能为空')
        
        refresh_token = data['refresh_token']
        
        try:
            payload = jwt.decode(
                refresh_token,
                current_app.config['SECRET_KEY'],
                algorithms=['HS256']
            )
            
            if payload.get('type') != 'refresh':
                raise ValidationError('无效的刷新令牌')
            
            user_id = payload['user_id']
            user = User.query.get(user_id)
            
            if not user or not user.is_active:
                raise ValidationError('用户不存在或已被禁用')
            
            # 生成新的访问令牌
            access_token, _ = generate_tokens(user)
            
            return jsonify({
                'success': True,
                'message': '令牌刷新成功',
                'data': {
                    'access_token': access_token
                }
            })
            
        except jwt.ExpiredSignatureError:
            return jsonify({
                'success': False,
                'message': '刷新令牌已过期，请重新登录'
            }), 401
        except jwt.InvalidTokenError:
            return jsonify({
                'success': False,
                'message': '无效的刷新令牌'
            }), 401
            
    except ValidationError as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 400
    except Exception as e:
        current_app.logger.error(f'令牌刷新错误: {str(e)}')
        return jsonify({
            'success': False,
            'message': '令牌刷新失败，请稍后重试'
        }), 500


@auth_bp.route('/auth/logout', methods=['POST'])
def logout():
    """
    用户登出
    """
    try:
        # 在实际应用中，这里可以将令牌加入黑名单
        # 目前只是返回成功响应
        return jsonify({
            'success': True,
            'message': '登出成功'
        })
        
    except Exception as e:
        current_app.logger.error(f'登出错误: {str(e)}')
        return jsonify({
            'success': False,
            'message': '登出失败，请稍后重试'
        }), 500


@auth_bp.route('/auth/profile', methods=['GET'])
def get_profile():
    """
    获取用户信息
    """
    try:
        # 从请求头获取令牌
        auth_header = request.headers.get('Authorization')
        
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({
                'success': False,
                'message': '未提供有效的认证令牌'
            }), 401
        
        token = auth_header.split(' ')[1]
        
        try:
            payload = jwt.decode(
                token,
                current_app.config['SECRET_KEY'],
                algorithms=['HS256']
            )
            
            if payload.get('type') != 'access':
                raise ValidationError('无效的访问令牌')
            
            user_id = payload['user_id']
            user = User.query.get(user_id)
            
            if not user or not user.is_active:
                return jsonify({
                    'success': False,
                    'message': '用户不存在或已被禁用'
                }), 401
            
            return jsonify({
                'success': True,
                'data': {
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'role': user.role,
                        'is_active': user.is_active,
                        'created_at': user.created_at.isoformat(),
                        'last_login': user.last_login.isoformat() if user.last_login else None
                    }
                }
            })
            
        except jwt.ExpiredSignatureError:
            return jsonify({
                'success': False,
                'message': '访问令牌已过期'
            }), 401
        except jwt.InvalidTokenError:
            return jsonify({
                'success': False,
                'message': '无效的访问令牌'
            }), 401
            
    except Exception as e:
        current_app.logger.error(f'获取用户信息错误: {str(e)}')
        return jsonify({
            'success': False,
            'message': '获取用户信息失败，请稍后重试'
        }), 500