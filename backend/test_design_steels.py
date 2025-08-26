#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
import json
from datetime import datetime

def test_design_steels_api():
    """测试设计钢材API"""
    base_url = "http://localhost:5099"
    
    print("开始测试设计钢材API...")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # 1. 获取JWT令牌
    print("=== 获取JWT令牌 ===")
    try:
        login_response = requests.post(
            f"{base_url}/api/auth/login",
            json={"username": "admin", "password": "admin123"},
            timeout=10
        )
        print(f"登录响应状态码: {login_response.status_code}")
        
        if login_response.status_code == 200:
            login_data = login_response.json()
            print(f"登录响应: {json.dumps(login_data, indent=2, ensure_ascii=False)}")
            
            if 'data' in login_data and 'access_token' in login_data['data']:
                token = login_data['data']['access_token']
                print("成功获取JWT令牌")
            else:
                print("登录响应中没有access_token")
                return
        else:
            print(f"登录失败: {login_response.text}")
            return
    except Exception as e:
        print(f"登录请求失败: {e}")
        return
    
    print()
    
    # 2. 测试设计钢材API
    print("=== 测试设计钢材API ===")
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        # 测试V1 API
        v1_response = requests.get(
            f"{base_url}/api/v1/design-steels",
            headers=headers,
            timeout=10
        )
        print(f"V1 设计钢材API: {v1_response.status_code}")
        
        if v1_response.status_code == 200:
            v1_data = v1_response.json()
            items = v1_data.get('data', {}).get('items', [])
            total = v1_data.get('data', {}).get('total', 0)
            print(f"  - 成功获取 {len(items)} 条记录")
            print(f"  - 总数: {total} 条")
            
            if len(items) > 0:
                print(f"  - 第一条记录: {json.dumps(items[0], indent=2, ensure_ascii=False)}")
        else:
            print(f"  - 错误: {v1_response.text}")
    except Exception as e:
        print(f"V1 API请求失败: {e}")
    
    try:
        # 测试主API
        main_response = requests.get(
            f"{base_url}/api/design-steels",
            headers=headers,
            timeout=10
        )
        print(f"主设计钢材API: {main_response.status_code}")
        
        if main_response.status_code == 200:
            main_data = main_response.json()
            print(f"  - 响应结构: {list(main_data.keys())}")
            
            if 'data' in main_data:
                data = main_data['data']
                if isinstance(data, list):
                    print(f"  - 成功获取 {len(data)} 条记录")
                    if len(data) > 0:
                        print(f"  - 第一条记录: {json.dumps(data[0], indent=2, ensure_ascii=False)}")
                elif isinstance(data, dict) and 'items' in data:
                    items = data['items']
                    total = data.get('total', 0)
                    print(f"  - 成功获取 {len(items)} 条记录")
                    print(f"  - 总数: {total} 条")
                    if len(items) > 0:
                        print(f"  - 第一条记录: {json.dumps(items[0], indent=2, ensure_ascii=False)}")
        else:
            print(f"  - 错误: {main_response.text}")
    except Exception as e:
        print(f"主API请求失败: {e}")
    
    print()
    print("=== 测试完成 ===")

if __name__ == "__main__":
    test_design_steels_api()