# -*- coding: utf-8 -*-
"""
文件服务
提供文件上传、下载、导出和格式转换功能
重构为模块化架构，使用专门的子服务处理不同功能
"""

import logging
from typing import Dict, List, Any, Optional
from werkzeug.datastructures import FileStorage

# 导入子服务模块
from .file.upload_handler import FileUploadHandler
from .file.import_service import DataImportService
from .file.export_service import DataExportService
from .file.validation_service import FileValidationService
from .file.template_generator import TemplateGenerator
from .file.file_manager import FileManager

logger = logging.getLogger(__name__)


class FileService:
    """文件服务类 - 重构为模块化架构"""
    
    def __init__(self, upload_folder: str = None, max_file_size: int = 16 * 1024 * 1024):
        """初始化文件服务
        
        Args:
            upload_folder: 上传文件夹路径
            max_file_size: 最大文件大小
        """
        self.upload_folder = upload_folder or 'uploads'
        self.max_file_size = max_file_size
        
        # 初始化子服务
        self.file_manager = FileManager(self.upload_folder, max_file_size)
        self.upload_handler = FileUploadHandler(self.file_manager)
        self.validation_service = FileValidationService()
        self.import_service = DataImportService(self.file_manager, self.validation_service)
        self.export_service = DataExportService(self.file_manager)
        self.template_generator = TemplateGenerator(self.file_manager)
        
        # 保持向后兼容的属性
        self.allowed_extensions = self.file_manager.allowed_extensions
        
        logger.info("文件服务已初始化（模块化架构）")
    
    # ========== 文件上传和验证 ==========
    
    def upload_file(self, file: FileStorage, file_type: str = 'data') -> Dict[str, Any]:
        """上传文件"""
        return self.upload_handler.upload_file(file, file_type)
    
    def _validate_file(self, file: FileStorage) -> Dict[str, Any]:
        """验证上传的文件（保持向后兼容）"""
        result = self.upload_handler.validate_file(file)
        return {
            'is_valid': result['success'],
            'error': result.get('error', ''),
            'file_size': result.get('file_size', 0)
        }
    
    def _allowed_file(self, filename: str) -> bool:
        """检查文件扩展名是否允许（保持向后兼容）"""
        return self.file_manager.is_allowed_file(filename)
    
    def _get_file_info(self, file_path: str) -> Dict[str, Any]:
        """获取文件信息（保持向后兼容）"""
        return self.file_manager.get_file_info(file_path)
    
    # ========== 数据导入 ==========
    
    def import_design_steels(self, file_path: str) -> Dict[str, Any]:
        """导入设计钢材数据"""
        return self.import_service.import_design_steels(file_path)
    
    def import_module_steels(self, file_path: str) -> Dict[str, Any]:
        """导入模块钢材数据"""
        return self.import_service.import_module_steels(file_path)
    
    def import_remainders(self, file_path: str) -> Dict[str, Any]:
        """导入余料数据"""
        return self.import_service.import_remainders(file_path)
    
    def _read_file_data(self, file_path: str) -> Dict[str, Any]:
        """读取文件数据（保持向后兼容）"""
        return self.import_service.read_file_data(file_path)
    
    def _read_csv_file(self, file_path: str) -> Dict[str, Any]:
        """读取CSV文件（保持向后兼容）"""
        return self.import_service.read_csv_file(file_path)
    
    def _read_excel_file(self, file_path: str) -> Dict[str, Any]:
        """读取Excel文件（保持向后兼容）"""
        return self.import_service.read_excel_file(file_path)
    
    def _read_json_file(self, file_path: str) -> Dict[str, Any]:
        """读取JSON文件（保持向后兼容）"""
        return self.import_service.read_json_file(file_path)
    
    # ========== 数据导出 ==========
    
    def export_optimization_result(self, result_data: Dict[str, Any], 
                                 format: str = 'excel') -> Dict[str, Any]:
        """导出优化结果"""
        return self.export_service.export_optimization_result(result_data, format)
    
    def export_steel_data(self, steel_data: List[Dict[str, Any]], 
                         data_type: str = 'design', format: str = 'excel') -> Dict[str, Any]:
        """导出钢材数据"""
        return self.export_service.export_steel_data(steel_data, data_type, format)
    
    def export_remainder_data(self, remainder_data: List[Dict[str, Any]], 
                            format: str = 'excel') -> Dict[str, Any]:
        """导出余料数据"""
        return self.export_service.export_remainder_data(remainder_data, format)
    
    def _export_to_excel(self, data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出到Excel文件（保持向后兼容）"""
        return self.export_service.export_to_excel(data, filename)
    
    def _export_to_csv(self, data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出到CSV文件（保持向后兼容）"""
        return self.export_service.export_to_csv(data, filename)
    
    def _export_to_json(self, data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出到JSON文件（保持向后兼容）"""
        return self.export_service.export_to_json(data, filename)
    
    def _flatten_dict_data(self, data: Dict[str, Any], prefix: str = '') -> Dict[str, Any]:
        """展平嵌套字典数据（保持向后兼容）"""
        return self.export_service.flatten_dict_data(data, prefix)
    
    # ========== 模板生成 ==========
    
    def generate_import_template(self, data_type: str, format: str = 'excel') -> Dict[str, Any]:
        """生成导入模板"""
        return self.template_generator.generate_import_template(data_type, format)
    
    # ========== 文件管理 ==========
    
    def list_files(self, file_type: str = None) -> Dict[str, Any]:
        """列出上传的文件"""
        return self.file_manager.list_files(file_type)
    
    def delete_file(self, filename: str) -> Dict[str, Any]:
        """删除文件"""
        return self.file_manager.delete_file(filename)
    
    def cleanup_old_files(self, days_old: int = 7) -> Dict[str, Any]:
        """清理旧文件"""
        return self.file_manager.cleanup_old_files(days_old)
    
    # ========== 数据验证 ==========
    
    def _validate_design_steel_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证设计钢材数据（保持向后兼容）"""
        return self.validation_service.validate_design_steel_data(data)
    
    def _validate_module_steel_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证模块钢材数据（保持向后兼容）"""
        return self.validation_service.validate_module_steel_data(data)
    
    def _validate_remainder_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证余料数据（保持向后兼容）"""
        return self.validation_service.validate_remainder_data(data)
    
    def get_service_statistics(self) -> Dict[str, Any]:
        """获取服务统计信息"""
        return self.file_manager.get_storage_statistics()