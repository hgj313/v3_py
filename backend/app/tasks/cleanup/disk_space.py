# -*- coding: utf-8 -*-
"""
磁盘空间清理模块
实现磁盘空间监控和清理功能
"""

import logging
import os
import shutil
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple

from app.celery_app import celery_app
from .base import get_disk_usage, get_directory_size, cleanup_directory, safe_delete_file

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, queue='cleanup')
def monitor_disk_space_task(self, warning_threshold: float = 80.0, critical_threshold: float = 90.0) -> Dict[str, Any]:
    """
    监控磁盘空间使用情况
    
    Args:
        warning_threshold: 警告阈值（百分比）
        critical_threshold: 严重阈值（百分比）
        
    Returns:
        Dict: 监控结果
    """
    try:
        logger.info(f"开始监控磁盘空间，警告阈值: {warning_threshold}%, 严重阈值: {critical_threshold}%")
        
        # 获取当前工作目录的磁盘使用情况
        disk_usage = get_disk_usage('.')
        
        usage_percent = (disk_usage['used'] / disk_usage['total']) * 100
        
        monitor_result = {
            'warning_threshold': warning_threshold,
            'critical_threshold': critical_threshold,
            'disk_usage': disk_usage,
            'usage_percent': usage_percent,
            'status': 'normal',
            'recommendations': [],
            'directory_sizes': {},
            'checked_at': datetime.now().isoformat()
        }
        
        # 确定状态
        if usage_percent >= critical_threshold:
            monitor_result['status'] = 'critical'
            monitor_result['recommendations'].append('立即清理磁盘空间')
        elif usage_percent >= warning_threshold:
            monitor_result['status'] = 'warning'
            monitor_result['recommendations'].append('建议清理磁盘空间')
        
        # 分析各目录大小
        directories_to_check = [
            '../../data/uploads',
            'temp',
            'cache',
            'logs',
            '../../data/exports',
            'static/uploads',
            '../../data/instance'
        ]
        
        for directory in directories_to_check:
            if os.path.exists(directory):
                try:
                    dir_size = get_directory_size(directory)
                    monitor_result['directory_sizes'][directory] = {
                        'size_bytes': dir_size,
                        'size_mb': dir_size / (1024 * 1024),
                        'size_gb': dir_size / (1024 * 1024 * 1024)
                    }
                    
                    # 如果目录过大，添加建议
                    if dir_size > 1024 * 1024 * 1024:  # 1GB
                        monitor_result['recommendations'].append(f'清理 {directory} 目录（{dir_size / (1024 * 1024 * 1024):.2f} GB）')
                
                except Exception as e:
                    logger.error(f"获取目录 {directory} 大小失败: {str(e)}")
        
        logger.info(
            f"磁盘空间监控完成，使用率: {usage_percent:.2f}%, 状态: {monitor_result['status']}"
        )
        
        return monitor_result
        
    except Exception as e:
        logger.error(f"磁盘空间监控失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def emergency_disk_cleanup_task(self, target_free_gb: float = 5.0) -> Dict[str, Any]:
    """
    紧急磁盘空间清理
    
    Args:
        target_free_gb: 目标释放空间（GB）
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始紧急磁盘空间清理，目标释放: {target_free_gb} GB")
        
        target_free_bytes = target_free_gb * 1024 * 1024 * 1024
        
        cleanup_result = {
            'target_free_gb': target_free_gb,
            'total_freed_bytes': 0,
            'total_freed_gb': 0,
            'cleanup_actions': [],
            'errors': []
        }
        
        # 清理策略：按优先级清理
        cleanup_strategies = [
            ('temp', 0, ['*.tmp', '*.temp', '*.cache']),  # 临时文件
            ('cache', 1, ['*']),  # 缓存文件
            ('uploads', 7, ['*']),  # 7天前的上传文件
            ('logs', 3, ['*.log*']),  # 3天前的日志
            ('exports', 1, ['*.xlsx', '*.pdf', '*.csv']),  # 1天前的导出文件
        ]
        
        for directory, max_age_days, patterns in cleanup_strategies:
            if cleanup_result['total_freed_bytes'] >= target_free_bytes:
                break
                
            if os.path.exists(directory):
                try:
                    logger.info(f"清理目录: {directory}")
                    
                    result = cleanup_directory(
                        directory,
                        max_age_days=max_age_days,
                        file_patterns=patterns
                    )
                    
                    freed_bytes = result.get('space_freed_mb', 0) * 1024 * 1024
                    cleanup_result['total_freed_bytes'] += freed_bytes
                    
                    cleanup_result['cleanup_actions'].append({
                        'directory': directory,
                        'max_age_days': max_age_days,
                        'files_deleted': result.get('files_deleted', 0),
                        'space_freed_mb': result.get('space_freed_mb', 0)
                    })
                    
                    if result.get('errors'):
                        cleanup_result['errors'].extend(result['errors'])
                
                except Exception as e:
                    error_msg = f"清理目录 {directory} 失败: {str(e)}"
                    logger.error(error_msg)
                    cleanup_result['errors'].append(error_msg)
        
        # 如果还需要更多空间，清理更多文件
        if cleanup_result['total_freed_bytes'] < target_free_bytes:
            remaining_needed = target_free_bytes - cleanup_result['total_freed_bytes']
            logger.warning(f"仍需释放 {remaining_needed / (1024 * 1024 * 1024):.2f} GB 空间")
            
            # 更激进的清理策略
            aggressive_cleanup = _aggressive_disk_cleanup(remaining_needed)
            
            cleanup_result['total_freed_bytes'] += aggressive_cleanup.get('freed_bytes', 0)
            cleanup_result['cleanup_actions'].extend(aggressive_cleanup.get('actions', []))
            cleanup_result['errors'].extend(aggressive_cleanup.get('errors', []))
        
        cleanup_result['total_freed_gb'] = cleanup_result['total_freed_bytes'] / (1024 * 1024 * 1024)
        cleanup_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(
            f"紧急磁盘清理完成，释放 {cleanup_result['total_freed_gb']:.2f} GB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"紧急磁盘清理失败: {str(e)}")
        raise


def _aggressive_disk_cleanup(target_bytes: int) -> Dict[str, Any]:
    """
    激进的磁盘清理策略
    
    Args:
        target_bytes: 目标释放字节数
        
    Returns:
        Dict: 清理结果
    """
    result = {
        'freed_bytes': 0,
        'actions': [],
        'errors': []
    }
    
    try:
        # 清理所有临时目录
        temp_dirs = [
            '/tmp',
            'C:\\Windows\\Temp',
            'C:\\Users\\*\\AppData\\Local\\Temp',
            'temp',
            'tmp',
            '.tmp'
        ]
        
        for temp_dir in temp_dirs:
            if os.path.exists(temp_dir) and result['freed_bytes'] < target_bytes:
                try:
                    cleanup_result = cleanup_directory(temp_dir, max_age_days=0)
                    freed_bytes = cleanup_result.get('space_freed_mb', 0) * 1024 * 1024
                    result['freed_bytes'] += freed_bytes
                    
                    result['actions'].append({
                        'action': 'aggressive_temp_cleanup',
                        'directory': temp_dir,
                        'files_deleted': cleanup_result.get('files_deleted', 0),
                        'space_freed_mb': cleanup_result.get('space_freed_mb', 0)
                    })
                
                except Exception as e:
                    result['errors'].append(f"激进清理 {temp_dir} 失败: {str(e)}")
        
        # 清理大文件
        if result['freed_bytes'] < target_bytes:
            large_files = _find_large_files('.', min_size_mb=100)
            
            for file_path, file_size in large_files:
                if result['freed_bytes'] >= target_bytes:
                    break
                    
                try:
                    # 只删除临时和缓存文件
                    if any(keyword in file_path.lower() for keyword in ['temp', 'cache', 'tmp', '.log']):
                        if safe_delete_file(file_path):
                            result['freed_bytes'] += file_size
                            
                            result['actions'].append({
                                'action': 'large_file_cleanup',
                                'file_path': file_path,
                                'file_size_mb': file_size / (1024 * 1024)
                            })
                
                except Exception as e:
                    result['errors'].append(f"删除大文件 {file_path} 失败: {str(e)}")
    
    except Exception as e:
        result['errors'].append(f"激进清理策略失败: {str(e)}")
    
    return result


def _find_large_files(directory: str, min_size_mb: int = 100) -> List[Tuple[str, int]]:
    """
    查找大文件
    
    Args:
        directory: 搜索目录
        min_size_mb: 最小文件大小（MB）
        
    Returns:
        List: 大文件列表 [(文件路径, 文件大小)]
    """
    large_files = []
    min_size_bytes = min_size_mb * 1024 * 1024
    
    try:
        for root, dirs, files in os.walk(directory):
            # 跳过系统目录
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__']]
            
            for file in files:
                try:
                    file_path = os.path.join(root, file)
                    file_size = os.path.getsize(file_path)
                    
                    if file_size >= min_size_bytes:
                        large_files.append((file_path, file_size))
                
                except Exception:
                    continue
    
    except Exception as e:
        logger.error(f"查找大文件失败: {str(e)}")
    
    # 按文件大小排序，最大的在前
    large_files.sort(key=lambda x: x[1], reverse=True)
    
    return large_files


@celery_app.task(bind=True, queue='cleanup')
def cleanup_disk_space_by_threshold_task(self, usage_threshold: float = 85.0) -> Dict[str, Any]:
    """
    根据磁盘使用率阈值进行清理
    
    Args:
        usage_threshold: 使用率阈值（百分比）
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"开始根据阈值清理磁盘空间，阈值: {usage_threshold}%")
        
        # 检查当前磁盘使用率
        disk_usage = get_disk_usage('.')
        current_usage = (disk_usage['used'] / disk_usage['total']) * 100
        
        cleanup_result = {
            'usage_threshold': usage_threshold,
            'current_usage': current_usage,
            'cleanup_needed': current_usage > usage_threshold,
            'actions_taken': [],
            'total_freed_gb': 0,
            'final_usage': current_usage
        }
        
        if not cleanup_result['cleanup_needed']:
            logger.info(f"磁盘使用率 {current_usage:.2f}% 低于阈值，无需清理")
            return cleanup_result
        
        # 计算需要释放的空间
        target_usage = usage_threshold - 5.0  # 目标使用率比阈值低5%
        target_free_bytes = disk_usage['total'] * (current_usage - target_usage) / 100
        target_free_gb = target_free_bytes / (1024 * 1024 * 1024)
        
        logger.info(f"需要释放约 {target_free_gb:.2f} GB 空间")
        
        # 执行清理
        emergency_result = emergency_disk_cleanup_task.apply(
            args=[target_free_gb]
        ).get()
        
        cleanup_result['actions_taken'] = emergency_result.get('cleanup_actions', [])
        cleanup_result['total_freed_gb'] = emergency_result.get('total_freed_gb', 0)
        
        # 重新检查磁盘使用率
        final_disk_usage = get_disk_usage('.')
        cleanup_result['final_usage'] = (final_disk_usage['used'] / final_disk_usage['total']) * 100
        
        cleanup_result['completed_at'] = datetime.now().isoformat()
        
        logger.info(
            f"阈值清理完成，使用率从 {current_usage:.2f}% 降至 {cleanup_result['final_usage']:.2f}%，"
            f"释放 {cleanup_result['total_freed_gb']:.2f} GB 空间"
        )
        
        return cleanup_result
        
    except Exception as e:
        logger.error(f"阈值清理失败: {str(e)}")
        raise


