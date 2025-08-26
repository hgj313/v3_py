# -*- coding: utf-8 -*-
"""
统计导出服务
专门处理统计数据的导出功能
"""

import os
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy import func, and_

from app.models.steel import DesignSteel, ModuleSteel
from app.models.remainder import Remainder
from app.models.optimization import OptimizationTask, OptimizationResult
from .format_handlers import ExcelHandler, CSVHandler, JSONHandler

logger = logging.getLogger(__name__)


class StatisticsExportService:
    """统计导出服务"""
    
    def __init__(self, export_folder: str):
        self.export_folder = export_folder
        self.excel_handler = ExcelHandler()
        self.csv_handler = CSVHandler()
        self.json_handler = JSONHandler()
    
    def export_report(self, start_date: datetime = None, 
                     end_date: datetime = None, format: str = 'excel') -> Dict[str, Any]:
        """导出统计报告"""
        try:
            # 设置默认日期范围（最近30天）
            if not end_date:
                end_date = datetime.now()
            if not start_date:
                start_date = end_date - timedelta(days=30)
            
            # 准备统计数据
            stats_data = self._prepare_statistics_data(start_date, end_date)
            
            # 生成文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            date_range = f"{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}"
            filename = f"statistics_report_{date_range}_{timestamp}"
            
            # 根据格式导出
            if format.lower() == 'excel':
                return self._export_excel(stats_data, filename)
            elif format.lower() == 'csv':
                return self._export_csv(stats_data, filename)
            elif format.lower() == 'json':
                return self._export_json(stats_data, filename)
            else:
                return {
                    'success': False,
                    'error': f"不支持的导出格式: {format}"
                }
                
        except Exception as e:
            logger.error(f"导出统计报告失败: {str(e)}")
            return {
                'success': False,
                'error': f"导出失败: {str(e)}"
            }
    
    def _prepare_statistics_data(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """准备统计数据"""
        # 基本信息
        basic_info = {
            'report_period': {
                'start_date': start_date.strftime('%Y-%m-%d'),
                'end_date': end_date.strftime('%Y-%m-%d'),
                'duration_days': (end_date - start_date).days
            },
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        # 优化任务统计
        optimization_stats = self._get_optimization_statistics(start_date, end_date)
        
        # 库存统计
        inventory_stats = self._get_inventory_statistics(start_date, end_date)
        
        # 成本效益统计
        cost_benefit_stats = self._get_cost_benefit_statistics(start_date, end_date)
        
        # 材料利用率统计
        utilization_stats = self._get_utilization_statistics(start_date, end_date)
        
        # 趋势分析
        trend_analysis = self._get_trend_analysis(start_date, end_date)
        
        return {
            'basic_info': basic_info,
            'optimization_statistics': optimization_stats,
            'inventory_statistics': inventory_stats,
            'cost_benefit_statistics': cost_benefit_stats,
            'utilization_statistics': utilization_stats,
            'trend_analysis': trend_analysis
        }
    
    def _get_optimization_statistics(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """获取优化任务统计"""
        # 查询时间范围内的优化任务
        tasks = OptimizationTask.query.filter(
            and_(
                OptimizationTask.created_at >= start_date,
                OptimizationTask.created_at <= end_date
            )
        ).all()
        
        # 按状态统计
        status_stats = {}
        for task in tasks:
            status = task.status
            if status not in status_stats:
                status_stats[status] = 0
            status_stats[status] += 1
        
        # 按类型统计
        type_stats = {}
        for task in tasks:
            task_type = task.task_type
            if task_type not in type_stats:
                type_stats[task_type] = 0
            type_stats[task_type] += 1
        
        # 完成任务的平均执行时间
        completed_tasks = [t for t in tasks if t.status == 'completed' and t.started_at and t.completed_at]
        avg_execution_time = None
        if completed_tasks:
            total_time = sum((t.completed_at - t.started_at).total_seconds() for t in completed_tasks)
            avg_execution_time = total_time / len(completed_tasks)
        
        return {
            'total_tasks': len(tasks),
            'by_status': status_stats,
            'by_type': type_stats,
            'completed_tasks': len(completed_tasks),
            'success_rate': len(completed_tasks) / len(tasks) * 100 if tasks else 0,
            'average_execution_time_seconds': avg_execution_time
        }
    
    def _get_inventory_statistics(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """获取库存统计"""
        # 设计钢材统计
        design_steels = DesignSteel.query.filter(
            and_(
                DesignSteel.created_at >= start_date,
                DesignSteel.created_at <= end_date
            )
        ).all()
        
        # 模块钢材统计
        module_steels = ModuleSteel.query.filter(
            and_(
                ModuleSteel.created_at >= start_date,
                ModuleSteel.created_at <= end_date
            )
        ).all()
        
        # 余料统计
        remainders = Remainder.query.filter(
            and_(
                Remainder.created_at >= start_date,
                Remainder.created_at <= end_date
            )
        ).all()
        
        return {
            'design_steels': {
                'count': len(design_steels),
                'total_quantity': sum(s.quantity for s in design_steels),
                'total_weight': sum(s.weight or 0 for s in design_steels)
            },
            'module_steels': {
                'count': len(module_steels),
                'total_quantity': sum(s.quantity for s in module_steels),
                'available_quantity': sum(s.available_quantity for s in module_steels)
            },
            'remainders': {
                'count': len(remainders),
                'total_quantity': sum(r.quantity for r in remainders),
                'total_estimated_value': sum(r.estimated_value or 0 for r in remainders)
            }
        }
    
    def _get_cost_benefit_statistics(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """获取成本效益统计"""
        # 查询完成的优化结果
        results = OptimizationResult.query.join(OptimizationTask).filter(
            and_(
                OptimizationTask.completed_at >= start_date,
                OptimizationTask.completed_at <= end_date,
                OptimizationTask.status == 'completed'
            )
        ).all()
        
        if not results:
            return {
                'total_cost_savings': 0,
                'average_cost_savings': 0,
                'total_material_cost': 0,
                'total_processing_cost': 0,
                'total_waste_cost': 0
            }
        
        total_cost_savings = sum(r.cost_savings or 0 for r in results)
        total_material_cost = sum(r.material_cost or 0 for r in results)
        total_processing_cost = sum(r.processing_cost or 0 for r in results)
        total_waste_cost = sum(r.waste_cost or 0 for r in results)
        
        return {
            'total_cost_savings': total_cost_savings,
            'average_cost_savings': total_cost_savings / len(results),
            'total_material_cost': total_material_cost,
            'total_processing_cost': total_processing_cost,
            'total_waste_cost': total_waste_cost,
            'optimization_count': len(results)
        }
    
    def _get_utilization_statistics(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """获取材料利用率统计"""
        # 查询完成的优化结果
        results = OptimizationResult.query.join(OptimizationTask).filter(
            and_(
                OptimizationTask.completed_at >= start_date,
                OptimizationTask.completed_at <= end_date,
                OptimizationTask.status == 'completed'
            )
        ).all()
        
        if not results:
            return {
                'average_utilization': 0,
                'max_utilization': 0,
                'min_utilization': 0,
                'utilization_distribution': {}
            }
        
        utilizations = [r.material_utilization for r in results if r.material_utilization is not None]
        
        if not utilizations:
            return {
                'average_utilization': 0,
                'max_utilization': 0,
                'min_utilization': 0,
                'utilization_distribution': {}
            }
        
        # 利用率分布统计
        distribution = {
            '90-100%': 0,
            '80-90%': 0,
            '70-80%': 0,
            '60-70%': 0,
            '<60%': 0
        }
        
        for util in utilizations:
            if util >= 90:
                distribution['90-100%'] += 1
            elif util >= 80:
                distribution['80-90%'] += 1
            elif util >= 70:
                distribution['70-80%'] += 1
            elif util >= 60:
                distribution['60-70%'] += 1
            else:
                distribution['<60%'] += 1
        
        return {
            'average_utilization': sum(utilizations) / len(utilizations),
            'max_utilization': max(utilizations),
            'min_utilization': min(utilizations),
            'utilization_distribution': distribution
        }
    
    def _get_trend_analysis(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """获取趋势分析"""
        # 按天统计优化任务数量
        daily_tasks = {}
        current_date = start_date
        while current_date <= end_date:
            date_str = current_date.strftime('%Y-%m-%d')
            task_count = OptimizationTask.query.filter(
                func.date(OptimizationTask.created_at) == current_date.date()
            ).count()
            daily_tasks[date_str] = task_count
            current_date += timedelta(days=1)
        
        # 按周统计成本节约
        weekly_savings = {}
        current_week = start_date
        while current_week <= end_date:
            week_end = min(current_week + timedelta(days=6), end_date)
            week_str = f"{current_week.strftime('%Y-%m-%d')} - {week_end.strftime('%Y-%m-%d')}"
            
            savings = OptimizationResult.query.join(OptimizationTask).filter(
                and_(
                    OptimizationTask.completed_at >= current_week,
                    OptimizationTask.completed_at <= week_end,
                    OptimizationTask.status == 'completed'
                )
            ).with_entities(func.sum(OptimizationResult.cost_savings)).scalar() or 0
            
            weekly_savings[week_str] = savings
            current_week += timedelta(days=7)
        
        return {
            'daily_task_count': daily_tasks,
            'weekly_cost_savings': weekly_savings
        }
    
    def _export_excel(self, stats_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出Excel格式"""
        try:
            filepath = os.path.join(self.export_folder, f"{filename}.xlsx")
            
            # 使用Excel处理器导出
            self.excel_handler.export_statistics_report(stats_data, filepath)
            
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
    
    def _export_csv(self, stats_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出CSV格式"""
        try:
            filepath = os.path.join(self.export_folder, f"{filename}.csv")
            
            # 使用CSV处理器导出
            self.csv_handler.export_statistics_report(stats_data, filepath)
            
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
    
    def _export_json(self, stats_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出JSON格式"""
        try:
            filepath = os.path.join(self.export_folder, f"{filename}.json")
            
            # 使用JSON处理器导出
            self.json_handler.export_data(stats_data, filepath)
            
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
