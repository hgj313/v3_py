# -*- coding: utf-8 -*-
"""
优化结果导出服务
专门处理优化任务和结果的导出功能
"""

import os
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

from app.models.optimization import OptimizationTask, OptimizationResult
from .format_handlers import ExcelHandler, CSVHandler, JSONHandler, PDFHandler
from .html_generator import HTMLReportGenerator

logger = logging.getLogger(__name__)


class OptimizationExportService:
    """优化结果导出服务"""
    
    def __init__(self, export_folder: str):
        self.export_folder = export_folder
        self.excel_handler = ExcelHandler()
        self.csv_handler = CSVHandler()
        self.json_handler = JSONHandler()
        self.pdf_handler = PDFHandler()
        self.html_generator = HTMLReportGenerator()
    
    def export_report(self, task_id: int, format: str = 'excel') -> Dict[str, Any]:
        """导出优化报告"""
        try:
            # 获取优化任务和结果
            task = OptimizationTask.query.get(task_id)
            if not task:
                return {
                    'success': False,
                    'error': f"优化任务 {task_id} 不存在"
                }
            
            result = OptimizationResult.query.filter_by(task_id=task_id).first()
            if not result:
                return {
                    'success': False,
                    'error': f"优化任务 {task_id} 没有结果数据"
                }
            
            # 准备报告数据
            report_data = self._prepare_report_data(task, result)
            
            # 生成文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"optimization_report_{task_id}_{timestamp}"
            
            # 根据格式导出
            if format.lower() == 'excel':
                return self._export_excel(report_data, filename)
            elif format.lower() == 'csv':
                return self._export_csv(report_data, filename)
            elif format.lower() == 'json':
                return self._export_json(report_data, filename)
            elif format.lower() == 'pdf':
                return self._export_pdf(report_data, filename)
            else:
                return {
                    'success': False,
                    'error': f"不支持的导出格式: {format}"
                }
                
        except Exception as e:
            logger.error(f"导出优化报告失败: {str(e)}")
            return {
                'success': False,
                'error': f"导出失败: {str(e)}"
            }
    
    def _prepare_report_data(self, task: OptimizationTask, result: OptimizationResult) -> Dict[str, Any]:
        """准备报告数据"""
        # 基本信息
        basic_info = {
            'task_id': task.id,
            'task_name': task.name,
            'task_type': task.task_type,
            'status': task.status,
            'created_at': task.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'started_at': task.started_at.strftime('%Y-%m-%d %H:%M:%S') if task.started_at else None,
            'completed_at': task.completed_at.strftime('%Y-%m-%d %H:%M:%S') if task.completed_at else None,
            'duration': str(task.completed_at - task.started_at) if task.completed_at and task.started_at else None
        }
        
        # 优化结果
        optimization_results = {
            'total_cost': result.total_cost,
            'material_cost': result.material_cost,
            'processing_cost': result.processing_cost,
            'waste_cost': result.waste_cost,
            'total_weight': result.total_weight,
            'material_utilization': result.material_utilization,
            'cost_savings': result.cost_savings,
            'optimization_score': result.optimization_score
        }
        
        # 切割方案
        cutting_plans = []
        if result.cutting_plans:
            for plan in result.cutting_plans:
                cutting_plans.append({
                    'remainder_id': plan.get('remainder_id'),
                    'remainder_spec': plan.get('remainder_spec'),
                    'cuts': plan.get('cuts', []),
                    'utilization': plan.get('utilization'),
                    'waste_length': plan.get('waste_length')
                })
        
        # 材料分配
        material_allocations = []
        if result.material_allocations:
            for allocation in result.material_allocations:
                material_allocations.append({
                    'design_steel_id': allocation.get('design_steel_id'),
                    'design_steel_spec': allocation.get('design_steel_spec'),
                    'allocated_quantity': allocation.get('allocated_quantity'),
                    'source_type': allocation.get('source_type'),
                    'source_details': allocation.get('source_details')
                })
        
        return {
            'basic_info': basic_info,
            'optimization_results': optimization_results,
            'cutting_plans': cutting_plans,
            'material_allocations': material_allocations,
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def _export_excel(self, report_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出Excel格式"""
        try:
            filepath = os.path.join(self.export_folder, f"{filename}.xlsx")
            
            # 使用Excel处理器导出
            self.excel_handler.export_optimization_report(report_data, filepath)
            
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
    
    def _export_csv(self, report_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出CSV格式"""
        try:
            filepath = os.path.join(self.export_folder, f"{filename}.csv")
            
            # 使用CSV处理器导出
            self.csv_handler.export_optimization_report(report_data, filepath)
            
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
    
    def _export_json(self, report_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出JSON格式"""
        try:
            filepath = os.path.join(self.export_folder, f"{filename}.json")
            
            # 使用JSON处理器导出
            self.json_handler.export_data(report_data, filepath)
            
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
    
    def _export_pdf(self, report_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出PDF格式"""
        try:
            filepath = os.path.join(self.export_folder, f"{filename}.pdf")
            
            # 生成HTML报告
            html_content = self.html_generator.generate_optimization_html(report_data)
            
            # 使用PDF处理器导出
            self.pdf_handler.export_from_html(html_content, filepath)
            
            return {
                'success': True,
                'filename': f"{filename}.pdf",
                'filepath': filepath,
                'format': 'pdf'
            }
            
        except Exception as e:
            logger.error(f"导出PDF失败: {str(e)}")
            return {
                'success': False,
                'error': f"导出PDF失败: {str(e)}"
            }