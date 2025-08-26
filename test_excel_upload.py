#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试Excel文件上传功能
"""

import pandas as pd
import requests
import json
from pathlib import Path

def test_excel_upload():
    """测试Excel文件上传"""
    
    # 1. 首先读取Excel文件内容
    excel_file = r'c:\safety\V3.safety\西耳墙 - 副本.xls'
    
    print("=== 读取Excel文件内容 ===")
    try:
        df = pd.read_excel(excel_file)
        print(f"文件形状: {df.shape}")
        print(f"列名: {df.columns.tolist()}")
        print("\n前5行数据:")
        print(df.head())
        
        print("\n数据类型:")
        print(df.dtypes)
        
        print("\n空值统计:")
        print(df.isnull().sum())
        
    except Exception as e:
        print(f"读取Excel文件失败: {e}")
        return
    
    # 2. 模拟字段映射
    print("\n=== 模拟字段映射 ===")
    column_mapping = {
        '构件编号': 'name',
        '规格': 'specification',
        '长度': 'length', 
        '数量': 'quantity',
        '面积': 'cross_section',  # 这里可能有问题
        '部件编号': 'component_id'
    }
    
    # 重命名列
    df_renamed = df.rename(columns=column_mapping)
    print(f"映射后的列名: {df_renamed.columns.tolist()}")
    
    # 检查必要字段
    required_columns = ['name', 'length']
    missing_columns = [col for col in required_columns if col not in df_renamed.columns]
    
    if missing_columns:
        print(f"缺少必要的列: {missing_columns}")
    else:
        print("所有必要字段都存在")
    
    # 3. 数据转换测试
    print("\n=== 数据转换测试 ===")
    conversion_errors = []
    
    for index, row in df_renamed.iterrows():
        try:
            steel_data = {
                'name': str(row['name']),
                'length': float(row['length']),
                'width': float(row.get('width', 100.0)),  # 默认宽度
                'thickness': float(row.get('thickness', 10.0)),  # 默认厚度
                'quantity': int(row.get('quantity', 1)),
                'material_type': 'Q235'  # 默认材料类型
            }
            
            # 添加可选字段
            if 'specification' in df_renamed.columns and pd.notna(row['specification']):
                steel_data['specification'] = str(row['specification'])
            
            if 'cross_section' in df_renamed.columns and pd.notna(row['cross_section']):
                steel_data['cross_section'] = str(row['cross_section'])
                
            print(f"行 {index + 1}: {steel_data}")
            
        except Exception as e:
            conversion_errors.append({
                'row': index + 1,
                'error': str(e),
                'data': dict(row)
            })
    
    if conversion_errors:
        print(f"\n数据转换错误 ({len(conversion_errors)} 个):")
        for error in conversion_errors[:5]:  # 只显示前5个错误
            print(f"  行 {error['row']}: {error['error']}")
    
    # 4. 实际上传测试
    print("\n=== 实际上传测试 ===")
    try:
        url = 'http://localhost:5099/api/upload-design-steels'
        
        with open(excel_file, 'rb') as f:
            files = {'file': (Path(excel_file).name, f, 'application/vnd.ms-excel')}
            response = requests.post(url, files=files)
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应内容: {response.text}")
        
        if response.headers.get('content-type', '').startswith('application/json'):
            try:
                result = response.json()
                print(f"JSON响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
            except:
                pass
                
    except Exception as e:
        print(f"上传测试失败: {e}")

if __name__ == '__main__':
    test_excel_upload()