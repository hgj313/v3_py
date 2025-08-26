# -*- coding: utf-8 -*-
"""
文件上传处理器
负责文件上传、验证和存储
"""

import os
import logging
from typing import Dict, Any
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

logger = logging.getLogger(__name__)


class FileUploadHandler:
    """文件上传处理器"""
    
    def __init__(self, file_manager):
        """初始化上传处理器"""
        self.file_manager = file_manager
        logger.info("文件上传处理器已初始化")
    
    def upload_file(self, file: FileStorage, file_type: str = 'data') -> Dict[str, Any]:
        """上传文件
        
        Args:
            file: 上传的文件对象
            file_type: 文件类型 ('data', 'template', 'export')
            
        Returns:
            包含上传结果的字典
        """
        try:
            # 验证文件
            validation_result = self._validate_upload_file(file)
            if not validation_result['valid']:
                return {
                    'success': False,
                    'error': validation_result['error'],
                    'details': validation_result.get('details', {})
                }
            
            # 生成安全的文件名
            filename = self._generate_safe_filename(file.filename, file_type)
            
            # 确保上传目录存在
            self.file_manager.ensure_upload_directory()
            
            # 保存文件
            file_path = os.path.join(self.file_manager.upload_folder, filename)
            file.save(file_path)
            
            # 获取文件信息
            file_info = self.file_manager.get_file_info(file_path)
            
            logger.info(f"文件上传成功: {filename}")
            
            return {
                'success': True,
                'filename': filename,
                'file_path': file_path,
                'file_info': file_info,
                'message': f'文件 {filename} 上传成功'
            }
            
        except Exception as e:
            logger.error(f"文件上传失败: {str(e)}")
            return {
                'success': False,
                'error': f'文件上传失败: {str(e)}'
            }
    
    def _validate_upload_file(self, file: FileStorage) -> Dict[str, Any]:
        """验证上传的文件
        
        Args:
            file: 上传的文件对象
            
        Returns:
            验证结果字典
        """
        try:
            # 检查文件是否存在
            if not file or not file.filename:
                return {
                    'valid': False,
                    'error': '未选择文件或文件名为空'
                }
            
            # 检查文件扩展名
            if not self.file_manager.is_allowed_file(file.filename):
                return {
                    'valid': False,
                    'error': f'不支持的文件格式，支持的格式: {", ".join(self.file_manager.allowed_extensions)}'
                }
            
            # 检查文件大小
            file.seek(0, 2)  # 移动到文件末尾
            file_size = file.tell()
            file.seek(0)  # 重置文件指针
            
            if file_size > self.file_manager.max_file_size:
                max_size_mb = self.file_manager.max_file_size / (1024 * 1024)
                current_size_mb = file_size / (1024 * 1024)
                return {
                    'valid': False,
                    'error': f'文件大小超出限制，最大允许 {max_size_mb:.1f}MB，当前文件 {current_size_mb:.1f}MB'
                }
            
            # 检查文件内容是否为空
            if file_size == 0:
                return {
                    'valid': False,
                    'error': '文件内容为空'
                }
            
            return {
                'valid': True,
                'file_size': file_size
            }
            
        except Exception as e:
            logger.error(f"文件验证失败: {str(e)}")
            return {
                'valid': False,
                'error': f'文件验证失败: {str(e)}'
            }
    
    def _generate_safe_filename(self, original_filename: str, file_type: str = 'data') -> str:
        """生成安全的文件名
        
        Args:
            original_filename: 原始文件名
            file_type: 文件类型
            
        Returns:
            安全的文件名
        """
        try:
            # 使用werkzeug的secure_filename确保文件名安全
            safe_filename = secure_filename(original_filename)
            
            # 如果文件名为空，生成默认名称
            if not safe_filename:
                import time
                timestamp = int(time.time())
                safe_filename = f"{file_type}_{timestamp}.csv"
            
            # 添加时间戳避免文件名冲突
            name, ext = os.path.splitext(safe_filename)
            import time
            timestamp = int(time.time())
            
            # 根据文件类型添加前缀
            type_prefix = {
                'data': 'data',
                'template': 'template',
                'export': 'export'
            }.get(file_type, 'file')
            
            final_filename = f"{type_prefix}_{name}_{timestamp}{ext}"
            
            return final_filename
            
        except Exception as e:
            logger.error(f"生成安全文件名失败: {str(e)}")
            # 返回一个默认的安全文件名
            import time
            timestamp = int(time.time())
            return f"{file_type}_{timestamp}.csv"
    
    def validate_file_content(self, file_path: str) -> Dict[str, Any]:
        """验证文件内容
        
        Args:
            file_path: 文件路径
            
        Returns:
            验证结果字典
        """
        try:
            if not os.path.exists(file_path):
                return {
                    'valid': False,
                    'error': '文件不存在'
                }
            
            # 获取文件扩展名
            _, ext = os.path.splitext(file_path)
            ext = ext.lower()
            
            # 根据文件类型进行基本内容验证
            if ext == '.csv':
                return self._validate_csv_content(file_path)
            elif ext in ['.xlsx', '.xls']:
                return self._validate_excel_content(file_path)
            elif ext == '.json':
                return self._validate_json_content(file_path)
            else:
                return {
                    'valid': True,
                    'message': '文件格式验证跳过'
                }
                
        except Exception as e:
            logger.error(f"文件内容验证失败: {str(e)}")
            return {
                'valid': False,
                'error': f'文件内容验证失败: {str(e)}'
            }
    
    def _validate_csv_content(self, file_path: str) -> Dict[str, Any]:
        """验证CSV文件内容"""
        try:
            import csv
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                # 尝试读取第一行作为标题
                reader = csv.reader(f)
                headers = next(reader, None)
                
                if not headers:
                    return {
                        'valid': False,
                        'error': 'CSV文件为空或格式错误'
                    }
                
                # 检查是否有数据行
                data_row = next(reader, None)
                if not data_row:
                    return {
                        'valid': False,
                        'error': 'CSV文件只有标题行，没有数据'
                    }
                
                return {
                    'valid': True,
                    'headers': headers,
                    'message': 'CSV文件格式正确'
                }
                
        except Exception as e:
            return {
                'valid': False,
                'error': f'CSV文件格式错误: {str(e)}'
            }
    
    def _validate_excel_content(self, file_path: str) -> Dict[str, Any]:
        """验证Excel文件内容"""
        try:
            import pandas as pd
            
            # 尝试读取Excel文件
            df = pd.read_excel(file_path, nrows=1)
            
            if df.empty:
                return {
                    'valid': False,
                    'error': 'Excel文件为空'
                }
            
            return {
                'valid': True,
                'headers': df.columns.tolist(),
                'message': 'Excel文件格式正确'
            }
            
        except Exception as e:
            return {
                'valid': False,
                'error': f'Excel文件格式错误: {str(e)}'
            }
    
    def _validate_json_content(self, file_path: str) -> Dict[str, Any]:
        """验证JSON文件内容"""
        try:
            import json
            
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if not data:
                return {
                    'valid': False,
                    'error': 'JSON文件为空'
                }
            
            return {
                'valid': True,
                'message': 'JSON文件格式正确'
            }
            
        except json.JSONDecodeError as e:
            return {
                'valid': False,
                'error': f'JSON文件格式错误: {str(e)}'
            }
        except Exception as e:
            return {
                'valid': False,
                'error': f'JSON文件验证失败: {str(e)}'
            }