# -*- coding: utf-8 -*-
"""
数据导入服务
负责从各种格式的文件中导入数据
"""

import os
import json
import logging
from typing import Dict, Any, List
import pandas as pd

logger = logging.getLogger(__name__)


class DataImportService:
    """数据导入服务"""
    
    def __init__(self, file_manager, validation_service):
        """初始化导入服务"""
        self.file_manager = file_manager
        self.validation_service = validation_service
        logger.info("数据导入服务已初始化")
    
    def import_design_steels(self, file_path: str) -> Dict[str, Any]:
        """导入设计钢材数据
        
        Args:
            file_path: 文件路径
            
        Returns:
            导入结果字典
        """
        try:
            # 读取文件数据
            file_data = self.read_file_data(file_path)
            if not file_data['success']:
                return file_data
            
            data = file_data['data']
            
            # 验证数据格式
            validation_result = self.validation_service.validate_design_steel_data(data)
            if not validation_result['valid']:
                return {
                    'success': False,
                    'error': validation_result['error'],
                    'details': validation_result.get('details', {})
                }
            
            # 处理和转换数据
            processed_data = self._process_design_steel_data(data)
            
            logger.info(f"成功导入 {len(processed_data)} 条设计钢材数据")
            
            return {
                'success': True,
                'data': processed_data,
                'count': len(processed_data),
                'message': f'成功导入 {len(processed_data)} 条设计钢材数据'
            }
            
        except Exception as e:
            logger.error(f"导入设计钢材数据失败: {str(e)}")
            return {
                'success': False,
                'error': f'导入设计钢材数据失败: {str(e)}'
            }
    
    def import_module_steels(self, file_path: str) -> Dict[str, Any]:
        """导入模块钢材数据
        
        Args:
            file_path: 文件路径
            
        Returns:
            导入结果字典
        """
        try:
            # 读取文件数据
            file_data = self.read_file_data(file_path)
            if not file_data['success']:
                return file_data
            
            data = file_data['data']
            
            # 验证数据格式
            validation_result = self.validation_service.validate_module_steel_data(data)
            if not validation_result['valid']:
                return {
                    'success': False,
                    'error': validation_result['error'],
                    'details': validation_result.get('details', {})
                }
            
            # 处理和转换数据
            processed_data = self._process_module_steel_data(data)
            
            logger.info(f"成功导入 {len(processed_data)} 条模块钢材数据")
            
            return {
                'success': True,
                'data': processed_data,
                'count': len(processed_data),
                'message': f'成功导入 {len(processed_data)} 条模块钢材数据'
            }
            
        except Exception as e:
            logger.error(f"导入模块钢材数据失败: {str(e)}")
            return {
                'success': False,
                'error': f'导入模块钢材数据失败: {str(e)}'
            }
    
    def import_remainders(self, file_path: str) -> Dict[str, Any]:
        """导入余料数据
        
        Args:
            file_path: 文件路径
            
        Returns:
            导入结果字典
        """
        try:
            # 读取文件数据
            file_data = self.read_file_data(file_path)
            if not file_data['success']:
                return file_data
            
            data = file_data['data']
            
            # 验证数据格式
            validation_result = self.validation_service.validate_remainder_data(data)
            if not validation_result['valid']:
                return {
                    'success': False,
                    'error': validation_result['error'],
                    'details': validation_result.get('details', {})
                }
            
            # 处理和转换数据
            processed_data = self._process_remainder_data(data)
            
            logger.info(f"成功导入 {len(processed_data)} 条余料数据")
            
            return {
                'success': True,
                'data': processed_data,
                'count': len(processed_data),
                'message': f'成功导入 {len(processed_data)} 条余料数据'
            }
            
        except Exception as e:
            logger.error(f"导入余料数据失败: {str(e)}")
            return {
                'success': False,
                'error': f'导入余料数据失败: {str(e)}'
            }
    
    def read_file_data(self, file_path: str) -> Dict[str, Any]:
        """读取文件数据
        
        Args:
            file_path: 文件路径
            
        Returns:
            文件数据字典
        """
        try:
            if not os.path.exists(file_path):
                return {
                    'success': False,
                    'error': '文件不存在'
                }
            
            # 获取文件扩展名
            _, ext = os.path.splitext(file_path)
            ext = ext.lower()
            
            # 根据文件类型读取数据
            if ext == '.csv':
                return self.read_csv_file(file_path)
            elif ext in ['.xlsx', '.xls']:
                return self.read_excel_file(file_path)
            elif ext == '.json':
                return self.read_json_file(file_path)
            else:
                return {
                    'success': False,
                    'error': f'不支持的文件格式: {ext}'
                }
                
        except Exception as e:
            logger.error(f"读取文件数据失败: {str(e)}")
            return {
                'success': False,
                'error': f'读取文件数据失败: {str(e)}'
            }
    
    def read_csv_file(self, file_path: str) -> Dict[str, Any]:
        """读取CSV文件
        
        Args:
            file_path: CSV文件路径
            
        Returns:
            CSV数据字典
        """
        try:
            # 尝试不同的编码格式
            encodings = ['utf-8-sig', 'utf-8', 'gbk', 'gb2312']
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                return {
                    'success': False,
                    'error': '无法识别文件编码格式'
                }
            
            # 处理空值
            df = df.fillna('')
            
            # 转换为字典列表
            data = df.to_dict('records')
            
            return {
                'success': True,
                'data': data,
                'headers': df.columns.tolist(),
                'count': len(data)
            }
            
        except Exception as e:
            logger.error(f"读取CSV文件失败: {str(e)}")
            return {
                'success': False,
                'error': f'读取CSV文件失败: {str(e)}'
            }
    
    def read_excel_file(self, file_path: str) -> Dict[str, Any]:
        """读取Excel文件
        
        Args:
            file_path: Excel文件路径
            
        Returns:
            Excel数据字典
        """
        try:
            # 读取Excel文件
            df = pd.read_excel(file_path)
            
            # 处理空值
            df = df.fillna('')
            
            # 转换为字典列表
            data = df.to_dict('records')
            
            return {
                'success': True,
                'data': data,
                'headers': df.columns.tolist(),
                'count': len(data)
            }
            
        except Exception as e:
            logger.error(f"读取Excel文件失败: {str(e)}")
            return {
                'success': False,
                'error': f'读取Excel文件失败: {str(e)}'
            }
    
    def read_json_file(self, file_path: str) -> Dict[str, Any]:
        """读取JSON文件
        
        Args:
            file_path: JSON文件路径
            
        Returns:
            JSON数据字典
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 如果是字典，转换为列表
            if isinstance(data, dict):
                data = [data]
            elif not isinstance(data, list):
                return {
                    'success': False,
                    'error': 'JSON文件格式错误，应为对象或数组'
                }
            
            return {
                'success': True,
                'data': data,
                'count': len(data)
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON文件格式错误: {str(e)}")
            return {
                'success': False,
                'error': f'JSON文件格式错误: {str(e)}'
            }
        except Exception as e:
            logger.error(f"读取JSON文件失败: {str(e)}")
            return {
                'success': False,
                'error': f'读取JSON文件失败: {str(e)}'
            }
    
    def _process_design_steel_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """处理设计钢材数据
        
        Args:
            data: 原始数据列表
            
        Returns:
            处理后的数据列表
        """
        processed_data = []
        
        for item in data:
            try:
                processed_item = {
                    'specification': str(item.get('specification', '')).strip(),
                    'length': float(item.get('length', 0)),
                    'quantity': int(item.get('quantity', 0)),
                    'material': str(item.get('material', 'Q235')).strip(),
                    'unit_weight': float(item.get('unit_weight', 0)),
                    'total_weight': float(item.get('total_weight', 0)),
                    'project': str(item.get('project', '')).strip(),
                    'drawing_number': str(item.get('drawing_number', '')).strip(),
                    'remarks': str(item.get('remarks', '')).strip()
                }
                
                # 计算总重量（如果未提供）
                if processed_item['total_weight'] == 0 and processed_item['unit_weight'] > 0:
                    processed_item['total_weight'] = (
                        processed_item['unit_weight'] * 
                        processed_item['length'] * 
                        processed_item['quantity']
                    )
                
                processed_data.append(processed_item)
                
            except (ValueError, TypeError) as e:
                logger.warning(f"跳过无效的设计钢材数据行: {item}, 错误: {str(e)}")
                continue
        
        return processed_data
    
    def _process_module_steel_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """处理模块钢材数据
        
        Args:
            data: 原始数据列表
            
        Returns:
            处理后的数据列表
        """
        processed_data = []
        
        for item in data:
            try:
                processed_item = {
                    'specification': str(item.get('specification', '')).strip(),
                    'length': float(item.get('length', 0)),
                    'quantity': int(item.get('quantity', 0)),
                    'material': str(item.get('material', 'Q235')).strip(),
                    'unit_weight': float(item.get('unit_weight', 0)),
                    'total_weight': float(item.get('total_weight', 0)),
                    'module_name': str(item.get('module_name', '')).strip(),
                    'position': str(item.get('position', '')).strip(),
                    'remarks': str(item.get('remarks', '')).strip()
                }
                
                # 计算总重量（如果未提供）
                if processed_item['total_weight'] == 0 and processed_item['unit_weight'] > 0:
                    processed_item['total_weight'] = (
                        processed_item['unit_weight'] * 
                        processed_item['length'] * 
                        processed_item['quantity']
                    )
                
                processed_data.append(processed_item)
                
            except (ValueError, TypeError) as e:
                logger.warning(f"跳过无效的模块钢材数据行: {item}, 错误: {str(e)}")
                continue
        
        return processed_data
    
    def _process_remainder_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """处理余料数据
        
        Args:
            data: 原始数据列表
            
        Returns:
            处理后的数据列表
        """
        processed_data = []
        
        for item in data:
            try:
                processed_item = {
                    'specification': str(item.get('specification', '')).strip(),
                    'length': float(item.get('length', 0)),
                    'quantity': int(item.get('quantity', 0)),
                    'material': str(item.get('material', 'Q235')).strip(),
                    'unit_weight': float(item.get('unit_weight', 0)),
                    'total_weight': float(item.get('total_weight', 0)),
                    'location': str(item.get('location', '')).strip(),
                    'status': str(item.get('status', 'available')).strip(),
                    'source': str(item.get('source', '')).strip(),
                    'remarks': str(item.get('remarks', '')).strip()
                }
                
                # 计算总重量（如果未提供）
                if processed_item['total_weight'] == 0 and processed_item['unit_weight'] > 0:
                    processed_item['total_weight'] = (
                        processed_item['unit_weight'] * 
                        processed_item['length'] * 
                        processed_item['quantity']
                    )
                
                processed_data.append(processed_item)
                
            except (ValueError, TypeError) as e:
                logger.warning(f"跳过无效的余料数据行: {item}, 错误: {str(e)}")
                continue
        
        return processed_data