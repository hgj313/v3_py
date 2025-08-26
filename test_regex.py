#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试规格解析的正则表达式
"""

import re

def test_specification_parsing():
    """测试规格解析"""
    test_specs = [
        "[]150*5",
        "[]200*8", 
        "[]120*6",
        "150*5",
        "200x8",
        "120×6"
    ]
    
    print("测试规格解析正则表达式")
    print("=" * 40)
    
    for spec in test_specs:
        print(f"\n规格: {spec}")
        
        # 第一个正则：匹配 []数字*数字 格式
        match1 = re.search(r'\[\](\d+)\*(\d+)', spec)
        if match1:
            width = float(match1.group(1))
            thickness = float(match1.group(2))
            print(f"  正则1匹配: 宽度={width}, 厚度={thickness}")
        else:
            print(f"  正则1不匹配")
            
            # 第二个正则：匹配其他格式
            match2 = re.search(r'(\d+)[\*x×](\d+)', spec)
            if match2:
                width = float(match2.group(1))
                thickness = float(match2.group(2))
                print(f"  正则2匹配: 宽度={width}, 厚度={thickness}")
            else:
                print(f"  正则2不匹配")

if __name__ == "__main__":
    test_specification_parsing()