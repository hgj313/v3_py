# -*- coding: utf-8 -*-
"""
日志清理模块
实现过期日志文件的清理功能
"""

import logging
import os
import glob
from datetime import datetime, timedelta
from typing import Dict, Any, List

from app.celery_app import celery_app
from .base import cleanup_directory, get_directory_size, safe_delete_file

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, queue='cleanup')
def cleanup_expired_log_records_task(self, max_age_days: int = 30) -> Dict[str, Any]:
    """
    清理过期的日志文件
    
    Args:
        max_age_days: 日志文件最大保留天数
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理过期日志文件，保留时间: {max_age_days} 天")
        
        log_directories = [
            'logs',
            'logs/app',
            'logs/celery',
            'logs/nginx',
            'logs/gunicorn',
            'logs/error',
            'logs/access',
            'logs/debug'
        ]
        
        cleanup_result = {
            'max_age_days': max_age_days,
            'cutoff_date': (datetime.now() - timedelta(days=max_age_days)).isoformat(),
            'directories_processed': 0,
            'files_deleted': 0,
            'space_freed_mb': 0,
            'errors': []
        }
        
        for log_dir in log_directories:
            if os.path.exists(log_dir):
                try:
                    result = cleanup_directory(
                        log_dir,
                        max_age_days=max_age_days,
                        file_patterns=['*.log', '*.log.*', '*.out', '*.err']
                    )
                    
                    cleanup_result['directories_processed'] += 1
                    cleanup_result['files_deleted'] += result.get('files_deleted', 0)
                    cleanup_result['space_freed_mb'] += result.get('space_freed_mb', 0)
                    
                    if result.get('errors'):
                        cleanup_result['errors'].extend(result['errors'])
                    
                    logger.debug(f"清理日志目录 {log_dir}: 删除 {result.get('files_deleted', 0)} 个文件")
                    
                except Exception as e:
                    error_msg = f"清理日志目录 {log_dir} 失败: {str(e)}"
                    logger.error(error_msg)
                    cleanup_result['errors'].append(error_msg)
        
        cleanup_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(
            f"日志文件清理完成，处理 {cleanup_result['directories_processed']} 个目录，"
            f"删除 {cleanup_result['files_deleted']} 个文件，"
            f"释放 {cleanup_result['space_freed_mb']:.2f} MB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"日志文件清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_log_files_by_level_task(self, log_level: str, max_age_days: int = 7) -> Dict[str, Any]:
    """
    按日志级别清理日志文件
    
    Args:
        log_level: 日志级别 (debug, info, warning, error)
        max_age_days: 日志文件最大保留天数
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理 {log_level} 级别的日志文件，保留时间: {max_age_days} 天")
        
        log_patterns = {
            'debug': ['*debug*.log*', '*DEBUG*.log*'],
            'info': ['*info*.log*', '*INFO*.log*'],
            'warning': ['*warning*.log*', '*WARNING*.log*', '*warn*.log*'],
            'error': ['*error*.log*', '*ERROR*.log*', '*err*.log*']
        }
        
        patterns = log_patterns.get(log_level.lower(), [f'*{log_level}*.log*'])
        
        cleanup_result = {
            'log_level': log_level,
            'max_age_days': max_age_days,
            'cutoff_date': (datetime.now() - timedelta(days=max_age_days)).isoformat(),
            'files_deleted': 0,
            'space_freed_mb': 0,
            'errors': []
        }
        
        cutoff_time = datetime.now() - timedelta(days=max_age_days)
        
        # 搜索所有日志目录
        log_directories = ['logs', 'logs/app', 'logs/celery', 'logs/error']
        
        for log_dir in log_directories:
            if not os.path.exists(log_dir):
                continue
                
            for pattern in patterns:
                try:
                    file_pattern = os.path.join(log_dir, pattern)
                    matching_files = glob.glob(file_pattern)
                    
                    for file_path in matching_files:
                        try:
                            if os.path.isfile(file_path):
                                file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                                
                                if file_mtime < cutoff_time:
                                    file_size = os.path.getsize(file_path)
                                    
                                    if safe_delete_file(file_path):
                                        cleanup_result['files_deleted'] += 1
                                        cleanup_result['space_freed_mb'] += file_size / (1024 * 1024)
                                        
                                        logger.debug(f"删除 {log_level} 日志文件: {file_path}")
                        
                        except Exception as e:
                            error_msg = f"删除日志文件 {file_path} 失败: {str(e)}"
                            logger.error(error_msg)
                            cleanup_result['errors'].append(error_msg)
                
                except Exception as e:
                    error_msg = f"处理日志模式 {pattern} 失败: {str(e)}"
                    logger.error(error_msg)
                    cleanup_result['errors'].append(error_msg)
        
        cleanup_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(
            f"{log_level} 级别日志文件清理完成，删除 {cleanup_result['files_deleted']} 个文件，"
            f"释放 {cleanup_result['space_freed_mb']:.2f} MB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"{log_level} 级别日志文件清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def cleanup_large_log_files_task(self, max_size_mb: int = 100) -> Dict[str, Any]:
    """
    清理过大的日志文件
    
    Args:
        max_size_mb: 日志文件最大大小（MB）
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始清理超过 {max_size_mb} MB 的日志文件")
        
        cleanup_result = {
            'max_size_mb': max_size_mb,
            'files_processed': 0,
            'files_truncated': 0,
            'files_deleted': 0,
            'space_freed_mb': 0,
            'errors': []
        }
        
        max_size_bytes = max_size_mb * 1024 * 1024
        
        # 搜索所有日志目录
        log_directories = ['logs', 'logs/app', 'logs/celery', 'logs/nginx', 'logs/gunicorn']
        
        for log_dir in log_directories:
            if not os.path.exists(log_dir):
                continue
                
            try:
                for root, dirs, files in os.walk(log_dir):
                    for file in files:
                        if file.endswith(('.log', '.out', '.err')):
                            file_path = os.path.join(root, file)
                            
                            try:
                                if os.path.isfile(file_path):
                                    file_size = os.path.getsize(file_path)
                                    cleanup_result['files_processed'] += 1
                                    
                                    if file_size > max_size_bytes:
                                        # 对于活跃的日志文件，截断而不是删除
                                        if _is_active_log_file(file_path):
                                            if _truncate_log_file(file_path, max_size_bytes // 2):
                                                cleanup_result['files_truncated'] += 1
                                                cleanup_result['space_freed_mb'] += (file_size - max_size_bytes // 2) / (1024 * 1024)
                                                logger.debug(f"截断活跃日志文件: {file_path}")
                                        else:
                                            # 对于非活跃的日志文件，直接删除
                                            if safe_delete_file(file_path):
                                                cleanup_result['files_deleted'] += 1
                                                cleanup_result['space_freed_mb'] += file_size / (1024 * 1024)
                                                logger.debug(f"删除大型日志文件: {file_path}")
                            
                            except Exception as e:
                                error_msg = f"处理日志文件 {file_path} 失败: {str(e)}"
                                logger.error(error_msg)
                                cleanup_result['errors'].append(error_msg)
            
            except Exception as e:
                error_msg = f"处理日志目录 {log_dir} 失败: {str(e)}"
                logger.error(error_msg)
                cleanup_result['errors'].append(error_msg)
        
        cleanup_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(
            f"大型日志文件清理完成，处理 {cleanup_result['files_processed']} 个文件，"
            f"截断 {cleanup_result['files_truncated']} 个文件，"
            f"删除 {cleanup_result['files_deleted']} 个文件，"
            f"释放 {cleanup_result['space_freed_mb']:.2f} MB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"大型日志文件清理失败: {str(e)}")
        raise


def _is_active_log_file(file_path: str) -> bool:
    """
    检查日志文件是否为活跃文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        bool: 是否为活跃文件
    """
    try:
        # 检查文件是否在最近1小时内被修改
        file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
        return datetime.now() - file_mtime < timedelta(hours=1)
    except Exception:
        return False


def _truncate_log_file(file_path: str, target_size: int) -> bool:
    """
    截断日志文件到指定大小
    
    Args:
        file_path: 文件路径
        target_size: 目标大小（字节）
        
    Returns:
        bool: 是否成功截断
    """
    try:
        with open(file_path, 'r+', encoding='utf-8', errors='ignore') as f:
            # 移动到目标位置
            f.seek(target_size)
            # 截断文件
            f.truncate()
        return True
    except Exception as e:
        logger.error(f"截断日志文件 {file_path} 失败: {str(e)}")
        return False


@celery_app.task(bind=True, queue='cleanup')
def rotate_log_files_task(self, max_files: int = 10) -> Dict[str, Any]:
    """
    轮转日志文件
    
    Args:
        max_files: 每个日志文件最大保留数量
        
    Returns:
        Dict: 轮转结果
    """
    try:
        logger.info(f"开始轮转日志文件，最大保留 {max_files} 个文件")
        
        cleanup_result = {
            'max_files': max_files,
            'files_rotated': 0,
            'files_deleted': 0,
            'space_freed_mb': 0,
            'errors': []
        }
        
        # 搜索所有日志目录
        log_directories = ['logs', 'logs/app', 'logs/celery']
        
        for log_dir in log_directories:
            if not os.path.exists(log_dir):
                continue
                
            try:
                # 查找所有日志文件组
                log_groups = _group_log_files(log_dir)
                
                for base_name, files in log_groups.items():
                    # 按修改时间排序，最新的在前
                    files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
                    
                    # 保留最新的max_files个文件，删除其余的
                    if len(files) > max_files:
                        files_to_delete = files[max_files:]
                        
                        for file_path in files_to_delete:
                            try:
                                file_size = os.path.getsize(file_path)
                                
                                if safe_delete_file(file_path):
                                    cleanup_result['files_deleted'] += 1
                                    cleanup_result['space_freed_mb'] += file_size / (1024 * 1024)
                                    
                                    logger.debug(f"删除旧日志文件: {file_path}")
                            
                            except Exception as e:
                                error_msg = f"删除旧日志文件 {file_path} 失败: {str(e)}"
                                logger.error(error_msg)
                                cleanup_result['errors'].append(error_msg)
                    
                    cleanup_result['files_rotated'] += 1
            
            except Exception as e:
                error_msg = f"轮转日志目录 {log_dir} 失败: {str(e)}"
                logger.error(error_msg)
                cleanup_result['errors'].append(error_msg)
        
        cleanup_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(
            f"日志文件轮转完成，轮转 {cleanup_result['files_rotated']} 个日志组，"
            f"删除 {cleanup_result['files_deleted']} 个文件，"
            f"释放 {cleanup_result['space_freed_mb']:.2f} MB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"日志文件轮转失败: {str(e)}")
        raise


def _group_log_files(log_dir: str) -> Dict[str, List[str]]:
    """
    将日志文件按基础名称分组
    
    Args:
        log_dir: 日志目录
        
    Returns:
        Dict: 分组后的日志文件
    """
    groups = {}
    
    try:
        for file in os.listdir(log_dir):
            if file.endswith(('.log', '.out', '.err')):
                file_path = os.path.join(log_dir, file)
                
                # 提取基础名称（去除时间戳和扩展名）
                base_name = file.split('.')[0]
                
                if base_name not in groups:
                    groups[base_name] = []
                
                groups[base_name].append(file_path)
    
    except Exception as e:
        logger.error(f"分组日志文件失败: {str(e)}")
    
    return groups