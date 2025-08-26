# -*- coding: utf-8 -*-
"""
导出服务模块
提供各种格式的数据导出和报告生成功能
"""

import os
import logging
from typing import Dict, Any, Optional
from datetime import datetime

from .optimization_export import OptimizationExportService
from .inventory_export import InventoryExportService
from .statistics_export import StatisticsExportService
from .file_manager import ExportFileManager
from .format_handlers import ExcelHandler, CSVHandler, JSONHandler, PDFHandler

logger = logging.getLogger(__name__)


class ExportService:
    """导出服务主类 - 作为各种导出服务的门面"""
    
    def __init__(self, export_folder: str = None):
        self.export_folder = export_folder or 'exports'
        
        # 确保导出目录存在
        os.makedirs(self.export_folder, exist_ok=True)
        
        # 初始化子服务
        self.optimization_export = OptimizationExportService(self.export_folder)
        self.inventory_export = InventoryExportService(self.export_folder)
        self.statistics_export = StatisticsExportService(self.export_folder)
        self.file_manager = ExportFileManager(self.export_folder)
        
        # 初始化格式处理器
        self.excel_handler = ExcelHandler()
        self.csv_handler = CSVHandler()
        self.json_handler = JSONHandler()
        self.pdf_handler = PDFHandler()
    
    # ========== 优化结果导出 ==========
    
    def export_optimization_report(self, task_id: int, format: str = 'excel') -> Dict[str, Any]:
        """导出优化报告"""
        return self.optimization_export.export_report(task_id, format)
    
    # ========== 库存报告导出 ==========
    
    def export_inventory_report(self, format: str = 'excel') -> Dict[str, Any]:
        """导出库存报告"""
        return self.inventory_export.export_report(format)
    
    # ========== 统计报告导出 ==========
    
    def export_statistics_report(self, start_date: datetime = None, 
                               end_date: datetime = None, format: str = 'excel') -> Dict[str, Any]:
        """导出统计报告"""
        return self.statistics_export.export_report(start_date, end_date, format)
    
    # ========== 文件管理 ==========
    
    def list_export_files(self) -> Dict[str, Any]:
        """列出所有导出文件"""
        return self.file_manager.list_files()
    
    def delete_export_file(self, filename: str) -> Dict[str, Any]:
        """删除导出文件"""
        return self.file_manager.delete_file(filename)
    
    def cleanup_old_exports(self, days_old: int = 7) -> Dict[str, Any]:
        """清理旧的导出文件"""
        return self.file_manager.cleanup_old_files(days_old)
    
    def get_service_statistics(self) -> Dict[str, Any]:
        """获取导出服务统计信息"""
        return self.file_manager.get_statistics()


# 向后兼容性
__all__ = ['ExportService']