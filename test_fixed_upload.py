#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试修复后的Excel上传功能
验证重复检查逻辑是否正确工作
"""

import requests
import json
import os
from datetime import datetime

def clear_database():
    """清空数据库"""
    print("=== 清空数据库 ===")
    
    try:
        # 获取所有设计钢材
        response = requests.get('http://localhost:5099/api/design-steels', params={'per_page': 100})
        
        if response.status_code == 200:
            result = response.json()
            steels = result.get('data', [])
            
            print(f"找到 {len(steels)} 条记录")
            
            if len(steels) == 0:
                print("✅ 数据库已经是空的")
                return True
            
            # 逐个删除
            deleted_count = 0
            for steel in steels:
                try:
                    delete_response = requests.delete(
                        f'http://localhost:5099/api/design-steels/{steel["id"]}'
                    )
                    
                    if delete_response.status_code == 200:
                        deleted_count += 1
                    
                except Exception as e:
                    print(f"删除记录 {steel['id']} 时出错: {e}")
            
            print(f"✅ 清空完成，删除了 {deleted_count} 条记录")
            return True
            
        else:
            print(f"❌ 获取设计钢材列表失败: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 清空数据时出错: {e}")
        return False

def test_upload_excel():
    """测试Excel文件上传"""
    print("\n=== 测试Excel文件上传 ===")
    
    excel_file = r"c:\safety\V3.safety\西耳墙 - 副本.xls"
    
    if not os.path.exists(excel_file):
        print(f"❌ Excel文件不存在: {excel_file}")
        return False
    
    try:
        print(f"📁 文件大小: {os.path.getsize(excel_file)} 字节")
        
        with open(excel_file, 'rb') as f:
            files = {'file': ('西耳墙 - 副本.xls', f, 'application/vnd.ms-excel')}
            response = requests.post('http://localhost:5099/api/upload-design-steels', files=files)
        
        print(f"📤 上传响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get('success'):
                data = result.get('data', {})
                print(f"\n✅ 上传成功!")
                print(f"   导入数量: {data.get('imported_count', 0)}")
                print(f"   失败数量: {data.get('failed_count', 0)}")
                
                # 分析失败原因
                failed_steels = data.get('failed_steels', [])
                if failed_steels:
                    print(f"\n📊 失败记录分析:")
                    error_counts = {}
                    for failed in failed_steels:
                        error = failed.get('error', 'Unknown')
                        error_counts[error] = error_counts.get(error, 0) + 1
                    
                    for error, count in error_counts.items():
                        print(f"   {error}: {count} 次")
                    
                    # 显示前5个失败记录的详细信息
                    print(f"\n前5个失败记录:")
                    for i, failed in enumerate(failed_steels[:5], 1):
                        data_info = failed.get('data', {})
                        print(f"   {i}. {data_info.get('name', 'N/A')} - {data_info.get('specification', 'N/A')} - {failed.get('error', 'N/A')}")
                
                return True
            else:
                print(f"❌ 上传失败: {result.get('message', 'Unknown error')}")
                print(f"详细信息: {json.dumps(result, indent=2, ensure_ascii=False)}")
                return False
        else:
            print(f"❌ 上传请求失败: {response.status_code}")
            try:
                error_result = response.json()
                print(f"错误信息: {json.dumps(error_result, indent=2, ensure_ascii=False)}")
            except:
                print(f"响应内容: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 上传文件时出错: {e}")
        return False

def verify_database_content():
    """验证数据库内容"""
    print("\n=== 验证数据库内容 ===")
    
    try:
        response = requests.get('http://localhost:5099/api/design-steels', params={'per_page': 100})
        
        if response.status_code == 200:
            result = response.json()
            steels = result.get('data', [])
            total = result.get('total', 0)
            
            print(f"✅ 数据库验证成功")
            print(f"   总记录数: {total}")
            print(f"   当前页记录数: {len(steels)}")
            
            if steels:
                # 统计规格分布
                spec_counts = {}
                name_counts = {}
                
                for steel in steels:
                    spec = steel.get('specification', 'Unknown')
                    name = steel.get('name', 'Unknown')
                    
                    spec_counts[spec] = spec_counts.get(spec, 0) + 1
                    name_counts[name] = name_counts.get(name, 0) + 1
                
                print(f"\n📊 规格统计:")
                for spec, count in sorted(spec_counts.items()):
                    print(f"   {spec}: {count} 个构件")
                
                print(f"\n📋 前10条记录:")
                for i, steel in enumerate(steels[:10], 1):
                    print(f"   {i:2d}. ID:{steel.get('id'):3d} | {steel.get('name'):8s} | {steel.get('specification'):15s} | {steel.get('length'):6.0f}mm")
                
                # 检查是否有重复的规格
                duplicate_specs = {spec: count for spec, count in spec_counts.items() if count > 1}
                if duplicate_specs:
                    print(f"\n⚠️  发现重复规格:")
                    for spec, count in duplicate_specs.items():
                        print(f"   {spec}: {count} 次")
                        # 显示该规格的所有构件编号
                        same_spec_steels = [s for s in steels if s.get('specification') == spec]
                        names = [s.get('name') for s in same_spec_steels]
                        print(f"     构件编号: {', '.join(names)}")
                else:
                    print(f"\n✅ 没有发现重复规格")
            
            return len(steels)
            
        else:
            print(f"❌ 获取数据库内容失败: {response.status_code}")
            return 0
            
    except Exception as e:
        print(f"❌ 验证数据库内容时出错: {e}")
        return 0

def main():
    """主函数"""
    print("=" * 60)
    print("测试修复后的Excel上传功能")
    print(f"时间: {datetime.now()}")
    print("=" * 60)
    
    # 步骤1: 清空数据库
    if not clear_database():
        print("❌ 清空数据库失败，停止执行")
        return
    
    # 步骤2: 测试Excel上传
    upload_success = test_upload_excel()
    
    # 步骤3: 验证数据库内容
    record_count = verify_database_content()
    
    # 总结
    print("\n" + "=" * 60)
    print("测试总结:")
    print(f"  Excel上传: {'✅ 成功' if upload_success else '❌ 失败'}")
    print(f"  导入记录数: {record_count}")
    
    if upload_success and record_count > 0:
        print("\n🎉 修复成功！Excel文件已成功导入")
    elif upload_success and record_count == 0:
        print("\n⚠️  上传成功但没有记录被导入，可能所有记录都被认为是重复")
    else:
        print("\n❌ 修复失败，需要进一步调试")
    
    print("=" * 60)

if __name__ == "__main__":
    main()