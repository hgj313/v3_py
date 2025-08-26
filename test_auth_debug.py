#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
认证调试测试
检查认证API和用户数据
"""

import requests
import json
from datetime import datetime

def test_backend_health():
    """测试后端服务健康状态"""
    try:
        response = requests.get('http://localhost:5099/api/health', timeout=5)
        if response.status_code == 200:
            print("✅ 后端服务正常运行")
            return True
        else:
            print(f"❌ 后端服务异常: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 无法连接后端服务: {e}")
        return False

def check_users_in_database():
    """检查数据库中的用户"""
    try:
        import sys
        import os
        sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
        
        from backend.app import create_app, db
        from backend.app.models.user import User
        
        app = create_app()
        with app.app_context():
            users = User.query.all()
            print(f"\n📊 数据库中的用户数量: {len(users)}")
            
            for user in users:
                print(f"   用户ID: {user.id}, 用户名: {user.username}, 角色: {user.role}, 激活状态: {user.is_active}")
                
            return users
            
    except Exception as e:
        print(f"❌ 检查用户数据失败: {e}")
        return []

def test_login_with_different_credentials():
    """测试不同的登录凭据"""
    credentials_list = [
        {'username': 'admin', 'password': 'admin123'},
        {'username': 'admin', 'password': 'admin'},
        {'username': 'admin', 'password': 'password'},
        {'username': 'test', 'password': 'test'},
        {'username': 'user', 'password': 'user'}
    ]
    
    print("\n🔐 测试不同的登录凭据:")
    
    for creds in credentials_list:
        try:
            response = requests.post(
                'http://localhost:5099/api/auth/login',
                json=creds,
                timeout=10
            )
            
            print(f"\n   尝试登录: {creds['username']}/{creds['password']}")
            print(f"   状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success') and 'access_token' in result.get('data', {}):
                    print(f"   ✅ 登录成功!")
                    print(f"   用户信息: {result['data']['user']}")
                    return result['data']['access_token'], creds
                else:
                    print(f"   ❌ 登录失败: {result.get('message', '未知错误')}")
            else:
                try:
                    error_info = response.json()
                    print(f"   ❌ 登录失败: {error_info.get('message', '未知错误')}")
                except:
                    print(f"   ❌ 登录失败: {response.text[:100]}")
                    
        except Exception as e:
            print(f"   ❌ 请求失败: {e}")
    
    return None, None

def test_auth_endpoint_directly():
    """直接测试认证端点"""
    print("\n🔍 直接测试认证端点:")
    
    # 测试端点是否存在
    endpoints_to_test = [
        'http://localhost:5099/api/auth/login',
        'http://localhost:5099/auth/login',
        'http://localhost:5099/api/v1/auth/login'
    ]
    
    for endpoint in endpoints_to_test:
        try:
            # 发送空POST请求测试端点是否存在
            response = requests.post(endpoint, json={}, timeout=5)
            print(f"   端点 {endpoint}: 状态码 {response.status_code}")
            
            if response.status_code != 404:
                try:
                    result = response.json()
                    print(f"      响应: {result}")
                except:
                    print(f"      响应: {response.text[:100]}")
                    
        except Exception as e:
            print(f"   端点 {endpoint}: 连接失败 - {e}")

def create_test_user():
    """创建测试用户"""
    try:
        import sys
        import os
        sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
        
        from backend.app import create_app, db
        from backend.app.models.user import User
        from werkzeug.security import generate_password_hash
        
        app = create_app()
        with app.app_context():
            # 检查是否已存在admin用户
            existing_admin = User.query.filter_by(username='admin').first()
            
            if existing_admin:
                print(f"\n👤 admin用户已存在 (ID: {existing_admin.id})")
                # 更新密码为已知密码
                existing_admin.password_hash = generate_password_hash('admin123')
                existing_admin.is_active = True
                db.session.commit()
                print("   ✅ 已更新admin用户密码为: admin123")
                return existing_admin
            else:
                # 创建新的admin用户
                admin_user = User(
                    username='admin',
                    email='admin@example.com',
                    password_hash=generate_password_hash('admin123'),
                    role='admin',
                    is_active=True
                )
                
                db.session.add(admin_user)
                db.session.commit()
                
                print(f"\n👤 创建新admin用户 (ID: {admin_user.id})")
                print("   用户名: admin")
                print("   密码: admin123")
                return admin_user
                
    except Exception as e:
        print(f"❌ 创建/更新用户失败: {e}")
        return None

if __name__ == '__main__':
    print(f"开始认证调试测试 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 1. 测试后端健康状态
    if not test_backend_health():
        print("\n❌ 后端服务未运行，请先启动后端服务")
        exit(1)
    
    # 2. 检查数据库中的用户
    users = check_users_in_database()
    
    # 3. 如果没有用户，创建测试用户
    if not users:
        print("\n🔧 数据库中没有用户，创建测试用户...")
        create_test_user()
    
    # 4. 测试认证端点
    test_auth_endpoint_directly()
    
    # 5. 测试登录
    token, successful_creds = test_login_with_different_credentials()
    
    print("\n=== 认证调试结果 ===")
    if token:
        print(f"✅ 认证成功!")
        print(f"   成功的凭据: {successful_creds['username']}/{successful_creds['password']}")
        print(f"   JWT令牌: {token[:50]}...")
        
        # 测试使用令牌访问API
        try:
            headers = {'Authorization': f'Bearer {token}'}
            response = requests.get(
                'http://localhost:5099/api/design-steels',
                headers=headers,
                timeout=10
            )
            
            print(f"\n🔍 使用令牌测试API:")
            print(f"   状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"   ✅ API访问成功!")
                print(f"   总记录数: {result.get('total', 0)}")
                print(f"   当前页记录数: {len(result.get('data', []))}")
            else:
                print(f"   ❌ API访问失败: {response.text[:100]}")
                
        except Exception as e:
            print(f"   ❌ API测试失败: {e}")
    else:
        print("❌ 认证失败，无法获取JWT令牌")
        print("\n🔧 建议检查:")
        print("   1. 确认后端服务正在运行")
        print("   2. 确认数据库中有有效用户")
        print("   3. 确认认证端点配置正确")
        print("   4. 检查用户密码是否正确")