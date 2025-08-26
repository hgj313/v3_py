# -*- coding: utf-8 -*-
"""
模板生成器
负责生成各种数据导入模板
"""

import os
import logging
from typing import Dict, Any, List
import pandas as pd
from datetime import datetime

logger = logging.getLogger(__name__)


class TemplateGenerator:
    """模板生成器"""
    
    def __init__(self, file_manager):
        """初始化模板生成器"""
        self.file_manager = file_manager
        
        # 定义模板字段
        self.design_steel_template = {
            'specification': '规格型号（如：H400*200*8*13）',
            'length': '长度（mm）',
            'quantity': '数量（根）',
            'material': '材质（Q235/Q345等）',
            'unit_weight': '单重（kg/m）',
            'total_weight': '总重量（t）',
            'project': '项目名称',
            'drawing_number': '图纸编号',
            'remarks': '备注'
        }
        
        self.module_steel_template = {
            'specification': '规格型号（如：H400*200*8*13）',
            'length': '长度（mm）',
            'quantity': '数量（根）',
            'material': '材质（Q235/Q345等）',
            'unit_weight': '单重（kg/m）',
            'total_weight': '总重量（t）',
            'module_name': '模块名称',
            'position': '位置信息',
            'remarks': '备注'
        }
        
        self.remainder_template = {
            'specification': '规格型号（如：H400*200*8*13）',
            'length': '长度（mm）',
            'quantity': '数量（根）',
            'material': '材质（Q235/Q345等）',
            'unit_weight': '单重（kg/m）',
            'total_weight': '总重量（t）',
            'location': '存放位置',
            'status': '状态（available/used/reserved/damaged）',
            'source': '来源',
            'remarks': '备注'
        }
        
        logger.info("模板生成器已初始化")
    
    def generate_import_template(self, data_type: str, format: str = 'excel') -> Dict[str, Any]:
        """生成导入模板
        
        Args:
            data_type: 数据类型 ('design_steel', 'module_steel', 'remainder')
            format: 模板格式 ('excel', 'csv')
            
        Returns:
            生成结果字典
        """
        try:
            # 获取模板定义
            template_def = self._get_template_definition(data_type)
            if not template_def:
                return {
                    'success': False,
                    'error': f'不支持的数据类型: {data_type}'
                }
            
            # 生成文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'{data_type}_template_{timestamp}'
            
            # 根据格式生成模板
            if format.lower() == 'excel':
                return self._generate_excel_template(template_def, f'{filename}.xlsx', data_type)
            elif format.lower() == 'csv':
                return self._generate_csv_template(template_def, f'{filename}.csv', data_type)
            else:
                return {
                    'success': False,
                    'error': f'不支持的模板格式: {format}'
                }
                
        except Exception as e:
            logger.error(f"生成导入模板失败: {str(e)}")
            return {
                'success': False,
                'error': f'生成导入模板失败: {str(e)}'
            }
    
    def _get_template_definition(self, data_type: str) -> Dict[str, str]:
        """获取模板定义
        
        Args:
            data_type: 数据类型
            
        Returns:
            模板定义字典
        """
        templates = {
            'design_steel': self.design_steel_template,
            'module_steel': self.module_steel_template,
            'remainder': self.remainder_template
        }
        
        return templates.get(data_type)
    
    def _generate_excel_template(self, template_def: Dict[str, str], 
                               filename: str, data_type: str) -> Dict[str, Any]:
        """生成Excel模板
        
        Args:
            template_def: 模板定义
            filename: 文件名
            data_type: 数据类型
            
        Returns:
            生成结果字典
        """
        try:
            # 确保导出目录存在
            self.file_manager.ensure_upload_directory()
            
            file_path = os.path.join(self.file_manager.upload_folder, filename)
            
            # 创建Excel写入器
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                # 创建模板工作表
                self._create_template_sheet(writer, template_def, data_type)
                
                # 创建示例数据工作表
                self._create_example_sheet(writer, template_def, data_type)
                
                # 创建说明工作表
                self._create_instruction_sheet(writer, data_type)
            
            # 获取文件信息
            file_info = self.file_manager.get_file_info(file_path)
            
            logger.info(f"成功生成Excel模板: {filename}")
            
            return {
                'success': True,
                'filename': filename,
                'file_path': file_path,
                'file_info': file_info,
                'message': f'成功生成Excel模板: {filename}'
            }
            
        except Exception as e:
            logger.error(f"生成Excel模板失败: {str(e)}")
            return {
                'success': False,
                'error': f'生成Excel模板失败: {str(e)}'
            }
    
    def _generate_csv_template(self, template_def: Dict[str, str], 
                             filename: str, data_type: str) -> Dict[str, Any]:
        """生成CSV模板
        
        Args:
            template_def: 模板定义
            filename: 文件名
            data_type: 数据类型
            
        Returns:
            生成结果字典
        """
        try:
            # 确保导出目录存在
            self.file_manager.ensure_upload_directory()
            
            file_path = os.path.join(self.file_manager.upload_folder, filename)
            
            # 创建DataFrame
            headers = list(template_def.keys())
            descriptions = list(template_def.values())
            
            # 创建包含说明的模板
            df = pd.DataFrame({
                header: [desc] for header, desc in zip(headers, descriptions)
            })
            
            # 添加示例数据
            example_data = self._get_example_data(data_type)
            if example_data:
                example_df = pd.DataFrame([example_data])
                df = pd.concat([df, example_df], ignore_index=True)
            
            # 导出CSV
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
            
            # 获取文件信息
            file_info = self.file_manager.get_file_info(file_path)
            
            logger.info(f"成功生成CSV模板: {filename}")
            
            return {
                'success': True,
                'filename': filename,
                'file_path': file_path,
                'file_info': file_info,
                'message': f'成功生成CSV模板: {filename}'
            }
            
        except Exception as e:
            logger.error(f"生成CSV模板失败: {str(e)}")
            return {
                'success': False,
                'error': f'生成CSV模板失败: {str(e)}'
            }
    
    def _create_template_sheet(self, writer, template_def: Dict[str, str], data_type: str):
        """创建模板工作表
        
        Args:
            writer: Excel写入器
            template_def: 模板定义
            data_type: 数据类型
        """
        # 创建空模板
        headers = list(template_def.keys())
        df_template = pd.DataFrame(columns=headers)
        
        # 写入模板工作表
        df_template.to_excel(writer, sheet_name='导入模板', index=False)
        
        # 获取工作表对象进行格式化
        worksheet = writer.sheets['导入模板']
        
        # 设置列宽
        for i, header in enumerate(headers, 1):
            worksheet.column_dimensions[chr(64 + i)].width = 15
        
        # 添加标题行说明
        for i, (header, desc) in enumerate(template_def.items(), 1):
            cell = worksheet.cell(row=1, column=i)
            cell.comment = desc
    
    def _create_example_sheet(self, writer, template_def: Dict[str, str], data_type: str):
        """创建示例数据工作表
        
        Args:
            writer: Excel写入器
            template_def: 模板定义
            data_type: 数据类型
        """
        # 获取示例数据
        example_data = self._get_example_data(data_type)
        if not example_data:
            return
        
        # 创建示例数据DataFrame
        df_example = pd.DataFrame([example_data])
        
        # 写入示例工作表
        df_example.to_excel(writer, sheet_name='示例数据', index=False)
        
        # 获取工作表对象进行格式化
        worksheet = writer.sheets['示例数据']
        
        # 设置列宽
        for i in range(1, len(example_data) + 1):
            worksheet.column_dimensions[chr(64 + i)].width = 15
    
    def _create_instruction_sheet(self, writer, data_type: str):
        """创建说明工作表
        
        Args:
            writer: Excel写入器
            data_type: 数据类型
        """
        # 获取说明内容
        instructions = self._get_instructions(data_type)
        
        # 创建说明DataFrame
        df_instructions = pd.DataFrame({
            '说明项目': list(instructions.keys()),
            '详细说明': list(instructions.values())
        })
        
        # 写入说明工作表
        df_instructions.to_excel(writer, sheet_name='使用说明', index=False)
        
        # 获取工作表对象进行格式化
        worksheet = writer.sheets['使用说明']
        
        # 设置列宽
        worksheet.column_dimensions['A'].width = 20
        worksheet.column_dimensions['B'].width = 50
    
    def _get_example_data(self, data_type: str) -> Dict[str, Any]:
        """获取示例数据
        
        Args:
            data_type: 数据类型
            
        Returns:
            示例数据字典
        """
        examples = {
            'design_steel': {
                'specification': 'H400*200*8*13',
                'length': 6000,
                'quantity': 10,
                'material': 'Q235',
                'unit_weight': 66.73,
                'total_weight': 4.004,
                'project': '示例项目',
                'drawing_number': 'DWG-001',
                'remarks': '示例备注'
            },
            'module_steel': {
                'specification': 'H300*150*6.5*9',
                'length': 4500,
                'quantity': 8,
                'material': 'Q345',
                'unit_weight': 37.7,
                'total_weight': 1.359,
                'module_name': '示例模块A',
                'position': 'A区-1层',
                'remarks': '示例备注'
            },
            'remainder': {
                'specification': 'H250*125*6*9',
                'length': 2800,
                'quantity': 5,
                'material': 'Q235',
                'unit_weight': 29.7,
                'total_weight': 0.416,
                'location': '仓库A-01',
                'status': 'available',
                'source': '项目余料',
                'remarks': '示例备注'
            }
        }
        
        return examples.get(data_type, {})
    
    def _get_instructions(self, data_type: str) -> Dict[str, str]:
        """获取使用说明
        
        Args:
            data_type: 数据类型
            
        Returns:
            说明内容字典
        """
        common_instructions = {
            '文件格式': '支持Excel(.xlsx)和CSV(.csv)格式',
            '编码格式': 'CSV文件请使用UTF-8编码保存',
            '必填字段': '标记为必填的字段不能为空',
            '数据类型': '请确保数值字段填入有效数字',
            '单位说明': '长度单位为毫米(mm)，重量单位为吨(t)',
            '导入步骤': '1.填写数据 2.保存文件 3.上传导入 4.验证结果'
        }
        
        specific_instructions = {
            'design_steel': {
                '规格格式': 'H型钢格式：H高度*宽度*腹板厚*翼缘厚，如H400*200*8*13',
                '材质选择': '常用材质：Q235、Q345、Q390、Q420、Q460',
                '重量计算': '总重量 = 单重 × 长度 × 数量 ÷ 1000',
                '项目信息': '建议填写完整的项目名称和图纸编号'
            },
            'module_steel': {
                '模块命名': '建议使用统一的模块命名规则',
                '位置信息': '建议包含区域、楼层等详细位置信息',
                '规格格式': '同设计钢材规格格式要求'
            },
            'remainder': {
                '状态说明': 'available-可用，used-已用，reserved-预留，damaged-损坏',
                '位置管理': '建议使用统一的仓库位置编码',
                '来源追溯': '记录余料的来源项目或批次信息'
            }
        }
        
        # 合并通用说明和特定说明
        instructions = common_instructions.copy()
        instructions.update(specific_instructions.get(data_type, {}))
        
        return instructions
    
    def generate_batch_templates(self, data_types: List[str], 
                               format: str = 'excel') -> Dict[str, Any]:
        """批量生成模板
        
        Args:
            data_types: 数据类型列表
            format: 模板格式
            
        Returns:
            生成结果字典
        """
        try:
            results = []
            errors = []
            
            for data_type in data_types:
                result = self.generate_import_template(data_type, format)
                if result['success']:
                    results.append(result)
                else:
                    errors.append(f"{data_type}: {result['error']}")
            
            if errors:
                return {
                    'success': False,
                    'error': '部分模板生成失败',
                    'details': {
                        'successful': len(results),
                        'failed': len(errors),
                        'errors': errors
                    }
                }
            
            return {
                'success': True,
                'results': results,
                'count': len(results),
                'message': f'成功生成{len(results)}个模板文件'
            }
            
        except Exception as e:
            logger.error(f"批量生成模板失败: {str(e)}")
            return {
                'success': False,
                'error': f'批量生成模板失败: {str(e)}'
            }
