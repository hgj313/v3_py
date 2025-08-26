# -*- coding: utf-8 -*-
"""
格式处理器
专门处理不同格式的文件导出逻辑
"""

import json
import logging
from typing import Dict, Any, List
from io import BytesIO
import pandas as pd

logger = logging.getLogger(__name__)


class ExcelHandler:
    """Excel格式处理器"""
    
    def export_optimization_report(self, report_data: Dict[str, Any], filepath: str):
        """导出优化报告到Excel"""
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # 基本信息
            basic_df = pd.DataFrame([report_data['basic_info']])
            basic_df.to_excel(writer, sheet_name='基本信息', index=False)
            
            # 优化结果
            results_df = pd.DataFrame([report_data['optimization_results']])
            results_df.to_excel(writer, sheet_name='优化结果', index=False)
            
            # 切割方案
            if report_data['cutting_plans']:
                cutting_df = pd.DataFrame(report_data['cutting_plans'])
                cutting_df.to_excel(writer, sheet_name='切割方案', index=False)
            
            # 材料分配
            if report_data['material_allocations']:
                allocation_df = pd.DataFrame(report_data['material_allocations'])
                allocation_df.to_excel(writer, sheet_name='材料分配', index=False)
    
    def export_inventory_report(self, inventory_data: Dict[str, Any], filepath: str):
        """导出库存报告到Excel"""
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # 设计钢材
            if inventory_data['design_steels']:
                design_df = pd.DataFrame(inventory_data['design_steels'])
                design_df.to_excel(writer, sheet_name='设计钢材', index=False)
            
            # 模块钢材
            if inventory_data['module_steels']:
                module_df = pd.DataFrame(inventory_data['module_steels'])
                module_df.to_excel(writer, sheet_name='模块钢材', index=False)
            
            # 余料
            if inventory_data['remainders']:
                remainder_df = pd.DataFrame(inventory_data['remainders'])
                remainder_df.to_excel(writer, sheet_name='余料', index=False)
            
            # 统计信息
            stats_data = []
            for category, stats in inventory_data['statistics'].items():
                if isinstance(stats, dict):
                    for key, value in stats.items():
                        stats_data.append({
                            'category': category,
                            'metric': key,
                            'value': value
                        })
            
            if stats_data:
                stats_df = pd.DataFrame(stats_data)
                stats_df.to_excel(writer, sheet_name='统计信息', index=False)
    
    def export_statistics_report(self, stats_data: Dict[str, Any], filepath: str):
        """导出统计报告到Excel"""
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # 基本信息
            basic_df = pd.DataFrame([stats_data['basic_info']['report_period']])
            basic_df.to_excel(writer, sheet_name='报告信息', index=False)
            
            # 优化统计
            opt_stats = stats_data['optimization_statistics']
            opt_df = pd.DataFrame([
                {'metric': '总任务数', 'value': opt_stats['total_tasks']},
                {'metric': '完成任务数', 'value': opt_stats['completed_tasks']},
                {'metric': '成功率(%)', 'value': opt_stats['success_rate']},
                {'metric': '平均执行时间(秒)', 'value': opt_stats['average_execution_time_seconds']}
            ])
            opt_df.to_excel(writer, sheet_name='优化统计', index=False)
            
            # 库存统计
            inv_stats = stats_data['inventory_statistics']
            inv_data = []
            for category, stats in inv_stats.items():
                for metric, value in stats.items():
                    inv_data.append({
                        'category': category,
                        'metric': metric,
                        'value': value
                    })
            
            if inv_data:
                inv_df = pd.DataFrame(inv_data)
                inv_df.to_excel(writer, sheet_name='库存统计', index=False)
            
            # 成本效益统计
            cost_stats = stats_data['cost_benefit_statistics']
            cost_df = pd.DataFrame([cost_stats])
            cost_df.to_excel(writer, sheet_name='成本效益', index=False)
            
            # 利用率统计
            util_stats = stats_data['utilization_statistics']
            util_df = pd.DataFrame([util_stats])
            util_df.to_excel(writer, sheet_name='利用率统计', index=False)
            
            # 趋势分析
            trend_data = stats_data['trend_analysis']
            
            # 每日任务数
            if trend_data['daily_task_count']:
                daily_df = pd.DataFrame([
                    {'date': date, 'task_count': count}
                    for date, count in trend_data['daily_task_count'].items()
                ])
                daily_df.to_excel(writer, sheet_name='每日任务趋势', index=False)
            
            # 每周成本节约
            if trend_data['weekly_cost_savings']:
                weekly_df = pd.DataFrame([
                    {'week': week, 'cost_savings': savings}
                    for week, savings in trend_data['weekly_cost_savings'].items()
                ])
                weekly_df.to_excel(writer, sheet_name='每周成本节约', index=False)


