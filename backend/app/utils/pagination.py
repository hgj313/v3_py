# -*- coding: utf-8 -*-
"""
分页工具模块
提供数据分页功能
"""

from flask import request
from sqlalchemy.orm import Query
from typing import Dict, Any, Optional


class Pagination:
    """分页类"""
    
    def __init__(self, page: int, per_page: int, total: int, items: list):
        self.page = page
        self.per_page = per_page
        self.total = total
        self.items = items
        self.pages = (total + per_page - 1) // per_page if per_page > 0 else 0
        self.has_prev = page > 1
        self.has_next = page < self.pages
        self.prev_num = page - 1 if self.has_prev else None
        self.next_num = page + 1 if self.has_next else None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'page': self.page,
            'per_page': self.per_page,
            'total': self.total,
            'pages': self.pages,
            'has_prev': self.has_prev,
            'has_next': self.has_next,
            'prev_num': self.prev_num,
            'next_num': self.next_num,
            'items': self.items
        }


def paginate_query(query: Query, page: Optional[int] = None, per_page: Optional[int] = None) -> Pagination:
    """对查询进行分页
    
    Args:
        query: SQLAlchemy查询对象
        page: 页码，默认从请求参数获取
        per_page: 每页数量，默认从请求参数获取
    
    Returns:
        Pagination: 分页对象
    """
    if page is None:
        page = request.args.get('page', 1, type=int)
    if per_page is None:
        per_page = request.args.get('per_page', 20, type=int)
    
    # 限制每页最大数量
    per_page = min(per_page, 100)
    
    # 计算总数
    total = query.count()
    
    # 计算偏移量
    offset = (page - 1) * per_page
    
    # 获取当前页数据
    items = query.offset(offset).limit(per_page).all()
    
    return Pagination(page, per_page, total, items)


def get_pagination_params() -> tuple[int, int]:
    """从请求参数获取分页参数
    
    Returns:
        tuple: (page, per_page)
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    # 确保参数有效
    page = max(1, page)
    per_page = min(max(1, per_page), 100)
    
    return page, per_page


def create_pagination_response(pagination: Pagination, data_key: str = 'items') -> Dict[str, Any]:
    """创建分页响应
    
    Args:
        pagination: 分页对象
        data_key: 数据字段名
    
    Returns:
        dict: 分页响应数据
    """
    response = pagination.to_dict()
    response[data_key] = response.pop('items')
    return response