#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试按照用户模板格式的文件上传功能
模板字段：构件编号、规格、长度、数量、面积、部件编号
"""

import requests
import json
import os
from datetime import datetime

def test_template_upload():
    """测试模板格式文件上传"""
    print("=" * 60)
    print("测试用户模板格式文件上传")
    print(f"时间: {datetime.now()}")
    print("模板字段：构件编号、规格、长度、数量、面积、部件编号")
    print("=" * 60)
    
    # 测试文件路径
    test_file = "c:\\safety\\V3.safety\\test_template_upload.csv"
    api_url = "http://localhost:5000/api/upload-design-steels"
    
    # 检查文件是否存在
    if not os.path.exists(test_file):
        print(f"❌ 测试文件不存在: {test_file}")
        return False
    
    print(f"📁 测试文件: {test_file}")
    print(f"🌐 API地址: {api_url}")
    
    # 读取并显示文件内容
    print("\n📄 文件内容:")
    with open(test_file, 'r', encoding='utf-8') as f:
        content = f.read()
        print(content)
    
    try:
        # 上传文件
        print("\n🚀 开始上传文件...")
        with open(test_file, 'rb') as f:
            files = {'file': ('test_template_upload.csv', f, 'text/csv')}
            response = requests.post(api_url, files=files, timeout=30)
        
        print(f"📊 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            try:
                result = response.json()
                print("\n✅ 上传成功!")
                print(f"📋 响应结果:")
                print(json.dumps(result, indent=2, ensure_ascii=False))
                
                # 分析结果
                if result.get('success'):
                    data = result.get('data', {})
                    created_steels = data.get('created_steels', [])
                    
                    print(f"\n📈 导入统计:")
                    print(f"   成功导入: {len(created_steels)} 条")
                    print(f"   失败数量: {data.get('failed_count', 0)} 条")
                    
                    if created_steels:
                        print(f"\n📝 导入的钢材详情:")
                        for i, steel in enumerate(created_steels, 1):
                            print(f"   {i}. {steel.get('name', 'N/A')} - 长度:{steel.get('length', 'N/A')}mm")
                            print(f"      规格:{steel.get('specification', 'N/A')} 数量:{steel.get('quantity', 'N/A')}")
                            print(f"      面积:{steel.get('cross_section', 'N/A')} 部件:{steel.get('component_id', 'N/A')}")
                            if 'width' in steel and 'thickness' in steel:
                                print(f"      宽度:{steel.get('width', 'N/A')}mm 厚度:{steel.get('thickness', 'N/A')}mm")
                            print()
                    
                    return True
                else:
                    print(f"❌ 上传失败: {result.get('message', '未知错误')}")
                    return False
                    
            except json.JSONDecodeError:
                print(f"❌ 响应不是有效的JSON格式")
                print(f"响应内容: {response.text}")
                return False
        else:
            print(f"❌ HTTP请求失败，状态码: {response.status_code}")
            print(f"响应内容: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ 请求异常: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ 未知错误: {str(e)}")
        return False

def check_backend_health():
    """检查后端服务状态"""
    try:
        response = requests.get("http://localhost:5000/api/health", timeout=5)
        return response.status_code == 200
    except:
        return False

if __name__ == "__main__":
    print("🔍 检查后端服务状态...")
    if not check_backend_health():
        print("❌ 后端服务不可用，请确保后端服务正在运行")
        exit(1)
    
    print("✅ 后端服务正常")
    
    # 执行测试
    success = test_template_upload()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 测试成功！用户模板格式文件上传功能正常")
    else:
        print("❌ 测试失败，需要进一步调试")
    print("=" * 60)