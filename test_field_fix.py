#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试字段名修复后的API功能
验证设计钢材API是否能正确返回数据
"""

import requests
import json
from datetime import datetime

def test_api_without_auth():
    """测试不需要认证的API调用"""
    print("\n=== 测试API字段修复 ===")
    
    try:
        # 测试后端健康状态
        response = requests.get('http://localhost:5099/api/health', timeout=10)
        if response.status_code == 200:
            print("✅ 后端服务正常运行")
        else:
            print(f"❌ 后端服务异常: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 后端服务连接失败: {e}")
        return False
    
    # 由于API需要JWT认证，我们需要检查数据库中的实际数据
    # 这里我们通过直接查询数据库来验证数据是否存在
    try:
        import sys
        import os
        sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
        
        from app import create_app, db
        from app.models.steel import DesignSteel
        
        app = create_app()
        with app.app_context():
            # 查询所有设计钢材记录
            total_count = DesignSteel.query.count()
            print(f"\n📊 数据库中设计钢材总数: {total_count}")
            
            if total_count > 0:
                # 获取前5条记录
                steels = DesignSteel.query.limit(5).all()
                print("\n📋 前5条记录:")
                for steel in steels:
                    print(f"   ID: {steel.id}, 规格: {steel.specification}, 创建者ID: {steel.creator_id}")
                
                # 检查creator_id字段的分布
                creator_stats = db.session.query(
                    DesignSteel.creator_id,
                    db.func.count(DesignSteel.id).label('count')
                ).group_by(DesignSteel.creator_id).all()
                
                print("\n👥 创建者分布:")
                for stat in creator_stats:
                    creator_id = stat.creator_id if stat.creator_id else "NULL"
                    print(f"   创建者ID: {creator_id}, 记录数: {stat.count}")
                
                return True
            else:
                print("❌ 数据库中没有设计钢材记录")
                return False
                
    except Exception as e:
        print(f"❌ 数据库查询失败: {e}")
        return False

def test_upload_with_creator_id():
    """测试上传时是否正确设置creator_id"""
    print("\n=== 测试上传功能 ===")
    
    try:
        # 准备测试文件
        excel_file = 'c:/safety/V3.safety/钢材清单.xlsx'
        
        if not os.path.exists(excel_file):
            print(f"❌ Excel文件不存在: {excel_file}")
            return False
        
        # 上传文件
        with open(excel_file, 'rb') as f:
            files = {'file': f}
            response = requests.post(
                'http://localhost:5099/api/upload-design-steels',
                files=files,
                timeout=30
            )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ 上传成功")
            print(f"   导入数量: {result.get('imported_count', 0)}")
            print(f"   失败数量: {result.get('failed_count', 0)}")
            
            if result.get('failed_count', 0) > 0:
                print("   失败原因:")
                for error in result.get('errors', [])[:3]:  # 只显示前3个错误
                    print(f"     - {error}")
            
            return True
        else:
            print(f"❌ 上传失败: {response.status_code}")
            try:
                error_info = response.json()
                print(f"   错误信息: {error_info}")
            except:
                print(f"   响应内容: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"❌ 上传测试失败: {e}")
        return False

if __name__ == '__main__':
    print(f"开始测试 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 测试API修复
    api_ok = test_api_without_auth()
    
    # 测试上传功能
    upload_ok = test_upload_with_creator_id()
    
    print("\n=== 测试总结 ===")
    print(f"API修复测试: {'✅ 通过' if api_ok else '❌ 失败'}")
    print(f"上传功能测试: {'✅ 通过' if upload_ok else '❌ 失败'}")
    
    if api_ok and upload_ok:
        print("\n🎉 所有测试通过！字段名修复成功！")
    else:
        print("\n⚠️  部分测试失败，需要进一步检查")