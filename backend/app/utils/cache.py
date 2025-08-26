# -*- coding: utf-8 -*-
"""
缓存工具模块
提供缓存相关的工具函数
"""

import hashlib
import json
from typing import Any, Optional
from flask import current_app


class SimpleCache:
    """
    简单的内存缓存实现
    """
    
    def __init__(self):
        self._cache = {}
    
    def get(self, key: str) -> Any:
        """获取缓存值"""
        return self._cache.get(key)
    
    def set(self, key: str, value: Any, timeout: int = 300) -> bool:
        """设置缓存值"""
        try:
            self._cache[key] = value
            return True
        except Exception:
            return False
    
    def delete(self, key: str) -> bool:
        """删除缓存"""
        try:
            if key in self._cache:
                del self._cache[key]
            return True
        except Exception:
            return False
    
    def clear(self) -> bool:
        """清空缓存"""
        try:
            self._cache.clear()
            return True
        except Exception:
            return False


# 创建全局缓存实例
cache = SimpleCache()


def cache_key(*args, **kwargs) -> str:
    """
    生成缓存键
    
    Args:
        *args: 位置参数
        **kwargs: 关键字参数
        
    Returns:
        str: 生成的缓存键
    """
    # 将参数转换为字符串并排序
    key_parts = [str(arg) for arg in args]
    key_parts.extend([f"{k}={v}" for k, v in sorted(kwargs.items())])
    
    # 生成MD5哈希
    key_string = "|".join(key_parts)
    return hashlib.md5(key_string.encode()).hexdigest()


def invalidate_cache(pattern: str) -> bool:
    """
    使缓存失效
    
    Args:
        pattern: 缓存键模式
        
    Returns:
        bool: 是否成功
    """
    try:
        # 这里应该根据实际的缓存后端实现
        # 例如Redis、Memcached等
        current_app.logger.info(f"Invalidating cache pattern: {pattern}")
        return True
    except Exception as e:
        current_app.logger.error(f"Failed to invalidate cache: {e}")
        return False


def get_cache_timeout(cache_type: str = 'default') -> int:
    """
    获取缓存超时时间
    
    Args:
        cache_type: 缓存类型
        
    Returns:
        int: 超时时间（秒）
    """
    timeouts = {
        'default': 300,  # 5分钟
        'short': 60,     # 1分钟
        'medium': 900,   # 15分钟
        'long': 3600,    # 1小时
    }
    return timeouts.get(cache_type, 300)


def cache_enabled() -> bool:
    """
    检查缓存是否启用
    
    Returns:
        bool: 缓存是否启用
    """
    return current_app.config.get('CACHE_ENABLED', True)


def get_cache_stats() -> dict:
    """
    获取缓存统计信息
    
    Returns:
        dict: 缓存统计信息
    """
    try:
        stats = {
            'enabled': cache_enabled(),
            'total_keys': len(cache._cache),
            'memory_usage': 0,  # 简化实现
            'hit_rate': 0.0,    # 简化实现
            'miss_rate': 0.0,   # 简化实现
        }
        return stats
    except Exception as e:
        current_app.logger.error(f"Failed to get cache stats: {e}")
        return {
            'enabled': False,
            'total_keys': 0,
            'memory_usage': 0,
            'hit_rate': 0.0,
            'miss_rate': 0.0,
            'error': str(e)
        }