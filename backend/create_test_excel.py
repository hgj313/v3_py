import pandas as pd
import os

def create_test_excel():
    # 创建测试数据
    test_data = [
        {
            '构件编号': 'TEST001',
            '规格': 'H400x200x8x13',
            '长度': 6000,
            '宽度': 400,
            '厚度': 13,
            '材质': 'Q355B',
            '重量': 125.5
        },
        {
            '构件编号': 'TEST002', 
            '规格': 'H500x200x10x16',
            '长度': 8000,
            '宽度': 500,
            '厚度': 16,
            '材质': 'Q355B',
            '重量': 189.2
        },
        {
            '构件编号': 'TEST003',
            '规格': 'H300x150x6.5x9',
            '长度': 4000,
            '宽度': 300,
            '厚度': 9,
            '材质': 'Q235B',
            '重量': 78.3
        },
        {
            '构件编号': 'TEST004',
            '规格': 'H600x200x11x17',
            '长度': 10000,
            '宽度': 600,
            '厚度': 17,
            '材质': 'Q355B',
            '重量': 234.7
        },
        {
            '构件编号': 'TEST005',
            '规格': 'H250x125x6x9',
            '长度': 3000,
            '宽度': 250,
            '厚度': 9,
            '材质': 'Q235B',
            '重量': 45.8
        }
    ]
    
    # 创建DataFrame
    df = pd.DataFrame(test_data)
    
    # 保存为Excel文件
    output_file = 'test_design_steels.xlsx'
    df.to_excel(output_file, index=False, sheet_name='设计钢材')
    
    print(f"测试Excel文件已创建: {output_file}")
    print(f"文件路径: {os.path.abspath(output_file)}")
    print(f"数据行数: {len(df)}")
    print("\n数据预览:")
    print(df.to_string(index=False))

if __name__ == '__main__':
    create_test_excel()