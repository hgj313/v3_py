# -*- coding: utf-8 -*-
"""
HTML报告生成器
专门处理HTML格式的报告生成
"""

import logging
from typing import Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)


class HTMLReportGenerator:
    """HTML报告生成器"""
    
    def __init__(self):
        """初始化HTML生成器"""
        self.base_style = self._get_base_style()
    
    def _get_base_style(self) -> str:
        """获取基础CSS样式"""
        return """
        <style>
            body {
                font-family: 'Microsoft YaHei', Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
                color: #333;
            }
            .container {
                max-width: 1200px;
                margin: 0 auto;
                background-color: white;
                padding: 30px;
                border-radius: 8px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            .header {
                text-align: center;
                border-bottom: 3px solid #007bff;
                padding-bottom: 20px;
                margin-bottom: 30px;
            }
            .header h1 {
                color: #007bff;
                margin: 0;
                font-size: 2.5em;
            }
            .header .subtitle {
                color: #666;
                margin-top: 10px;
                font-size: 1.1em;
            }
            .section {
                margin-bottom: 30px;
                padding: 20px;
                border: 1px solid #e0e0e0;
                border-radius: 5px;
                background-color: #fafafa;
            }
            .section h2 {
                color: #007bff;
                border-bottom: 2px solid #007bff;
                padding-bottom: 10px;
                margin-top: 0;
            }
            .section h3 {
                color: #495057;
                margin-top: 20px;
            }
            table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 15px;
                background-color: white;
            }
            th, td {
                border: 1px solid #ddd;
                padding: 12px;
                text-align: left;
            }
            th {
                background-color: #007bff;
                color: white;
                font-weight: bold;
            }
            tr:nth-child(even) {
                background-color: #f8f9fa;
            }
            tr:hover {
                background-color: #e3f2fd;
            }
            .info-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 15px;
                margin-top: 15px;
            }
            .info-item {
                background-color: white;
                padding: 15px;
                border-radius: 5px;
                border-left: 4px solid #007bff;
            }
            .info-item .label {
                font-weight: bold;
                color: #495057;
                margin-bottom: 5px;
            }
            .info-item .value {
                font-size: 1.1em;
                color: #007bff;
            }
            .highlight {
                background-color: #fff3cd;
                border: 1px solid #ffeaa7;
                padding: 10px;
                border-radius: 5px;
                margin: 10px 0;
            }
            .success {
                background-color: #d4edda;
                border: 1px solid #c3e6cb;
                color: #155724;
            }
            .warning {
                background-color: #fff3cd;
                border: 1px solid #ffeaa7;
                color: #856404;
            }
            .error {
                background-color: #f8d7da;
                border: 1px solid #f5c6cb;
                color: #721c24;
            }
            .footer {
                text-align: center;
                margin-top: 40px;
                padding-top: 20px;
                border-top: 1px solid #e0e0e0;
                color: #666;
                font-size: 0.9em;
            }
            .chart-placeholder {
                background-color: #f8f9fa;
                border: 2px dashed #dee2e6;
                padding: 40px;
                text-align: center;
                color: #6c757d;
                margin: 20px 0;
                border-radius: 5px;
            }
        </style>
        """
    
    def generate_optimization_report(self, report_data: Dict[str, Any]) -> str:
        """生成优化报告HTML"""
        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>钢材优化报告</title>
            {self.base_style}
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>钢材优化报告</h1>
                    <div class="subtitle">Steel Optimization Report</div>
                    <div class="subtitle">生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
                </div>
                
                {self._generate_basic_info_section(report_data['basic_info'])}
                {self._generate_optimization_results_section(report_data['optimization_results'])}
                {self._generate_cutting_plans_section(report_data['cutting_plans'])}
                {self._generate_material_allocations_section(report_data['material_allocations'])}
                
                <div class="footer">
                    <p>此报告由钢材优化系统自动生成</p>
                    <p>Generated by Steel Optimization System</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return html_content
    
    def generate_inventory_report(self, inventory_data: Dict[str, Any]) -> str:
        """生成库存报告HTML"""
        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>库存报告</title>
            {self.base_style}
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>库存报告</h1>
                    <div class="subtitle">Inventory Report</div>
                    <div class="subtitle">生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
                </div>
                
                {self._generate_inventory_statistics_section(inventory_data['statistics'])}
                {self._generate_design_steels_section(inventory_data['design_steels'])}
                {self._generate_module_steels_section(inventory_data['module_steels'])}
                {self._generate_remainders_section(inventory_data['remainders'])}
                
                <div class="footer">
                    <p>此报告由钢材优化系统自动生成</p>
                    <p>Generated by Steel Optimization System</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return html_content
    
    def generate_statistics_report(self, stats_data: Dict[str, Any]) -> str:
        """生成统计报告HTML"""
        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>统计报告</title>
            {self.base_style}
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>统计报告</h1>
                    <div class="subtitle">Statistics Report</div>
                    <div class="subtitle">报告期间: {stats_data['basic_info']['report_period']['start_date']} 至 {stats_data['basic_info']['report_period']['end_date']}</div>
                </div>
                
                {self._generate_optimization_statistics_section(stats_data['optimization_statistics'])}
                {self._generate_inventory_stats_section(stats_data['inventory_statistics'])}
                {self._generate_cost_benefit_section(stats_data['cost_benefit_statistics'])}
                {self._generate_utilization_section(stats_data['utilization_statistics'])}
                {self._generate_trend_analysis_section(stats_data['trend_analysis'])}
                
                <div class="footer">
                    <p>此报告由钢材优化系统自动生成</p>
                    <p>Generated by Steel Optimization System</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return html_content
    
    def _generate_basic_info_section(self, basic_info: Dict[str, Any]) -> str:
        """生成基本信息部分"""
        info_items = ""
        for key, value in basic_info.items():
            info_items += f"""
            <div class="info-item">
                <div class="label">{key}</div>
                <div class="value">{value}</div>
            </div>
            """
        
        return f"""
        <div class="section">
            <h2>基本信息</h2>
            <div class="info-grid">
                {info_items}
            </div>
        </div>
        """
    
    def _generate_optimization_results_section(self, results: Dict[str, Any]) -> str:
        """生成优化结果部分"""
        info_items = ""
        for key, value in results.items():
            css_class = "success" if "成功" in str(value) or "完成" in str(value) else ""
            info_items += f"""
            <div class="info-item {css_class}">
                <div class="label">{key}</div>
                <div class="value">{value}</div>
            </div>
            """
        
        return f"""
        <div class="section">
            <h2>优化结果</h2>
            <div class="info-grid">
                {info_items}
            </div>
        </div>
        """
    
    def _generate_cutting_plans_section(self, cutting_plans: List[Dict[str, Any]]) -> str:
        """生成切割方案部分"""
        if not cutting_plans:
            return ""
        
        table_rows = ""
        for i, plan in enumerate(cutting_plans):
            table_rows += "<tr>"
            table_rows += f"<td>{i + 1}</td>"
            for key, value in plan.items():
                table_rows += f"<td>{value}</td>"
            table_rows += "</tr>"
        
        # 获取表头
        headers = "<th>序号</th>"
        if cutting_plans:
            for key in cutting_plans[0].keys():
                headers += f"<th>{key}</th>"
        
        return f"""
        <div class="section">
            <h2>切割方案</h2>
            <table>
                <thead>
                    <tr>{headers}</tr>
                </thead>
                <tbody>
                    {table_rows}
                </tbody>
            </table>
        </div>
        """
    
    def _generate_material_allocations_section(self, allocations: List[Dict[str, Any]]) -> str:
        """生成材料分配部分"""
        if not allocations:
            return ""
        
        table_rows = ""
        for i, allocation in enumerate(allocations):
            table_rows += "<tr>"
            table_rows += f"<td>{i + 1}</td>"
            for key, value in allocation.items():
                table_rows += f"<td>{value}</td>"
            table_rows += "</tr>"
        
        # 获取表头
        headers = "<th>序号</th>"
        if allocations:
            for key in allocations[0].keys():
                headers += f"<th>{key}</th>"
        
        return f"""
        <div class="section">
            <h2>材料分配</h2>
            <table>
                <thead>
                    <tr>{headers}</tr>
                </thead>
                <tbody>
                    {table_rows}
                </tbody>
            </table>
        </div>
        """
    
    def _generate_inventory_statistics_section(self, statistics: Dict[str, Any]) -> str:
        """生成库存统计部分"""
        info_items = ""
        for category, stats in statistics.items():
            if isinstance(stats, dict):
                for key, value in stats.items():
                    info_items += f"""
                    <div class="info-item">
                        <div class="label">{category} - {key}</div>
                        <div class="value">{value}</div>
                    </div>
                    """
        
        return f"""
        <div class="section">
            <h2>库存统计</h2>
            <div class="info-grid">
                {info_items}
            </div>
        </div>
        """
    
    def _generate_design_steels_section(self, design_steels: List[Dict[str, Any]]) -> str:
        """生成设计钢材部分"""
        return self._generate_table_section("设计钢材", design_steels)
    
    def _generate_module_steels_section(self, module_steels: List[Dict[str, Any]]) -> str:
        """生成模块钢材部分"""
        return self._generate_table_section("模块钢材", module_steels)
    
    def _generate_remainders_section(self, remainders: List[Dict[str, Any]]) -> str:
        """生成余料部分"""
        return self._generate_table_section("余料", remainders)
    
    def _generate_table_section(self, title: str, data: List[Dict[str, Any]]) -> str:
        """生成表格部分"""
        if not data:
            return f"""
            <div class="section">
                <h2>{title}</h2>
                <p class="highlight">暂无数据</p>
            </div>
            """
        
        # 获取表头
        headers = ""
        if data:
            for key in data[0].keys():
                headers += f"<th>{key}</th>"
        
        # 生成表格行
        table_rows = ""
        for item in data:
            table_rows += "<tr>"
            for value in item.values():
                table_rows += f"<td>{value}</td>"
            table_rows += "</tr>"
        
        return f"""
        <div class="section">
            <h2>{title}</h2>
            <table>
                <thead>
                    <tr>{headers}</tr>
                </thead>
                <tbody>
                    {table_rows}
                </tbody>
            </table>
        </div>
        """
    
    def _generate_optimization_statistics_section(self, opt_stats: Dict[str, Any]) -> str:
        """生成优化统计部分"""
        info_items = ""
        for key, value in opt_stats.items():
            if not isinstance(value, dict):
                css_class = "success" if key == "success_rate" and float(str(value).replace('%', '')) > 80 else ""
                info_items += f"""
                <div class="info-item {css_class}">
                    <div class="label">{key}</div>
                    <div class="value">{value}</div>
                </div>
                """
        
        return f"""
        <div class="section">
            <h2>优化统计</h2>
            <div class="info-grid">
                {info_items}
            </div>
        </div>
        """
    
    def _generate_inventory_stats_section(self, inv_stats: Dict[str, Any]) -> str:
        """生成库存统计部分"""
        return self._generate_inventory_statistics_section(inv_stats)
    
    def _generate_cost_benefit_section(self, cost_stats: Dict[str, Any]) -> str:
        """生成成本效益部分"""
        info_items = ""
        for key, value in cost_stats.items():
            css_class = "success" if "节约" in key or "savings" in key.lower() else ""
            info_items += f"""
            <div class="info-item {css_class}">
                <div class="label">{key}</div>
                <div class="value">{value}</div>
            </div>
            """
        
        return f"""
        <div class="section">
            <h2>成本效益分析</h2>
            <div class="info-grid">
                {info_items}
            </div>
        </div>
        """
    
    def _generate_utilization_section(self, util_stats: Dict[str, Any]) -> str:
        """生成利用率部分"""
        info_items = ""
        for key, value in util_stats.items():
            css_class = "success" if isinstance(value, (int, float)) and value > 0.8 else ""
            info_items += f"""
            <div class="info-item {css_class}">
                <div class="label">{key}</div>
                <div class="value">{value}</div>
            </div>
            """
        
        return f"""
        <div class="section">
            <h2>材料利用率统计</h2>
            <div class="info-grid">
                {info_items}
            </div>
        </div>
        """
    
    def _generate_trend_analysis_section(self, trend_data: Dict[str, Any]) -> str:
        """生成趋势分析部分"""
        sections = ""
        
        # 每日任务数趋势
        if trend_data.get('daily_task_count'):
            daily_chart = self._generate_chart_placeholder("每日任务数趋势图")
            sections += f"""
            <h3>每日任务数趋势</h3>
            {daily_chart}
            """
        
        # 每周成本节约趋势
        if trend_data.get('weekly_cost_savings'):
            weekly_chart = self._generate_chart_placeholder("每周成本节约趋势图")
            sections += f"""
            <h3>每周成本节约趋势</h3>
            {weekly_chart}
            """
        
        return f"""
        <div class="section">
            <h2>趋势分析</h2>
            {sections}
        </div>
        """
    
    def _generate_chart_placeholder(self, title: str) -> str:
        """生成图表占位符"""
        return f"""
        <div class="chart-placeholder">
            <h4>{title}</h4>
            <p>图表数据可通过JavaScript图表库（如Chart.js）进行可视化</p>
        </div>
        """
