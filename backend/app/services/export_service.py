# -*- coding: utf-8 -*-
"""
导出服务
提供各种格式的数据导出和报告生成功能
重构后的模块化版本，使用专门的子服务处理不同类型的导出
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

# 导入重构后的子模块
from .export.optimization_export import OptimizationExportService
from .export.inventory_export import InventoryExportService
from .export.statistics_export import StatisticsExportService
from .export.file_manager import ExportFileManager
from .export.format_handlers import ExcelHandler, CSVHandler, JSONHandler, PDFHandler
from .export.html_generator import HTMLReportGenerator

logger = logging.getLogger(__name__)


class ExportService:
    """导出服务类 - 重构后的版本"""
    
    def __init__(self, export_folder: str = None):
        """初始化导出服务"""
        # 初始化文件管理器
        self.file_manager = ExportFileManager(export_folder)
        
        # 初始化格式处理器
        self.excel_handler = ExcelHandler()
        self.csv_handler = CSVHandler()
        self.json_handler = JSONHandler()
        self.pdf_handler = PDFHandler()
        self.html_generator = HTMLReportGenerator()
        
        # 初始化专门的导出服务
        self.optimization_export = OptimizationExportService(
            self.file_manager.export_dir
        )
        
        self.inventory_export = InventoryExportService(
            self.file_manager.export_dir
        )
        
        self.statistics_export = StatisticsExportService(
            self.file_manager.export_dir
        )
        
        # 保持向后兼容性
        self.export_folder = self.file_manager.export_dir
        
        logger.info("导出服务已初始化（模块化版本）")
    
    # ========== 优化结果导出 ==========
    
    def export_optimization_report(self, task_id: int, format: str = 'excel') -> Dict[str, Any]:
        """导出优化报告 - 委托给专门的优化导出服务"""
        return self.optimization_export.export_optimization_report(task_id, format)
    
    def _prepare_optimization_report_data(self, task, result) -> Dict[str, Any]:
        """准备优化报告数据 - 委托给专门的优化导出服务"""
        return self.optimization_export._prepare_optimization_report_data(task, result)
        
        # 解决方案详情
        solutions = result.solutions if result.solutions else []
        
        # 设计钢材列表
        design_steels = task.design_steels if task.design_steels else []
        
        # 模块钢材使用情况
        module_steels_usage = []
        for solution in solutions:
            if 'module_steel' in solution:
                module_steel = solution['module_steel']
                usage_info = {
                    'specification': module_steel.get('specification'),
                    'cross_section': module_steel.get('cross_section'),
                    'length': module_steel.get('length'),
                    'used_length': solution.get('used_length', 0),
                    'waste_length': solution.get('waste_length', 0),
                    'utilization_rate': solution.get('utilization_rate', 0),
                    'cost': solution.get('cost', 0)
                }
                module_steels_usage.append(usage_info)
        
        # 约束条件
        constraints_info = {}
        if task.constraints_id:
            constraints = OptimizationConstraints.query.get(task.constraints_id)
            if constraints:
                constraints_info = constraints.to_dict()
        
        # 性能指标
        performance_metrics = {
            'algorithm_efficiency': result.material_utilization,
            'cost_efficiency': (result.material_cost / max(1, result.total_cost)) * 100,
            'waste_efficiency': 100 - result.waste_rate,
            'solution_quality': result.solution_count / max(1, len(design_steels)) * 100
        }
        
        return {
            'basic_info': basic_info,
            'result_summary': result_summary,
            'solutions': solutions,
            'design_steels': design_steels,
            'module_steels_usage': module_steels_usage,
            'constraints': constraints_info,
            'performance_metrics': performance_metrics,
            'export_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def _export_optimization_excel(self, report_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出优化报告到Excel"""
        try:
            file_path = os.path.join(self.export_folder, filename)
            
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                # 基本信息表
                basic_df = pd.DataFrame([report_data['basic_info']])
                basic_df.to_excel(writer, sheet_name='基本信息', index=False)
                
                # 结果摘要表
                summary_df = pd.DataFrame([report_data['result_summary']])
                summary_df.to_excel(writer, sheet_name='结果摘要', index=False)
                
                # 解决方案表
                if report_data['solutions']:
                    solutions_df = pd.DataFrame(report_data['solutions'])
                    solutions_df.to_excel(writer, sheet_name='解决方案', index=False)
                
                # 设计钢材表
                if report_data['design_steels']:
                    design_df = pd.DataFrame(report_data['design_steels'])
                    design_df.to_excel(writer, sheet_name='设计钢材', index=False)
                
                # 模块钢材使用情况表
                if report_data['module_steels_usage']:
                    usage_df = pd.DataFrame(report_data['module_steels_usage'])
                    usage_df.to_excel(writer, sheet_name='模块钢材使用', index=False)
                
                # 性能指标表
                metrics_df = pd.DataFrame([report_data['performance_metrics']])
                metrics_df.to_excel(writer, sheet_name='性能指标', index=False)
            
            return {
                'success': True,
                'file_path': file_path,
                'filename': filename,
                'message': 'Excel报告导出成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"导出Excel报告失败: {str(e)}"
            }
    
    def _export_optimization_json(self, report_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出优化报告到JSON"""
        try:
            file_path = os.path.join(self.export_folder, filename)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, ensure_ascii=False, indent=2, default=str)
            
            return {
                'success': True,
                'file_path': file_path,
                'filename': filename,
                'message': 'JSON报告导出成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"导出JSON报告失败: {str(e)}"
            }
    
    def _export_optimization_csv(self, report_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出优化报告到CSV"""
        try:
            file_path = os.path.join(self.export_folder, filename)
            
            # 将所有数据合并到一个DataFrame
            all_data = []
            
            # 添加基本信息
            for key, value in report_data['basic_info'].items():
                all_data.append({'类别': '基本信息', '项目': key, '值': value})
            
            # 添加结果摘要
            for key, value in report_data['result_summary'].items():
                all_data.append({'类别': '结果摘要', '项目': key, '值': value})
            
            # 添加性能指标
            for key, value in report_data['performance_metrics'].items():
                all_data.append({'类别': '性能指标', '项目': key, '值': value})
            
            df = pd.DataFrame(all_data)
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
            
            return {
                'success': True,
                'file_path': file_path,
                'filename': filename,
                'message': 'CSV报告导出成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"导出CSV报告失败: {str(e)}"
            }
    
    def _export_optimization_pdf(self, report_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出优化报告到PDF（简化版本）"""
        try:
            # 由于PDF生成需要额外的库，这里提供一个简化的实现
            # 实际项目中可以使用reportlab或weasyprint等库
            
            # 生成HTML报告
            html_content = self._generate_html_report(report_data)
            
            # 保存为HTML文件（可以在浏览器中打印为PDF）
            html_filename = filename.replace('.pdf', '.html')
            html_path = os.path.join(self.export_folder, html_filename)
            
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            return {
                'success': True,
                'file_path': html_path,
                'filename': html_filename,
                'message': 'HTML报告导出成功（可在浏览器中打印为PDF）',
                'note': '请在浏览器中打开HTML文件并打印为PDF'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"导出PDF报告失败: {str(e)}"
            }
    
    def _generate_html_report(self, report_data: Dict[str, Any]) -> str:
        """生成HTML报告"""
        html_template = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>钢材优化报告</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .header { text-align: center; margin-bottom: 30px; }
        .section { margin-bottom: 25px; }
        .section h2 { color: #333; border-bottom: 2px solid #007bff; padding-bottom: 5px; }
        table { width: 100%; border-collapse: collapse; margin-bottom: 15px; }
        th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
        th { background-color: #f2f2f2; }
        .metric { display: inline-block; margin: 10px; padding: 15px; background-color: #f8f9fa; border-radius: 5px; }
        .metric-value { font-size: 24px; font-weight: bold; color: #007bff; }
        .metric-label { font-size: 14px; color: #666; }
    </style>
</head>
<body>
    <div class="header">
        <h1>钢材优化报告</h1>
        <p>任务ID: {{ basic_info.task_id }} | 生成时间: {{ export_time }}</p>
    </div>
    
    <div class="section">
        <h2>基本信息</h2>
        <table>
            <tr><th>项目</th><th>值</th></tr>
            <tr><td>任务名称</td><td>{{ basic_info.task_name }}</td></tr>
            <tr><td>创建时间</td><td>{{ basic_info.created_at }}</td></tr>
            <tr><td>完成时间</td><td>{{ basic_info.completed_at or '未完成' }}</td></tr>
            <tr><td>执行状态</td><td>{{ basic_info.status }}</td></tr>
            <tr><td>算法类型</td><td>{{ basic_info.algorithm_type }}</td></tr>
            <tr><td>执行时间</td><td>{{ basic_info.execution_time }}秒</td></tr>
        </table>
    </div>
    
    <div class="section">
        <h2>优化结果摘要</h2>
        <div class="metric">
            <div class="metric-value">{{ "%.2f"|format(result_summary.total_cost) }}</div>
            <div class="metric-label">总成本 (元)</div>
        </div>
        <div class="metric">
            <div class="metric-value">{{ "%.1f"|format(result_summary.material_utilization) }}%</div>
            <div class="metric-label">材料利用率</div>
        </div>
        <div class="metric">
            <div class="metric-value">{{ "%.1f"|format(result_summary.waste_rate) }}%</div>
            <div class="metric-label">废料率</div>
        </div>
        <div class="metric">
            <div class="metric-value">{{ result_summary.solution_count }}</div>
            <div class="metric-label">解决方案数</div>
        </div>
        
        <table>
            <tr><th>指标</th><th>值</th></tr>
            <tr><td>材料成本</td><td>{{ "%.2f"|format(result_summary.material_cost) }} 元</td></tr>
            <tr><td>废料成本</td><td>{{ "%.2f"|format(result_summary.waste_cost) }} 元</td></tr>
            <tr><td>加工成本</td><td>{{ "%.2f"|format(result_summary.processing_cost) }} 元</td></tr>
            <tr><td>总长度</td><td>{{ "%.2f"|format(result_summary.total_length) }} mm</td></tr>
            <tr><td>使用长度</td><td>{{ "%.2f"|format(result_summary.used_length) }} mm</td></tr>
            <tr><td>废料长度</td><td>{{ "%.2f"|format(result_summary.waste_length) }} mm</td></tr>
            <tr><td>切割次数</td><td>{{ result_summary.cutting_count }}</td></tr>
        </table>
    </div>
    
    <div class="section">
        <h2>性能指标</h2>
        <table>
            <tr><th>指标</th><th>值</th></tr>
            <tr><td>算法效率</td><td>{{ "%.1f"|format(performance_metrics.algorithm_efficiency) }}%</td></tr>
            <tr><td>成本效率</td><td>{{ "%.1f"|format(performance_metrics.cost_efficiency) }}%</td></tr>
            <tr><td>废料控制效率</td><td>{{ "%.1f"|format(performance_metrics.waste_efficiency) }}%</td></tr>
            <tr><td>解决方案质量</td><td>{{ "%.1f"|format(performance_metrics.solution_quality) }}%</td></tr>
        </table>
    </div>
    
    {% if solutions %}
    <div class="section">
        <h2>解决方案详情</h2>
        <p>共 {{ solutions|length }} 个解决方案</p>
        <!-- 这里可以添加更详细的解决方案表格 -->
    </div>
    {% endif %}
    
    <div class="section">
        <h2>报告说明</h2>
        <p>本报告由钢材优化系统自动生成，包含了优化任务的详细结果和性能分析。</p>
        <p>材料利用率 = (使用长度 / 总长度) × 100%</p>
        <p>废料率 = (废料长度 / 总长度) × 100%</p>
    </div>
</body>
</html>
        """
        
        template = Template(html_template)
        return template.render(**report_data)
    
    # ========== 库存报告导出 ==========
    
    def export_inventory_report(self, format: str = 'excel') -> Dict[str, Any]:
        """导出库存报告 - 委托给专门的库存导出服务"""
        return self.inventory_export.export_inventory_report(format)
    
    def _prepare_inventory_data(self) -> Dict[str, Any]:
        """准备库存数据"""
        # 获取模块钢材数据
        module_steels = ModuleSteel.query.all()
        module_data = [steel.to_dict() for steel in module_steels]
        
        # 获取余料数据
        remainders = Remainder.query.all()
        remainder_data = [remainder.to_dict() for remainder in remainders]
        
        # 统计信息
        total_module_count = len(module_steels)
        total_module_value = sum(steel.total_price for steel in module_steels)
        available_module_count = len([s for s in module_steels if s.is_available])
        
        total_remainder_count = len(remainders)
        total_remainder_value = sum(r.estimated_value for r in remainders)
        available_remainder_count = len([r for r in remainders if r.is_available])
        
        # 按规格统计
        spec_summary = {}
        for steel in module_steels:
            spec = steel.specification
            if spec not in spec_summary:
                spec_summary[spec] = {
                    'module_count': 0,
                    'module_length': 0.0,
                    'module_value': 0.0,
                    'remainder_count': 0,
                    'remainder_length': 0.0,
                    'remainder_value': 0.0
                }
            
            spec_summary[spec]['module_count'] += steel.quantity
            spec_summary[spec]['module_length'] += steel.length * steel.quantity
            spec_summary[spec]['module_value'] += steel.total_price
        
        for remainder in remainders:
            spec = remainder.specification
            if spec not in spec_summary:
                spec_summary[spec] = {
                    'module_count': 0,
                    'module_length': 0.0,
                    'module_value': 0.0,
                    'remainder_count': 0,
                    'remainder_length': 0.0,
                    'remainder_value': 0.0
                }
            
            spec_summary[spec]['remainder_count'] += remainder.quantity
            spec_summary[spec]['remainder_length'] += remainder.length * remainder.quantity
            spec_summary[spec]['remainder_value'] += remainder.estimated_value
        
        return {
            'module_steels': module_data,
            'remainders': remainder_data,
            'summary': {
                'total_module_count': total_module_count,
                'total_module_value': total_module_value,
                'available_module_count': available_module_count,
                'total_remainder_count': total_remainder_count,
                'total_remainder_value': total_remainder_value,
                'available_remainder_count': available_remainder_count,
                'total_inventory_value': total_module_value + total_remainder_value
            },
            'specifications': spec_summary,
            'export_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def _export_inventory_excel(self, inventory_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出库存报告到Excel"""
        try:
            file_path = os.path.join(self.export_folder, filename)
            
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                # 汇总信息表
                summary_df = pd.DataFrame([inventory_data['summary']])
                summary_df.to_excel(writer, sheet_name='库存汇总', index=False)
                
                # 模块钢材表
                if inventory_data['module_steels']:
                    module_df = pd.DataFrame(inventory_data['module_steels'])
                    module_df.to_excel(writer, sheet_name='模块钢材', index=False)
                
                # 余料表
                if inventory_data['remainders']:
                    remainder_df = pd.DataFrame(inventory_data['remainders'])
                    remainder_df.to_excel(writer, sheet_name='余料库存', index=False)
                
                # 规格统计表
                if inventory_data['specifications']:
                    spec_data = []
                    for spec, data in inventory_data['specifications'].items():
                        row = {'规格': spec}
                        row.update(data)
                        spec_data.append(row)
                    
                    spec_df = pd.DataFrame(spec_data)
                    spec_df.to_excel(writer, sheet_name='规格统计', index=False)
            
            return {
                'success': True,
                'file_path': file_path,
                'filename': filename,
                'message': 'Excel库存报告导出成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"导出Excel库存报告失败: {str(e)}"
            }
    
    def _export_inventory_csv(self, inventory_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出库存报告到CSV"""
        try:
            file_path = os.path.join(self.export_folder, filename)
            
            # 合并所有数据
            all_data = []
            
            # 添加汇总信息
            for key, value in inventory_data['summary'].items():
                all_data.append({'类别': '库存汇总', '项目': key, '值': value})
            
            # 添加模块钢材数据
            for steel in inventory_data['module_steels']:
                for key, value in steel.items():
                    all_data.append({'类别': '模块钢材', '项目': f"{steel.get('specification', '')}-{key}", '值': value})
            
            df = pd.DataFrame(all_data)
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
            
            return {
                'success': True,
                'file_path': file_path,
                'filename': filename,
                'message': 'CSV库存报告导出成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"导出CSV库存报告失败: {str(e)}"
            }
    
    def _export_inventory_json(self, inventory_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出库存报告到JSON"""
        try:
            file_path = os.path.join(self.export_folder, filename)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(inventory_data, f, ensure_ascii=False, indent=2, default=str)
            
            return {
                'success': True,
                'file_path': file_path,
                'filename': filename,
                'message': 'JSON库存报告导出成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"导出JSON库存报告失败: {str(e)}"
            }
    
    # ========== 统计报告导出 ==========
    
    def export_statistics_report(self, start_date: datetime = None, 
                               end_date: datetime = None, format: str = 'excel') -> Dict[str, Any]:
        """导出统计报告 - 委托给专门的统计导出服务"""
        return self.statistics_export.export_statistics_report(start_date, end_date, format)
    
    def _prepare_statistics_data(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """准备统计数据"""
        # 优化任务统计
        tasks = OptimizationTask.query.filter(
            OptimizationTask.created_at.between(start_date, end_date)
        ).all()
        
        task_stats = {
            'total_tasks': len(tasks),
            'completed_tasks': len([t for t in tasks if t.status == 'completed']),
            'failed_tasks': len([t for t in tasks if t.status == 'failed']),
            'running_tasks': len([t for t in tasks if t.status == 'running']),
            'average_execution_time': sum(t.execution_time or 0 for t in tasks) / max(1, len(tasks))
        }
        
        # 优化结果统计
        results = OptimizationResult.query.join(OptimizationTask).filter(
            OptimizationTask.created_at.between(start_date, end_date)
        ).all()
        
        result_stats = {
            'total_results': len(results),
            'average_material_utilization': sum(r.material_utilization for r in results) / max(1, len(results)),
            'average_waste_rate': sum(r.waste_rate for r in results) / max(1, len(results)),
            'total_cost_saved': sum(r.waste_cost for r in results),
            'total_material_used': sum(r.used_length for r in results)
        }
        
        # 余料统计
        remainders = Remainder.query.filter(
            Remainder.created_at.between(start_date, end_date)
        ).all()
        
        remainder_stats = {
            'total_remainders_created': len(remainders),
            'remainders_used': len([r for r in remainders if r.status == 'used']),
            'remainders_wasted': len([r for r in remainders if r.is_waste]),
            'remainder_utilization_rate': len([r for r in remainders if r.status == 'used']) / max(1, len(remainders)) * 100
        }
        
        return {
            'period': {
                'start_date': start_date.strftime('%Y-%m-%d'),
                'end_date': end_date.strftime('%Y-%m-%d')
            },
            'task_statistics': task_stats,
            'result_statistics': result_stats,
            'remainder_statistics': remainder_stats,
            'export_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def _export_statistics_excel(self, stats_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出统计报告到Excel"""
        try:
            file_path = os.path.join(self.export_folder, filename)
            
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                # 任务统计表
                task_df = pd.DataFrame([stats_data['task_statistics']])
                task_df.to_excel(writer, sheet_name='任务统计', index=False)
                
                # 结果统计表
                result_df = pd.DataFrame([stats_data['result_statistics']])
                result_df.to_excel(writer, sheet_name='结果统计', index=False)
                
                # 余料统计表
                remainder_df = pd.DataFrame([stats_data['remainder_statistics']])
                remainder_df.to_excel(writer, sheet_name='余料统计', index=False)
                
                # 汇总信息表
                summary_data = {
                    '统计期间': f"{stats_data['period']['start_date']} 至 {stats_data['period']['end_date']}",
                    '导出时间': stats_data['export_time']
                }
                summary_df = pd.DataFrame([summary_data])
                summary_df.to_excel(writer, sheet_name='汇总信息', index=False)
            
            return {
                'success': True,
                'file_path': file_path,
                'filename': filename,
                'message': 'Excel统计报告导出成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"导出Excel统计报告失败: {str(e)}"
            }
    
    def _export_statistics_csv(self, stats_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出统计报告到CSV"""
        try:
            file_path = os.path.join(self.export_folder, filename)
            
            # 合并所有统计数据
            all_data = []
            
            # 添加任务统计
            for key, value in stats_data['task_statistics'].items():
                all_data.append({'类别': '任务统计', '项目': key, '值': value})
            
            # 添加结果统计
            for key, value in stats_data['result_statistics'].items():
                all_data.append({'类别': '结果统计', '项目': key, '值': value})
            
            # 添加余料统计
            for key, value in stats_data['remainder_statistics'].items():
                all_data.append({'类别': '余料统计', '项目': key, '值': value})
            
            df = pd.DataFrame(all_data)
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
            
            return {
                'success': True,
                'file_path': file_path,
                'filename': filename,
                'message': 'CSV统计报告导出成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"导出CSV统计报告失败: {str(e)}"
            }
    
    def _export_statistics_json(self, stats_data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出统计报告到JSON"""
        try:
            file_path = os.path.join(self.export_folder, filename)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(stats_data, f, ensure_ascii=False, indent=2, default=str)
            
            return {
                'success': True,
                'file_path': file_path,
                'filename': filename,
                'message': 'JSON统计报告导出成功'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"导出JSON统计报告失败: {str(e)}"
            }
    
    # ========== 文件管理 ==========
    
    def list_export_files(self, file_type: str = None, days: int = None) -> Dict[str, Any]:
        """列出导出文件 - 委托给文件管理器"""
        try:
            files = self.file_manager.list_export_files(file_type, days)
            return {
                'success': True,
                'files': files,
                'total_count': len(files)
            }
        except Exception as e:
            logger.error(f"列出导出文件失败: {str(e)}")
            return {
                'success': False,
                'error': f"列出文件失败: {str(e)}"
            }
    
    def delete_export_file(self, filename: str) -> Dict[str, Any]:
        """删除导出文件 - 委托给文件管理器"""
        try:
            success = self.file_manager.delete_export_file(filename)
            if success:
                return {
                    'success': True,
                    'message': f"文件已删除: {filename}"
                }
            else:
                return {
                    'success': False,
                    'error': f"文件不存在或删除失败: {filename}"
                }
        except Exception as e:
            logger.error(f"删除导出文件失败: {str(e)}")
            return {
                'success': False,
                'error': f"删除文件失败: {str(e)}"
            }
    
    def cleanup_old_exports(self, days_old: int = 7, file_types: list = None) -> Dict[str, Any]:
        """清理旧的导出文件 - 委托给文件管理器"""
        try:
            cleanup_results = self.file_manager.cleanup_old_exports(days_old, file_types)
            return {
                'success': True,
                'deleted_files': cleanup_results['deleted_files'],
                'deleted_count': cleanup_results['deleted_count'],
                'freed_space_mb': cleanup_results['freed_space_mb'],
                'errors': cleanup_results['errors']
            }
        except Exception as e:
            logger.error(f"清理导出文件失败: {str(e)}")
            return {
                'success': False,
                'error': f"清理失败: {str(e)}"
            }
    
    def get_service_statistics(self) -> Dict[str, Any]:
        """获取服务统计信息 - 委托给文件管理器"""
        try:
            stats = self.file_manager.get_directory_stats()
            return {
                'success': True,
                'statistics': stats
            }
        except Exception as e:
            logger.error(f"获取服务统计信息失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取统计信息失败: {str(e)}"
            }
    
    # ========== 新增功能方法 ==========
    
    def archive_old_exports(self, days: int = 90, archive_dir: str = None) -> Dict[str, Any]:
        """归档旧的导出文件"""
        try:
            archive_results = self.file_manager.archive_old_exports(days, archive_dir)
            return {
                'success': True,
                'archived_files': archive_results['archived_files'],
                'archived_count': archive_results['archived_count'],
                'archive_directory': archive_results['archive_directory'],
                'errors': archive_results['errors']
            }
        except Exception as e:
            logger.error(f"归档导出文件失败: {str(e)}")
            return {
                'success': False,
                'error': f"归档失败: {str(e)}"
            }
    
    def validate_file_access(self, filename: str) -> Dict[str, Any]:
        """验证文件访问权限"""
        return self.file_manager.validate_file_access(filename)
    
    def delete_multiple_files(self, filenames: list) -> Dict[str, Any]:
        """批量删除导出文件"""
        try:
            results = self.file_manager.delete_multiple_files(filenames)
            return {
                'success': True,
                'results': results
            }
        except Exception as e:
            logger.error(f"批量删除文件失败: {str(e)}")
            return {
                'success': False,
                'error': f"批量删除失败: {str(e)}"
            }
    
    # ========== 向后兼容性方法 ==========
    
    def _prepare_inventory_data(self):
        """准备库存数据 - 向后兼容"""
        return self.inventory_export._prepare_inventory_data()
    
    def _prepare_statistics_data(self, start_date, end_date):
        """准备统计数据 - 向后兼容"""
        return self.statistics_export._prepare_statistics_data(start_date, end_date)
    
    def _export_optimization_excel(self, report_data, filename):
        """导出优化Excel - 向后兼容"""
        return self.optimization_export._export_optimization_excel(report_data, filename)
    
    def _export_optimization_json(self, report_data, filename):
        """导出优化JSON - 向后兼容"""
        return self.optimization_export._export_optimization_json(report_data, filename)
    
    def _export_optimization_csv(self, report_data, filename):
        """导出优化CSV - 向后兼容"""
        return self.optimization_export._export_optimization_csv(report_data, filename)
    
    def _export_optimization_pdf(self, report_data, filename):
        """导出优化PDF - 向后兼容"""
        return self.optimization_export._export_optimization_pdf(report_data, filename)
    
    def _generate_html_report(self, report_data):
        """生成HTML报告 - 向后兼容"""
        return self.html_generator.generate_optimization_report(report_data)
    
    def _export_inventory_excel(self, inventory_data, filename):
        """导出库存Excel - 向后兼容"""
        return self.inventory_export._export_inventory_excel(inventory_data, filename)
    
    def _export_inventory_csv(self, inventory_data, filename):
        """导出库存CSV - 向后兼容"""
        return self.inventory_export._export_inventory_csv(inventory_data, filename)
    
    def _export_inventory_json(self, inventory_data, filename):
        """导出库存JSON - 向后兼容"""
        return self.inventory_export._export_inventory_json(inventory_data, filename)
    
    def _export_statistics_excel(self, stats_data, filename):
        """导出统计Excel - 向后兼容"""
        return self.statistics_export._export_statistics_excel(stats_data, filename)
    
    def _export_statistics_csv(self, stats_data, filename):
        """导出统计CSV - 向后兼容"""
        return self.statistics_export._export_statistics_csv(stats_data, filename)
    
    def _export_statistics_json(self, stats_data, filename):
        """导出统计JSON - 向后兼容"""
        return self.statistics_export._export_statistics_json(stats_data, filename)