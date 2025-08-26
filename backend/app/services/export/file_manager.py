# -*- coding: utf-8 -*-
"""
导出文件管理器
处理导出文件的管理、清理和统计功能
"""

import os
import logging
import shutil
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class ExportFileManager:
    """导出文件管理器"""
    
    def __init__(self, export_dir: str = None):
        """初始化文件管理器"""
        self.export_dir = export_dir or os.path.join(os.getcwd(), 'exports')
        self.ensure_export_directory()
    
    def ensure_export_directory(self):
        """确保导出目录存在"""
        try:
            os.makedirs(self.export_dir, exist_ok=True)
            logger.info(f"导出目录已准备: {self.export_dir}")
        except Exception as e:
            logger.error(f"创建导出目录失败: {str(e)}")
            raise
    
    def generate_filename(self, prefix: str, format_type: str, timestamp: bool = True) -> str:
        """生成文件名"""
        if timestamp:
            timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{prefix}_{timestamp_str}.{format_type}"
        else:
            filename = f"{prefix}.{format_type}"
        
        return filename
    
    def get_filepath(self, filename: str) -> str:
        """获取完整文件路径"""
        return os.path.join(self.export_dir, filename)
    
    def list_export_files(self, file_type: str = None, days: int = None) -> List[Dict[str, Any]]:
        """列出导出文件"""
        files = []
        
        try:
            if not os.path.exists(self.export_dir):
                return files
            
            for filename in os.listdir(self.export_dir):
                filepath = os.path.join(self.export_dir, filename)
                
                if not os.path.isfile(filepath):
                    continue
                
                # 文件类型过滤
                if file_type and not filename.lower().endswith(f'.{file_type.lower()}'):
                    continue
                
                # 获取文件信息
                stat = os.stat(filepath)
                created_time = datetime.fromtimestamp(stat.st_ctime)
                modified_time = datetime.fromtimestamp(stat.st_mtime)
                file_size = stat.st_size
                
                # 时间过滤
                if days is not None:
                    cutoff_date = datetime.now() - timedelta(days=days)
                    if created_time < cutoff_date:
                        continue
                
                files.append({
                    'filename': filename,
                    'filepath': filepath,
                    'size': file_size,
                    'size_mb': round(file_size / (1024 * 1024), 2),
                    'created_time': created_time.isoformat(),
                    'modified_time': modified_time.isoformat(),
                    'extension': os.path.splitext(filename)[1][1:].lower()
                })
            
            # 按创建时间排序（最新的在前）
            files.sort(key=lambda x: x['created_time'], reverse=True)
            
        except Exception as e:
            logger.error(f"列出导出文件失败: {str(e)}")
            raise
        
        return files
    
    def delete_export_file(self, filename: str) -> bool:
        """删除导出文件"""
        try:
            filepath = os.path.join(self.export_dir, filename)
            
            if not os.path.exists(filepath):
                logger.warning(f"文件不存在: {filename}")
                return False
            
            os.remove(filepath)
            logger.info(f"已删除导出文件: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"删除导出文件失败: {str(e)}")
            return False
    
    def delete_multiple_files(self, filenames: List[str]) -> Dict[str, bool]:
        """批量删除导出文件"""
        results = {}
        
        for filename in filenames:
            results[filename] = self.delete_export_file(filename)
        
        return results
    
    def cleanup_old_exports(self, days: int = 30, file_types: List[str] = None) -> Dict[str, Any]:
        """清理旧的导出文件"""
        cleanup_results = {
            'deleted_files': [],
            'deleted_count': 0,
            'freed_space_mb': 0,
            'errors': []
        }
        
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            if not os.path.exists(self.export_dir):
                return cleanup_results
            
            for filename in os.listdir(self.export_dir):
                filepath = os.path.join(self.export_dir, filename)
                
                if not os.path.isfile(filepath):
                    continue
                
                # 文件类型过滤
                if file_types:
                    file_ext = os.path.splitext(filename)[1][1:].lower()
                    if file_ext not in [ft.lower() for ft in file_types]:
                        continue
                
                # 检查文件创建时间
                stat = os.stat(filepath)
                created_time = datetime.fromtimestamp(stat.st_ctime)
                
                if created_time < cutoff_date:
                    try:
                        file_size = stat.st_size
                        os.remove(filepath)
                        
                        cleanup_results['deleted_files'].append({
                            'filename': filename,
                            'size_mb': round(file_size / (1024 * 1024), 2),
                            'created_time': created_time.isoformat()
                        })
                        cleanup_results['deleted_count'] += 1
                        cleanup_results['freed_space_mb'] += file_size / (1024 * 1024)
                        
                        logger.info(f"已清理旧文件: {filename}")
                        
                    except Exception as e:
                        error_msg = f"删除文件 {filename} 失败: {str(e)}"
                        cleanup_results['errors'].append(error_msg)
                        logger.error(error_msg)
            
            cleanup_results['freed_space_mb'] = round(cleanup_results['freed_space_mb'], 2)
            
            logger.info(f"清理完成: 删除 {cleanup_results['deleted_count']} 个文件，释放 {cleanup_results['freed_space_mb']} MB 空间")
            
        except Exception as e:
            error_msg = f"清理导出文件失败: {str(e)}"
            cleanup_results['errors'].append(error_msg)
            logger.error(error_msg)
        
        return cleanup_results
    
    def get_directory_stats(self) -> Dict[str, Any]:
        """获取导出目录统计信息"""
        stats = {
            'total_files': 0,
            'total_size_mb': 0,
            'file_types': {},
            'oldest_file': None,
            'newest_file': None,
            'directory_path': self.export_dir
        }
        
        try:
            if not os.path.exists(self.export_dir):
                return stats
            
            oldest_time = None
            newest_time = None
            
            for filename in os.listdir(self.export_dir):
                filepath = os.path.join(self.export_dir, filename)
                
                if not os.path.isfile(filepath):
                    continue
                
                # 文件统计
                stat = os.stat(filepath)
                file_size = stat.st_size
                created_time = datetime.fromtimestamp(stat.st_ctime)
                
                stats['total_files'] += 1
                stats['total_size_mb'] += file_size / (1024 * 1024)
                
                # 文件类型统计
                file_ext = os.path.splitext(filename)[1][1:].lower() or 'no_extension'
                if file_ext not in stats['file_types']:
                    stats['file_types'][file_ext] = {'count': 0, 'size_mb': 0}
                
                stats['file_types'][file_ext]['count'] += 1
                stats['file_types'][file_ext]['size_mb'] += file_size / (1024 * 1024)
                
                # 最新和最旧文件
                if oldest_time is None or created_time < oldest_time:
                    oldest_time = created_time
                    stats['oldest_file'] = {
                        'filename': filename,
                        'created_time': created_time.isoformat()
                    }
                
                if newest_time is None or created_time > newest_time:
                    newest_time = created_time
                    stats['newest_file'] = {
                        'filename': filename,
                        'created_time': created_time.isoformat()
                    }
            
            # 四舍五入
            stats['total_size_mb'] = round(stats['total_size_mb'], 2)
            for file_type in stats['file_types']:
                stats['file_types'][file_type]['size_mb'] = round(
                    stats['file_types'][file_type]['size_mb'], 2
                )
            
        except Exception as e:
            logger.error(f"获取目录统计信息失败: {str(e)}")
            raise
        
        return stats
    
    def archive_old_exports(self, days: int = 90, archive_dir: str = None) -> Dict[str, Any]:
        """归档旧的导出文件"""
        if archive_dir is None:
            archive_dir = os.path.join(self.export_dir, 'archive')
        
        archive_results = {
            'archived_files': [],
            'archived_count': 0,
            'archive_directory': archive_dir,
            'errors': []
        }
        
        try:
            # 创建归档目录
            os.makedirs(archive_dir, exist_ok=True)
            
            cutoff_date = datetime.now() - timedelta(days=days)
            
            if not os.path.exists(self.export_dir):
                return archive_results
            
            for filename in os.listdir(self.export_dir):
                filepath = os.path.join(self.export_dir, filename)
                
                if not os.path.isfile(filepath):
                    continue
                
                # 检查文件创建时间
                stat = os.stat(filepath)
                created_time = datetime.fromtimestamp(stat.st_ctime)
                
                if created_time < cutoff_date:
                    try:
                        archive_filepath = os.path.join(archive_dir, filename)
                        
                        # 如果归档文件已存在，添加时间戳
                        if os.path.exists(archive_filepath):
                            name, ext = os.path.splitext(filename)
                            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                            archive_filename = f"{name}_{timestamp}{ext}"
                            archive_filepath = os.path.join(archive_dir, archive_filename)
                        
                        shutil.move(filepath, archive_filepath)
                        
                        archive_results['archived_files'].append({
                            'original_filename': filename,
                            'archive_filename': os.path.basename(archive_filepath),
                            'created_time': created_time.isoformat()
                        })
                        archive_results['archived_count'] += 1
                        
                        logger.info(f"已归档文件: {filename}")
                        
                    except Exception as e:
                        error_msg = f"归档文件 {filename} 失败: {str(e)}"
                        archive_results['errors'].append(error_msg)
                        logger.error(error_msg)
            
            logger.info(f"归档完成: 归档 {archive_results['archived_count']} 个文件")
            
        except Exception as e:
            error_msg = f"归档导出文件失败: {str(e)}"
            archive_results['errors'].append(error_msg)
            logger.error(error_msg)
        
        return archive_results
    
    def validate_file_access(self, filename: str) -> Dict[str, Any]:
        """验证文件访问权限"""
        filepath = os.path.join(self.export_dir, filename)
        
        validation = {
            'exists': False,
            'readable': False,
            'writable': False,
            'size': 0,
            'filepath': filepath
        }
        
        try:
            if os.path.exists(filepath):
                validation['exists'] = True
                validation['readable'] = os.access(filepath, os.R_OK)
                validation['writable'] = os.access(filepath, os.W_OK)
                validation['size'] = os.path.getsize(filepath)
        
        except Exception as e:
            logger.error(f"验证文件访问权限失败: {str(e)}")
        
        return validation