class CSVHandler:
    """CSV格式处理器"""
    
    def export_optimization_report(self, report_data: Dict[str, Any], filepath: str):
        """导出优化报告到CSV"""
        # 将所有数据合并到一个DataFrame
        all_data = []
        
        # 基本信息
        for key, value in report_data['basic_info'].items():
            all_data.append({
                'section': '基本信息',
                'key': key,
                'value': str(value)
            })
        
        # 优化结果
        for key, value in report_data['optimization_results'].items():
            all_data.append({
                'section': '优化结果',
                'key': key,
                'value': str(value)
            })
        
        # 切割方案
        for i, plan in enumerate(report_data['cutting_plans']):
            for key, value in plan.items():
                all_data.append({
                    'section': f'切割方案_{i+1}',
                    'key': key,
                    'value': str(value)
                })
        
        # 材料分配
        for i, allocation in enumerate(report_data['material_allocations']):
            for key, value in allocation.items():
                all_data.append({
                    'section': f'材料分配_{i+1}',
                    'key': key,
                    'value': str(value)
                })
        
        df = pd.DataFrame(all_data)
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
    
    def export_inventory_report(self, inventory_data: Dict[str, Any], filepath: str):
        """导出库存报告到CSV"""
        all_data = []
        
        # 设计钢材
        for item in inventory_data['design_steels']:
            item_copy = item.copy()
            item_copy['type'] = '设计钢材'
            all_data.append(item_copy)
        
        # 模块钢材
        for item in inventory_data['module_steels']:
            item_copy = item.copy()
            item_copy['type'] = '模块钢材'
            all_data.append(item_copy)
        
        # 余料
        for item in inventory_data['remainders']:
            item_copy = item.copy()
            item_copy['type'] = '余料'
            all_data.append(item_copy)
        
        if all_data:
            df = pd.DataFrame(all_data)
            df.to_csv(filepath, index=False, encoding='utf-8-sig')
    
    def export_statistics_report(self, stats_data: Dict[str, Any], filepath: str):
        """导出统计报告到CSV"""
        all_data = []
        
        # 基本信息
        for key, value in stats_data['basic_info']['report_period'].items():
            all_data.append({
                'section': '报告信息',
                'metric': key,
                'value': str(value)
            })
        
        # 优化统计
        opt_stats = stats_data['optimization_statistics']
        for key, value in opt_stats.items():
            if not isinstance(value, dict):
                all_data.append({
                    'section': '优化统计',
                    'metric': key,
                    'value': str(value)
                })
        
        # 库存统计
        inv_stats = stats_data['inventory_statistics']
        for category, stats in inv_stats.items():
            for metric, value in stats.items():
                all_data.append({
                    'section': f'库存统计_{category}',
                    'metric': metric,
                    'value': str(value)
                })
        
        df = pd.DataFrame(all_data)
        df.to_csv(filepath, index=False, encoding='utf-8-sig')


class JSONHandler:
    """JSON格式处理器"""
    
    def export_data(self, data: Dict[str, Any], filepath: str):
        """导出数据到JSON"""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)


class PDFHandler:
    """PDF格式处理器"""
    
    def export_from_html(self, html_content: str, filepath: str):
        """从HTML内容导出PDF"""
        try:
            import pdfkit
            
            # 配置选项
            options = {
                'page-size': 'A4',
                'margin-top': '0.75in',
                'margin-right': '0.75in',
                'margin-bottom': '0.75in',
                'margin-left': '0.75in',
                'encoding': "UTF-8",
                'no-outline': None
            }
            
            # 生成PDF
            pdfkit.from_string(html_content, filepath, options=options)
            
        except ImportError:
            logger.warning("pdfkit未安装，无法生成PDF")
            raise Exception("PDF生成功能需要安装pdfkit库")
        except Exception as e:
            logger.error(f"PDF生成失败: {str(e)}")
            raise
