# -*- coding: utf-8 -*-
"""
文件管理器
负责文件的基本管理操作
"""

import os
import shutil
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from werkzeug.utils import secure_filename

logger = logging.getLogger(__name__)


class FileManager:
    """文件管理器"""
    
    def __init__(self, upload_folder: str, max_file_size: int = 50 * 1024 * 1024):
        """初始化文件管理器
        
        Args:
            upload_folder: 上传文件夹路径
            max_file_size: 最大文件大小（字节）
        """
        self.upload_folder = upload_folder
        self.max_file_size = max_file_size
        
        # 允许的文件扩展名
        self.allowed_extensions = {
            'csv', 'xlsx', 'xls', 'json', 'txt'
        }
        
        # 确保上传目录存在
        self.ensure_upload_directory()
        
        logger.info(f"文件管理器已初始化，上传目录: {upload_folder}")
    
    def ensure_upload_directory(self):
        """确保上传目录存在"""
        try:
            if not os.path.exists(self.upload_folder):
                os.makedirs(self.upload_folder, exist_ok=True)
                logger.info(f"创建上传目录: {self.upload_folder}")
        except Exception as e:
            logger.error(f"创建上传目录失败: {str(e)}")
            raise
    
    def is_allowed_file(self, filename: str) -> bool:
        """检查文件扩展名是否允许
        
        Args:
            filename: 文件名
            
        Returns:
            是否允许
        """
        return ('.' in filename and 
                filename.rsplit('.', 1)[1].lower() in self.allowed_extensions)
    
    def get_secure_filename(self, filename: str) -> str:
        """获取安全的文件名
        
        Args:
            filename: 原始文件名
            
        Returns:
            安全的文件名
        """
        # 使用werkzeug的secure_filename确保文件名安全
        secure_name = secure_filename(filename)
        
        # 如果文件名为空，生成一个默认名称
        if not secure_name:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            secure_name = f'file_{timestamp}'
        
        return secure_name
    
    def generate_unique_filename(self, filename: str) -> str:
        """生成唯一的文件名
        
        Args:
            filename: 原始文件名
            
        Returns:
            唯一的文件名
        """
        secure_name = self.get_secure_filename(filename)
        
        # 分离文件名和扩展名
        name, ext = os.path.splitext(secure_name)
        
        # 添加时间戳确保唯一性
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]
        unique_name = f"{name}_{timestamp}{ext}"
        
        # 确保文件不存在
        counter = 1
        while os.path.exists(os.path.join(self.upload_folder, unique_name)):
            unique_name = f"{name}_{timestamp}_{counter}{ext}"
            counter += 1
        
        return unique_name
    
    def get_file_info(self, file_path: str) -> Dict[str, Any]:
        """获取文件信息
        
        Args:
            file_path: 文件路径
            
        Returns:
            文件信息字典
        """
        try:
            if not os.path.exists(file_path):
                return {'exists': False}
            
            stat = os.stat(file_path)
            
            return {
                'exists': True,
                'filename': os.path.basename(file_path),
                'size': stat.st_size,
                'size_mb': round(stat.st_size / (1024 * 1024), 2),
                'created_time': datetime.fromtimestamp(stat.st_ctime),
                'modified_time': datetime.fromtimestamp(stat.st_mtime),
                'extension': os.path.splitext(file_path)[1].lower(),
                'is_readable': os.access(file_path, os.R_OK),
                'is_writable': os.access(file_path, os.W_OK)
            }
            
        except Exception as e:
            logger.error(f"获取文件信息失败: {str(e)}")
            return {
                'exists': False,
                'error': str(e)
            }
    
    def list_files(self, pattern: str = None, 
                  extension: str = None) -> List[Dict[str, Any]]:
        """列出文件
        
        Args:
            pattern: 文件名模式
            extension: 文件扩展名
            
        Returns:
            文件信息列表
        """
        try:
            files = []
            
            if not os.path.exists(self.upload_folder):
                return files
            
            for filename in os.listdir(self.upload_folder):
                file_path = os.path.join(self.upload_folder, filename)
                
                # 跳过目录
                if os.path.isdir(file_path):
                    continue
                
                # 应用过滤条件
                if pattern and pattern.lower() not in filename.lower():
                    continue
                
                if extension and not filename.lower().endswith(extension.lower()):
                    continue
                
                # 获取文件信息
                file_info = self.get_file_info(file_path)
                if file_info.get('exists'):
                    files.append(file_info)
            
            # 按修改时间排序（最新的在前）
            files.sort(key=lambda x: x.get('modified_time', datetime.min), reverse=True)
            
            return files
            
        except Exception as e:
            logger.error(f"列出文件失败: {str(e)}")
            return []
    
    def delete_file(self, filename: str) -> Dict[str, Any]:
        """删除文件
        
        Args:
            filename: 文件名
            
        Returns:
            删除结果字典
        """
        try:
            file_path = os.path.join(self.upload_folder, filename)
            
            if not os.path.exists(file_path):
                return {
                    'success': False,
                    'error': '文件不存在'
                }
            
            # 获取文件信息（删除前）
            file_info = self.get_file_info(file_path)
            
            # 删除文件
            os.remove(file_path)
            
            logger.info(f"成功删除文件: {filename}")
            
            return {
                'success': True,
                'filename': filename,
                'file_info': file_info,
                'message': f'成功删除文件: {filename}'
            }
            
        except Exception as e:
            logger.error(f"删除文件失败: {str(e)}")
            return {
                'success': False,
                'error': f'删除文件失败: {str(e)}'
            }
    
    def delete_files(self, filenames: List[str]) -> Dict[str, Any]:
        """批量删除文件
        
        Args:
            filenames: 文件名列表
            
        Returns:
            删除结果字典
        """
        try:
            results = []
            errors = []
            
            for filename in filenames:
                result = self.delete_file(filename)
                if result['success']:
                    results.append(result)
                else:
                    errors.append(f"{filename}: {result['error']}")
            
            if errors:
                return {
                    'success': False,
                    'error': '部分文件删除失败',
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
                'message': f'成功删除{len(results)}个文件'
            }
            
        except Exception as e:
            logger.error(f"批量删除文件失败: {str(e)}")
            return {
                'success': False,
                'error': f'批量删除文件失败: {str(e)}'
            }
    
    def cleanup_old_files(self, days: int = 30) -> Dict[str, Any]:
        """清理旧文件
        
        Args:
            days: 保留天数
            
        Returns:
            清理结果字典
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            old_files = []
            
            # 查找旧文件
            for filename in os.listdir(self.upload_folder):
                file_path = os.path.join(self.upload_folder, filename)
                
                if os.path.isfile(file_path):
                    file_info = self.get_file_info(file_path)
                    if (file_info.get('exists') and 
                        file_info.get('modified_time', datetime.now()) < cutoff_date):
                        old_files.append(filename)
            
            if not old_files:
                return {
                    'success': True,
                    'count': 0,
                    'message': f'没有找到{days}天前的文件'
                }
            
            # 删除旧文件
            result = self.delete_files(old_files)
            
            if result['success']:
                logger.info(f"成功清理{result['count']}个旧文件")
                return {
                    'success': True,
                    'count': result['count'],
                    'files': old_files,
                    'message': f'成功清理{result["count"]}个{days}天前的文件'
                }
            else:
                return result
                
        except Exception as e:
            logger.error(f"清理旧文件失败: {str(e)}")
            return {
                'success': False,
                'error': f'清理旧文件失败: {str(e)}'
            }
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """获取存储统计信息
        
        Returns:
            存储统计字典
        """
        try:
            if not os.path.exists(self.upload_folder):
                return {
                    'total_files': 0,
                    'total_size': 0,
                    'total_size_mb': 0,
                    'by_extension': {},
                    'oldest_file': None,
                    'newest_file': None
                }
            
            files = self.list_files()
            
            if not files:
                return {
                    'total_files': 0,
                    'total_size': 0,
                    'total_size_mb': 0,
                    'by_extension': {},
                    'oldest_file': None,
                    'newest_file': None
                }
            
            # 计算统计信息
            total_size = sum(f.get('size', 0) for f in files)
            by_extension = {}
            
            for file_info in files:
                ext = file_info.get('extension', '').lower()
                if ext not in by_extension:
                    by_extension[ext] = {'count': 0, 'size': 0}
                by_extension[ext]['count'] += 1
                by_extension[ext]['size'] += file_info.get('size', 0)
            
            # 转换扩展名统计的大小为MB
            for ext_info in by_extension.values():
                ext_info['size_mb'] = round(ext_info['size'] / (1024 * 1024), 2)
            
            # 找到最旧和最新的文件
            oldest_file = min(files, key=lambda x: x.get('modified_time', datetime.max))
            newest_file = max(files, key=lambda x: x.get('modified_time', datetime.min))
            
            return {
                'total_files': len(files),
                'total_size': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'by_extension': by_extension,
                'oldest_file': {
                    'filename': oldest_file.get('filename'),
                    'modified_time': oldest_file.get('modified_time')
                },
                'newest_file': {
                    'filename': newest_file.get('filename'),
                    'modified_time': newest_file.get('modified_time')
                }
            }
            
        except Exception as e:
            logger.error(f"获取存储统计失败: {str(e)}")
            return {
                'error': f'获取存储统计失败: {str(e)}'
            }
    
    def copy_file(self, source_filename: str, dest_filename: str) -> Dict[str, Any]:
        """复制文件
        
        Args:
            source_filename: 源文件名
            dest_filename: 目标文件名
            
        Returns:
            复制结果字典
        """
        try:
            source_path = os.path.join(self.upload_folder, source_filename)
            dest_path = os.path.join(self.upload_folder, dest_filename)
            
            if not os.path.exists(source_path):
                return {
                    'success': False,
                    'error': '源文件不存在'
                }
            
            if os.path.exists(dest_path):
                return {
                    'success': False,
                    'error': '目标文件已存在'
                }
            
            # 复制文件
            shutil.copy2(source_path, dest_path)
            
            # 获取目标文件信息
            dest_info = self.get_file_info(dest_path)
            
            logger.info(f"成功复制文件: {source_filename} -> {dest_filename}")
            
            return {
                'success': True,
                'source_filename': source_filename,
                'dest_filename': dest_filename,
                'dest_info': dest_info,
                'message': f'成功复制文件: {source_filename} -> {dest_filename}'
            }
            
        except Exception as e:
            logger.error(f"复制文件失败: {str(e)}")
            return {
                'success': False,
                'error': f'复制文件失败: {str(e)}'
            }
    
    def move_file(self, source_filename: str, dest_filename: str) -> Dict[str, Any]:
        """移动文件
        
        Args:
            source_filename: 源文件名
            dest_filename: 目标文件名
            
        Returns:
            移动结果字典
        """
        try:
            source_path = os.path.join(self.upload_folder, source_filename)
            dest_path = os.path.join(self.upload_folder, dest_filename)
            
            if not os.path.exists(source_path):
                return {
                    'success': False,
                    'error': '源文件不存在'
                }
            
            if os.path.exists(dest_path):
                return {
                    'success': False,
                    'error': '目标文件已存在'
                }
            
            # 移动文件
            shutil.move(source_path, dest_path)
            
            # 获取目标文件信息
            dest_info = self.get_file_info(dest_path)
            
            logger.info(f"成功移动文件: {source_filename} -> {dest_filename}")
            
            return {
                'success': True,
                'source_filename': source_filename,
                'dest_filename': dest_filename,
                'dest_info': dest_info,
                'message': f'成功移动文件: {source_filename} -> {dest_filename}'
            }
            
        except Exception as e:
            logger.error(f"移动文件失败: {str(e)}")
            return {
                'success': False,
                'error': f'移动文件失败: {str(e)}'
            }