@celery_app.task(bind=True, queue='cleanup')
def analyze_disk_usage_task(self) -> Dict[str, Any]:
    """
    分析磁盘使用情况
    
    Returns:
        Dict: 分析结果
    """
    try:
        logger.info("开始分析磁盘使用情况")
        
        analysis_result = {
            'disk_usage': get_disk_usage('.'),
            'directory_analysis': {},
            'large_files': [],
            'recommendations': [],
            'analyzed_at': datetime.now().isoformat()
        }
        
        # 分析各目录使用情况
        directories_to_analyze = [
            'app',
            'uploads',
            'temp',
            'cache',
            'logs',
            'exports',
            'static',
            'instance',
            'migrations',
            'tests'
        ]
        
        total_analyzed_size = 0
        
        for directory in directories_to_analyze:
            if os.path.exists(directory):
                try:
                    dir_size = get_directory_size(directory)
                    total_analyzed_size += dir_size
                    
                    analysis_result['directory_analysis'][directory] = {
                        'size_bytes': dir_size,
                        'size_mb': dir_size / (1024 * 1024),
                        'size_gb': dir_size / (1024 * 1024 * 1024),
                        'file_count': _count_files_in_directory(directory)
                    }
                    
                    # 生成建议
                    if dir_size > 500 * 1024 * 1024:  # 500MB
                        analysis_result['recommendations'].append(
                            f"目录 {directory} 占用 {dir_size / (1024 * 1024):.2f} MB，建议清理"
                        )
                
                except Exception as e:
                    logger.error(f"分析目录 {directory} 失败: {str(e)}")
        
        # 查找大文件
        analysis_result['large_files'] = _find_large_files('.', min_size_mb=50)[:20]  # 前20个大文件
        
        # 计算分析覆盖率
        total_disk_used = analysis_result['disk_usage']['used']
        coverage_percent = (total_analyzed_size / total_disk_used) * 100 if total_disk_used > 0 else 0
        
        analysis_result['analysis_coverage'] = {
            'analyzed_size_gb': total_analyzed_size / (1024 * 1024 * 1024),
            'total_used_gb': total_disk_used / (1024 * 1024 * 1024),
            'coverage_percent': coverage_percent
        }
        
        logger.info(
            f"磁盘使用分析完成，分析覆盖率: {coverage_percent:.2f}%"
        )
        
        return analysis_result
        
    except Exception as e:
        logger.error(f"磁盘使用分析失败: {str(e)}")
        raise


def _count_files_in_directory(directory: str) -> int:
    """
    计算目录中的文件数量
    
    Args:
        directory: 目录路径
        
    Returns:
        int: 文件数量
    """
    try:
        file_count = 0
        for root, dirs, files in os.walk(directory):
            file_count += len(files)
        return file_count
    except Exception:
        return 0