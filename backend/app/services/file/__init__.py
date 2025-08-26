# -*- coding: utf-8 -*-
"""
文件服务模块
提供文件上传、下载、导入、导出和格式转换功能
重构后的模块化版本
"""

import logging
from typing import Dict, Any, List
from werkzeug.datastructures import FileStorage

# 导入子模块
from .upload_handler import FileUploadHandler
from .import_service import DataImportService
from .export_service import DataExportService
from .validation_service import FileValidationService
from .template_generator import TemplateGenerator
from .file_manager import FileManager

logger = logging.getLogger(__name__)


class FileService:
    """文件服务类 - 重构后的版本"""
    
    def __init__(self, upload_folder: str = None, max_file_size: int = 16 * 1024 * 1024):
        """初始化文件服务"""
        # 初始化文件管理器
        self.file_manager = FileManager(upload_folder, max_file_size)
        
        # 初始化各个子服务
        self.upload_handler = FileUploadHandler(self.file_manager)
        self.validation_service = FileValidationService()
        self.import_service = DataImportService(self.file_manager, self.validation_service)
        self.export_service = DataExportService(self.file_manager)
        self.template_generator = TemplateGenerator(self.file_manager)
        
        # 保持向后兼容性
        self.upload_folder = self.file_manager.upload_folder
        self.max_file_size = self.file_manager.max_file_size
        self.allowed_extensions = self.file_manager.allowed_extensions
        
        logger.info("文件服务已初始化（模块化版本）")
    
    # ========== 文件上传和验证 ==========
    
    def upload_file(self, file: FileStorage, file_type: str = 'data') -> Dict[str, Any]:
        """上传文件 - 委托给上传处理器"""
        return self.upload_handler.upload_file(file, file_type)
    
    def _validate_file(self, file: FileStorage) -> Dict[str, Any]:
        """验证文件 - 向后兼容"""
        return self.validation_service.validate_file(file)
    
    def _allowed_file(self, filename: str) -> bool:
        """检查文件扩展名是否允许 - 向后兼容"""
        return self.file_manager.is_allowed_file(filename)
    
    def _get_file_info(self, file_path: str) -> Dict[str, Any]:
        """获取文件信息 - 向后兼容"""
        return self.file_manager.get_file_info(file_path)
    
    # ========== 数据导入 ==========
    
    def import_design_steels(self, file_path: str) -> Dict[str, Any]:
        """导入设计钢材数据 - 委托给导入服务"""
        return self.import_service.import_design_steels(file_path)
    
    def import_module_steels(self, file_path: str) -> Dict[str, Any]:
        """导入模块钢材数据 - 委托给导入服务"""
        return self.import_service.import_module_steels(file_path)
    
    def import_remainders(self, file_path: str) -> Dict[str, Any]:
        """导入余料数据 - 委托给导入服务"""
        return self.import_service.import_remainders(file_path)
    
    def _read_file_data(self, file_path: str) -> Dict[str, Any]:
        """读取文件数据 - 向后兼容"""
        return self.import_service.read_file_data(file_path)
    
    def _read_csv_file(self, file_path: str) -> Dict[str, Any]:
        """读取CSV文件 - 向后兼容"""
        return self.import_service.read_csv_file(file_path)
    
    def _read_excel_file(self, file_path: str) -> Dict[str, Any]:
        """读取Excel文件 - 向后兼容"""
        return self.import_service.read_excel_file(file_path)
    
    def _read_json_file(self, file_path: str) -> Dict[str, Any]:
        """读取JSON文件 - 向后兼容"""
        return self.import_service.read_json_file(file_path)
    
    # ========== 数据导出 ==========
    
    def export_optimization_result(self, result_data: Dict[str, Any], 
                                 format: str = 'excel') -> Dict[str, Any]:
        """导出优化结果 - 委托给导出服务"""
        return self.export_service.export_optimization_result(result_data, format)
    
    def export_steel_data(self, steel_data: List[Dict[str, Any]], 
                         data_type: str = 'design', format: str = 'excel') -> Dict[str, Any]:
        """导出钢材数据 - 委托给导出服务"""
        return self.export_service.export_steel_data(steel_data, data_type, format)
    
    def export_remainder_data(self, remainder_data: List[Dict[str, Any]], 
                            format: str = 'excel') -> Dict[str, Any]:
        """导出余料数据 - 委托给导出服务"""
        return self.export_service.export_remainder_data(remainder_data, format)
    
    def _export_to_excel(self, data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出到Excel - 向后兼容"""
        return self.export_service.export_to_excel(data, filename)
    
    def _export_to_csv(self, data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出到CSV - 向后兼容"""
        return self.export_service.export_to_csv(data, filename)
    
    def _export_to_json(self, data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出到JSON - 向后兼容"""
        return self.export_service.export_to_json(data, filename)
    
    def _flatten_dict_data(self, data: Dict[str, Any], prefix: str = '') -> Dict[str, Any]:
        """扁平化字典数据 - 向后兼容"""
        return self.export_service.flatten_dict_data(data, prefix)
    
    # ========== 模板生成 ==========
    
    def generate_import_template(self, data_type: str, format: str = 'excel') -> Dict[str, Any]:
        """生成导入模板 - 委托给模板生成器"""
        return self.template_generator.generate_import_template(data_type, format)
    
    # ========== 文件管理 ==========
    
    def list_files(self, file_type: str = None) -> Dict[str, Any]:
        """列出文件 - 委托给文件管理器"""
        return self.file_manager.list_files(file_type)
    
    def delete_file(self, filename: str) -> Dict[str, Any]:
        """删除文件 - 委托给文件管理器"""
        return self.file_manager.delete_file(filename)
    
    def cleanup_old_files(self, days_old: int = 7) -> Dict[str, Any]:
        """清理旧文件 - 委托给文件管理器"""
        return self.file_manager.cleanup_old_files(days_old)
    
    # ========== 数据验证 ==========
    
    def _validate_design_steel_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证设计钢材数据 - 委托给验证服务"""
        return self.validation_service.validate_design_steel_data(data)
    
    def _validate_module_steel_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证模块钢材数据 - 委托给验证服务"""
        return self.validation_service.validate_module_steel_data(data)
    
    def _validate_remainder_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证余料数据 - 委托给验证服务"""
        return self.validation_service.validate_remainder_data(data)
    
    # ========== 服务统计 ==========
    
    def get_service_statistics(self) -> Dict[str, Any]:
        """获取服务统计信息 - 委托给文件管理器"""
        return self.file_manager.get_service_statistics()