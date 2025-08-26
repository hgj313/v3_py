# -*- coding: utf-8 -*-
"""
清理任务基础工具模块
提供清理任务的通用功能和辅助函数
"""

import logging
import os
import fnmatch
from datetime import datetime
from typing import Dict, List, Any

logger = logging.getLogger(__name__)


def cleanup_directory(directory: str, cutoff_time: datetime, 
                     patterns: List[str] = None) -> Dict[str, Any]:
    """
    清理目录中的过期文件
    
    Args:
        directory: 目录路径
        cutoff_time: 截止时间
        patterns: 文件模式列表
        
    Returns:
        Dict: 清理结果
    """
    result = {
        'files_deleted': 0,
        'space_freed_mb': 0,
        'errors': []
    }
    
    try:
        for root, dirs, files in os.walk(directory):
            for file in files:
                file_path = os.path.join(root, file)
                
                try:
                    # 检查文件是否匹配模式
                    if patterns:
                        match = any(
                            fnmatch.fnmatch(file, pattern) 
                            for pattern in patterns
                        )
                        if not match:
                            continue
                    
                    # 检查文件修改时间
                    file_mtime = datetime.fromtimestamp(
                        os.path.getmtime(file_path)
                    )
                    
                    if file_mtime < cutoff_time:
                        # 获取文件大小
                        file_size = os.path.getsize(file_path)
                        
                        # 删除文件
                        os.remove(file_path)
                        
                        result['files_deleted'] += 1
                        result['space_freed_mb'] += file_size / (1024 * 1024)
                        
                        logger.debug(f"删除过期文件: {file_path}")
                        
                except Exception as e:
                    error_msg = f"删除文件 {file_path} 失败: {str(e)}"
                    logger.warning(error_msg)
                    result['errors'].append(error_msg)
                    
    except Exception as e:
        error_msg = f"扫描目录 {directory} 失败: {str(e)}"
        logger.error(error_msg)
        result['errors'].append(error_msg)
    
    return result


def get_directory_size(directory: str) -> float:
    """
    获取目录大小（MB）
    
    Args:
        directory: 目录路径
        
    Returns:
        float: 目录大小（MB）
    """
    total_size = 0
    
    try:
        for root, dirs, files in os.walk(directory):
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    total_size += os.path.getsize(file_path)
                except (OSError, IOError):
                    # 忽略无法访问的文件
                    continue
                    
    except Exception as e:
        logger.error(f"计算目录大小失败 {directory}: {str(e)}")
        
    return total_size / (1024 * 1024)  # 转换为MB


def is_file_in_use(file_path: str) -> bool:
    """
    检查文件是否正在使用
    
    Args:
        file_path: 文件路径
        
    Returns:
        bool: 是否正在使用
    """
    try:
        # 尝试以独占模式打开文件
        with open(file_path, 'r+b') as f:
            pass
        return False
    except (IOError, OSError):
        # 文件被占用或无法访问
        return True


def safe_delete_file(file_path: str) -> bool:
    """
    安全删除文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        bool: 是否删除成功
    """
    try:
        if not os.path.exists(file_path):
            return True
            
        if is_file_in_use(file_path):
            logger.warning(f"文件正在使用中，跳过删除: {file_path}")
            return False
            
        os.remove(file_path)
        return True
        
    except Exception as e:
        logger.error(f"删除文件失败 {file_path}: {str(e)}")
        return False


def get_disk_usage(path: str) -> Dict[str, float]:
    """
    获取磁盘使用情况
    
    Args:
        path: 路径
        
    Returns:
        Dict: 磁盘使用情况（GB）
    """
    try:
        import shutil
        total, used, free = shutil.disk_usage(path)
        
        return {
            'total_gb': total / (1024**3),
            'used_gb': used / (1024**3),
            'free_gb': free / (1024**3),
            'usage_percent': (used / total) * 100
        }
    except Exception as e:
        logger.error(f"获取磁盘使用情况失败 {path}: {str(e)}")
        return {
            'total_gb': 0,
            'used_gb': 0,
            'free_gb': 0,
            'usage_percent': 0
        }