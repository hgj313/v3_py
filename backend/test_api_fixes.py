#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试API修复结果
验证模块钢材API和钢材统计API是否正常工作
"""

import requests
import json
from datetime import datetime

# API基础URL
BASE_URL = "http://localhost:5099"

def get_jwt_token():
    """获取JWT令牌"""
    login_url = f"{BASE_URL}/api/auth/login"
    login_data = {
        "username": "admin",
        "password": "admin123"
    }
    
    try:
        response = requests.post(login_url, json=login_data)
        if response.status_code == 200:
            data = response.json()
            if data.get('success') and 'access_token' in data.get('data', {}):
                return data['data']['access_token']
        print(f"登录失败: {response.status_code} - {response.text}")
        return None
    except Exception as e:
        print(f"登录请求失败: {e}")
        return None

def test_module_steels_api(token):
    """测试模块钢材API"""
    print("\n=== 测试模块钢材API ===")
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # 测试v1 API
    v1_url = f"{BASE_URL}/api/v1/module-steels"
    try:
        response = requests.get(v1_url, headers=headers)
        print(f"V1 模块钢材API: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                items = data.get('data', {}).get('items', [])
                pagination = data.get('data', {}).get('pagination', {})
                print(f"  - 成功获取 {len(items)} 条记录")
                print(f"  - 分页信息: 第{pagination.get('page', 0)}页，共{pagination.get('total', 0)}条")
            else:
                print(f"  - API返回失败: {data.get('message', '未知错误')}")
        else:
            print(f"  - 请求失败: {response.text}")
    except Exception as e:
        print(f"  - 请求异常: {e}")
    
    # 测试主API
    main_url = f"{BASE_URL}/api/module-steels"
    try:
        response = requests.get(main_url, headers=headers)
        print(f"主模块钢材API: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                items = data.get('data', [])
                pagination = data.get('pagination', {})
                print(f"  - 成功获取 {len(items)} 条记录")
                print(f"  - 分页信息: 第{pagination.get('page', 1)}页，共{pagination.get('total', 0)}条")
            else:
                print(f"  - API返回失败: {data.get('message', '未知错误')}")
        else:
            print(f"  - 请求失败: {response.text}")
    except Exception as e:
        print(f"  - 请求异常: {e}")

def test_steel_statistics_api(token):
    """测试钢材统计API"""
    print("\n=== 测试钢材统计API ===")
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # 测试v1统计API
    v1_stats_url = f"{BASE_URL}/api/v1/steel-stats"
    try:
        response = requests.get(v1_stats_url, headers=headers)
        print(f"V1 钢材统计API: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                stats = data.get('data', {})
                print(f"  - 成功获取统计信息")
                print(f"  - 设计钢材: {stats.get('design_steels', {}).get('count', 0)} 条")
                print(f"  - 模块钢材: {stats.get('module_steels', {}).get('count', 0)} 条")
                print(f"  - 总价值: {stats.get('totals', {}).get('total_value', 0)}")
            else:
                print(f"  - API返回失败: {data.get('message', '未知错误')}")
        else:
            print(f"  - 请求失败: {response.text}")
    except Exception as e:
        print(f"  - 请求异常: {e}")
    
    # 测试主统计API
    main_stats_url = f"{BASE_URL}/api/steel/statistics"
    try:
        response = requests.get(main_stats_url, headers=headers)
        print(f"主钢材统计API: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                print(f"  - 成功获取统计信息")
            else:
                print(f"  - API返回失败: {data.get('message', '未知错误')}")
        else:
            print(f"  - 请求失败: {response.text}")
    except Exception as e:
        print(f"  - 请求异常: {e}")

def test_health_check():
    """测试健康检查"""
    print("\n=== 测试健康检查 ===")
    
    health_url = f"{BASE_URL}/api/health"
    try:
        response = requests.get(health_url)
        print(f"健康检查: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"  - 状态: {data.get('status', '未知')}")
            print(f"  - 时间: {data.get('timestamp', '未知')}")
        else:
            print(f"  - 请求失败: {response.text}")
    except Exception as e:
        print(f"  - 请求异常: {e}")

def main():
    """主函数"""
    print("开始测试API修复结果...")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 健康检查
    test_health_check()
    
    # 获取JWT令牌
    print("\n=== 获取JWT令牌 ===")
    token = get_jwt_token()
    if not token:
        print("无法获取JWT令牌，测试终止")
        return
    print("成功获取JWT令牌")
    
    # 测试模块钢材API
    test_module_steels_api(token)
    
    # 测试钢材统计API
    test_steel_statistics_api(token)
    
    print("\n=== 测试完成 ===")
    print("如果所有API都返回200状态码，说明修复成功")

if __name__ == "__main__":
    main()