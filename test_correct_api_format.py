#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试正确的API响应格式
验证设计钢材API的实际响应结构
"""

import requests
import json
from datetime import datetime

def get_jwt_token():
    """获取JWT令牌"""
    try:
        login_data = {
            'username': 'admin',
            'password': 'admin123'
        }
        
        response = requests.post(
            'http://localhost:5099/api/auth/login',
            json=login_data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success') and 'access_token' in result.get('data', {}):
                print("✅ 成功获取JWT令牌")
                return result['data']['access_token']
            else:
                print(f"❌ 登录响应格式错误: {result}")
                return None
        else:
            print(f"❌ 登录失败: {response.status_code}")
            try:
                error_info = response.json()
                print(f"   错误信息: {error_info}")
            except:
                print(f"   响应内容: {response.text[:200]}")
            return None
            
    except Exception as e:
        print(f"❌ 获取令牌失败: {e}")
        return None

def test_design_steels_api_format(token):
    """测试设计钢材API的实际响应格式"""
    print("\n=== 测试设计钢材API响应格式 ===")
    
    try:
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
        
        # 测试获取设计钢材列表
        response = requests.get(
            'http://localhost:5099/api/design-steels',
            headers=headers,
            params={'per_page': 5},
            timeout=10
        )
        
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n📋 完整响应结构:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            
            # 分析响应结构
            print(f"\n🔍 响应结构分析:")
            print(f"   success: {result.get('success')}")
            print(f"   message: {result.get('message')}")
            
            # 检查data字段
            data = result.get('data')
            if data is not None:
                print(f"   data类型: {type(data)}")
                if isinstance(data, list):
                    print(f"   data长度: {len(data)}")
                    if data:
                        print(f"   第一条记录字段: {list(data[0].keys()) if data[0] else 'N/A'}")
                elif isinstance(data, dict):
                    print(f"   data字段: {list(data.keys())}")
            
            # 检查pagination字段
            pagination = result.get('pagination')
            if pagination is not None:
                print(f"   pagination字段: {list(pagination.keys()) if isinstance(pagination, dict) else type(pagination)}")
                if isinstance(pagination, dict):
                    print(f"   pagination.total: {pagination.get('total')}")
                    print(f"   pagination.page: {pagination.get('page')}")
                    print(f"   pagination.per_page: {pagination.get('per_page')}")
            
            # 检查其他可能的字段
            other_fields = {k: v for k, v in result.items() if k not in ['success', 'message', 'data', 'pagination']}
            if other_fields:
                print(f"   其他字段: {list(other_fields.keys())}")
            
            return True
        else:
            print(f"❌ API调用失败: {response.status_code}")
            try:
                error_info = response.json()
                print(f"   错误信息: {error_info}")
            except:
                print(f"   响应内容: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"❌ API测试失败: {e}")
        return False

def test_different_endpoints(token):
    """测试不同的端点"""
    print("\n=== 测试不同的API端点 ===")
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    
    endpoints = [
        'http://localhost:5099/api/design-steels',
        'http://localhost:5099/api/v1/design-steels',
        'http://localhost:5099/api/steel/design-steels'
    ]
    
    for endpoint in endpoints:
        try:
            print(f"\n🔍 测试端点: {endpoint}")
            response = requests.get(endpoint, headers=headers, timeout=5)
            print(f"   状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"   ✅ 成功响应")
                print(f"   success: {result.get('success')}")
                
                # 检查数据结构
                if 'data' in result:
                    data = result['data']
                    if isinstance(data, list):
                        print(f"   数据类型: 列表，长度: {len(data)}")
                    elif isinstance(data, dict):
                        print(f"   数据类型: 字典，字段: {list(data.keys())}")
                
                if 'pagination' in result:
                    pagination = result['pagination']
                    if isinstance(pagination, dict):
                        print(f"   分页信息: total={pagination.get('total')}, page={pagination.get('page')}")
                        
            elif response.status_code == 404:
                print(f"   ❌ 端点不存在")
            elif response.status_code == 401:
                print(f"   ❌ 认证失败")
            else:
                print(f"   ❌ 其他错误: {response.status_code}")
                try:
                    error_info = response.json()
                    print(f"      错误信息: {error_info.get('message', 'N/A')}")
                except:
                    pass
                    
        except Exception as e:
            print(f"   ❌ 请求失败: {e}")

def check_database_records():
    """检查数据库中的实际记录数"""
    print("\n=== 检查数据库记录 ===")
    
    try:
        import sys
        import os
        sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
        
        from backend.app import create_app, db
        from backend.app.models.steel import DesignSteel
        
        app = create_app()
        with app.app_context():
            # 查询所有记录
            total_count = DesignSteel.query.count()
            print(f"📊 数据库总记录数: {total_count}")
            
            # 按creator_id分组统计
            from sqlalchemy import func
            creator_stats = db.session.query(
                DesignSteel.creator_id,
                func.count(DesignSteel.id).label('count')
            ).group_by(DesignSteel.creator_id).all()
            
            print(f"\n👥 按创建者分组统计:")
            for creator_id, count in creator_stats:
                print(f"   creator_id={creator_id}: {count}条记录")
            
            # 获取前5条记录的详细信息
            if total_count > 0:
                sample_records = DesignSteel.query.limit(5).all()
                print(f"\n📋 前5条记录示例:")
                for i, record in enumerate(sample_records, 1):
                    print(f"   {i}. ID={record.id}, creator_id={record.creator_id}, 规格={record.specification}")
            
            return total_count
            
    except Exception as e:
        print(f"❌ 检查数据库失败: {e}")
        return 0

if __name__ == '__main__':
    print(f"开始API格式测试 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 1. 检查数据库记录
    db_count = check_database_records()
    
    # 2. 获取JWT令牌
    token = get_jwt_token()
    if not token:
        print("\n❌ 无法获取JWT令牌，测试终止")
        exit(1)
    
    # 3. 测试API响应格式
    api_ok = test_design_steels_api_format(token)
    
    # 4. 测试不同端点
    test_different_endpoints(token)
    
    print("\n=== 测试总结 ===")
    print(f"数据库记录数: {db_count}")
    print(f"JWT认证: {'✅ 成功' if token else '❌ 失败'}")
    print(f"API调用: {'✅ 成功' if api_ok else '❌ 失败'}")
    
    if db_count > 0 and token and api_ok:
        print("\n🎉 API功能正常！")
        print("\n💡 问题分析:")
        print("   - 数据库中有记录")
        print("   - JWT认证正常")
        print("   - API能正常响应")
        print("   - 可能是前端或测试脚本期望的响应格式不匹配")
    else:
        print("\n⚠️  仍有问题需要解决")
        if db_count == 0:
            print("   - 数据库中没有记录")
        if not token:
            print("   - JWT认证失败")
        if not api_ok:
            print("   - API调用失败")