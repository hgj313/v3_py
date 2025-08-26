# -*- coding: utf-8 -*-
"""
库存导出服务
专门处理库存数据的导出功能
"""

import os
import logging
from typing import Dict, List, Any
from datetime import datetime
from sqlalchemy import func

from app.models.steel import DesignSteel, ModuleSteel
from app.models.remainder import Remainder
from .format_handlers import ExcelHandler, CSVHandler, JSONHandler

logger = logging.getLogger(__name__)


class InventoryExportService:
    """库存导出服务"""
    
    def __init__(self, export_folder: str):
        self.export_folder = export_folder
        self.excel_handler = ExcelHandler()
        self.csv_handler = CSVHandler()
        self.json_handler = JSONHandler()
    
    def export_report(self, format: str = 'excel') -> Dict[str, Any]:
        """导出库存报告"""
        try:
            # 准备库存数据
            inventory_data = self._prepare_inventory_data()
            
            # 生成文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"inventory_report_{timestamp}"
            
            # 根据格式导出
            if format.lower() == 'excel':
                return self._export_excel(inventory_data, filename)
            elif format.lower() == 'csv':
                return self._export_csv(inventory_data, filename)
            elif format.lower() == 'json':
                return self._export_json(inventory_data, filename)
            else:
                return {
                    'success': False,
                    'error': f"不支持的导出格式: {format}"
                }
                
        except Exception as e:
            logger.error(f"导出库存报告失败: {str(e)}")
            return {
                'success': False,
                'error': f"导出失败: {str(e)}"
            }
    
    def _prepare_inventory_data(self) -> Dict[str, Any]:
        """准备库存数据"""
        # 设计钢材数据
        design_steels = []
        for steel in DesignSteel.query.all():
            design_steels.append({
                'id': steel.id,
                'specification': steel.specification,
                'cross_section': steel.cross_section,
                'length': steel.length,
                'quantity': steel.quantity,
                'material_grade': steel.material_grade,
                'quality_grade': steel.quality_grade,
                'weight': steel.weight,
                'unit_price': steel.unit_price,
                'total_cost': steel.weight * steel.unit_price if steel.weight and steel.unit_price else 0,
                'created_at': steel.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        # 模块钢材数据
        module_steels = []
        for steel in ModuleSteel.query.all():
            module_steels.append({
                'id': steel.id,
                'specification': steel.specification,
                'cross_section': steel.cross_section,
                'length': steel.length,
                'quantity': steel.quantity,
                'available_quantity': steel.available_quantity,
                'reserved_quantity': steel.reserved_quantity,
                'location': steel.location,
                'supplier': steel.supplier,
                'purchase_date': steel.purchase_date.strftime('%Y-%m-%d') if steel.purchase_date else None,
                'unit_price': steel.unit_price,
                'created_at': steel.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        # 余料数据
        remainders = []
        for remainder in Remainder.query.all():
            remainders.append({
                'id': remainder.id,
                'specification': remainder.specification,
                'cross_section': remainder.cross_section,
                'length': remainder.length,
                'quantity': remainder.quantity,
                'source_type': remainder.source_type,
                'source_id': remainder.source_id,
                'status': remainder.status,
                'quality_condition': remainder.quality_condition,
                'estimated_value': remainder.estimated_value,
                'created_at': remainder.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        # 统计信息
        statistics = self._calculate_inventory_statistics(design_steels, module_steels, remainders)
        
        return {
            'design_steels': design_steels,
            'module_steels': module_steels,
            'remainders': remainders,
            'statistics': statistics,
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def _calculate_inventory_statistics(self, design_steels: List[Dict], 
                                      module_steels: List[Dict], 
                                      remainders: List[Dict]) -> Dict[str, Any]:
        """计算库存统计信息"""
        # 设计钢材统计
        design_stats = {
            'total_count': len(design_steels),
            'total_quantity': sum(item['quantity'] for item in design_steels),
            'total_weight': sum(item['weight'] or 0 for item in design_steels),
            'total_cost': sum(item['total_cost'] for item in design_steels)
        }
        
        # 模块钢材统计
        module_stats = {
            'total_count': len(module_steels),
            'total_quantity': sum(item['quantity'] for item in module_steels),
            'available_quantity': sum(item['available_quantity'] for item in module_steels),
            'reserved_quantity': sum(item['reserved_quantity'] for item in module_steels)
        }
        
        # 余料统计
        remainder_stats = {
            'total_count': len(remainders),
            'total_quantity': sum(item['quantity'] for item in remainders),
            'total_estimated_value': sum(item['estimated_value'] or 0 for item in remainders),
            'by_status': {},
            'by_quality': {}
        }
        
        # 按状态统计余料
        for remainder in remainders:
            status = remainder['status']
            if status not in remainder_stats['by_status']:
                remainder_stats['by_status'][status] = 0
            remainder_stats['by_status'][status] += remainder['quantity']
        
        # 按质量等级统计余料
        for remainder in remainders:
            quality = remainder['quality_condition']
            if quality not in remainder_stats['by_quality']:
                remainder_stats['by_quality'][quality] = 0
            remainder_stats['by_quality'][quality] += remainder['quantity']
        
        return {
            'design_steels': design_stats,
            'module_steels': module_stats,
            'remainders': remainder_stats,
            'summary': {
                'total_items': design_stats['total_count'] + module_stats['total_count'] + remainder_stats['total_count'],
                'total_value': design_stats['total_cost'] + remainder_stats['total_estimated_value']
            }
        }
    
    def _export_excel(self, inventory_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出Excel格式"""
        try:
            filepath = os.path.join(self.export_folder, f"{filename}.xlsx")
            
            # 使用Excel处理器导出
            self.excel_handler.export_inventory_report(inventory_data, filepath)
            
            return {
                'success': True,
                'filename': f"{filename}.xlsx",
                'filepath': filepath,
                'format': 'excel'
            }
            
        except Exception as e:
            logger.error(f"导出Excel失败: {str(e)}")
            return {
                'success': False,
                'error': f"导出Excel失败: {str(e)}"
            }
    
    def _export_csv(self, inventory_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出CSV格式"""
        try:
            filepath = os.path.join(self.export_folder, f"{filename}.csv")
            
            # 使用CSV处理器导出
            self.csv_handler.export_inventory_report(inventory_data, filepath)
            
            return {
                'success': True,
                'filename': f"{filename}.csv",
                'filepath': filepath,
                'format': 'csv'
            }
            
        except Exception as e:
            logger.error(f"导出CSV失败: {str(e)}")
            return {
                'success': False,
                'error': f"导出CSV失败: {str(e)}"
            }
    
    def _export_json(self, inventory_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出JSON格式"""
        try:
            filepath = os.path.join(self.export_folder, f"{filename}.json")
            
            # 使用JSON处理器导出
            self.json_handler.export_data(inventory_data, filepath)
            
            return {
                'success': True,
                'filename': f"{filename}.json",
                'filepath': filepath,
                'format': 'json'
            }
            
        except Exception as e:
            logger.error(f"导出JSON失败: {str(e)}")
            return {
                'success': False,
                'error': f"导出JSON失败: {str(e)}"
            }
