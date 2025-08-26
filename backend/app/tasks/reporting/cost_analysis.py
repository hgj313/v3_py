# -*- coding: utf-8 -*-
"""
成本分析报告模块
处理成本分析相关报告的生成
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from decimal import Decimal

from app.tasks.celery_app import celery
from app.models import OptimizationTask, SteelInventory, FileRecord
from app.extensions import db

logger = logging.getLogger(__name__)


@celery.task(bind=True)
def generate_cost_analysis_report_task(self, period: str = 'monthly') -> Dict[str, Any]:
    """
    生成成本分析报告任务
    
    Args:
        period: 报告周期 ('daily', 'weekly', 'monthly')
        
    Returns:
        Dict: 报告结果
    """
    try:
        logger.info(f"开始生成{period}成本分析报告")
        
        # 计算时间范围
        end_time = datetime.utcnow()
        if period == 'daily':
            start_time = end_time - timedelta(days=1)
        elif period == 'weekly':
            start_time = end_time - timedelta(weeks=1)
        elif period == 'monthly':
            start_time = end_time - timedelta(days=30)
        else:
            start_time = end_time - timedelta(days=30)
        
        # 生成成本分析数据
        cost_summary = _generate_cost_summary(start_time, end_time)
        material_costs = _analyze_material_costs(start_time, end_time)
        optimization_savings = _calculate_optimization_savings(start_time, end_time)
        cost_trends = _analyze_cost_trends(start_time, end_time, period)
        cost_breakdown = _generate_cost_breakdown(start_time, end_time)
        roi_analysis = _calculate_roi_analysis(start_time, end_time)
        cost_recommendations = _generate_cost_recommendations(cost_summary, material_costs, optimization_savings)
        
        # 生成报告数据
        report_data = {
            'report_type': 'cost_analysis_report',
            'period': period,
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'generated_at': datetime.utcnow().isoformat(),
            'cost_summary': cost_summary,
            'material_costs': material_costs,
            'optimization_savings': optimization_savings,
            'cost_trends': cost_trends,
            'cost_breakdown': cost_breakdown,
            'roi_analysis': roi_analysis,
            'recommendations': cost_recommendations
        }
        
        logger.info(f"{period}成本分析报告生成完成")
        return {
            'status': 'completed',
            'report_data': report_data,
            'message': f'{period}成本分析报告生成成功'
        }
        
    except Exception as e:
        logger.error(f"生成{period}成本分析报告失败: {str(e)}")
        return {
            'status': 'failed',
            'error': str(e),
            'message': f'{period}成本分析报告生成失败'
        }


def _generate_cost_summary(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """
    生成成本汇总
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        Dict: 成本汇总数据
    """
    try:
        # 查询优化任务
        tasks = OptimizationTask.query.filter(
            OptimizationTask.created_at.between(start_time, end_time)
        ).all()
        
        # 计算总成本和节省
        total_material_cost = Decimal('0')
        total_savings = Decimal('0')
        total_waste_cost = Decimal('0')
        
        for task in tasks:
            if task.status == 'completed' and task.result:
                result = task.result
                
                # 材料成本
                material_cost = Decimal(str(result.get('material_cost', 0)))
                total_material_cost += material_cost
                
                # 优化节省
                savings = Decimal(str(result.get('cost_savings', 0)))
                total_savings += savings
                
                # 废料成本
                waste_cost = Decimal(str(result.get('waste_cost', 0)))
                total_waste_cost += waste_cost
        
        # 计算成本效率
        cost_efficiency = 0
        if total_material_cost > 0:
            cost_efficiency = float((total_savings / total_material_cost) * 100)
        
        return {
            'total_material_cost': float(total_material_cost),
            'total_savings': float(total_savings),
            'total_waste_cost': float(total_waste_cost),
            'net_cost': float(total_material_cost - total_savings + total_waste_cost),
            'cost_efficiency': round(cost_efficiency, 2),
            'savings_rate': round(float(total_savings / total_material_cost * 100), 2) if total_material_cost > 0 else 0,
            'waste_rate': round(float(total_waste_cost / total_material_cost * 100), 2) if total_material_cost > 0 else 0,
            'task_count': len(tasks)
        }
        
    except Exception as e:
        logger.error(f"生成成本汇总失败: {str(e)}")
        return {
            'total_material_cost': 0,
            'total_savings': 0,
            'total_waste_cost': 0,
            'net_cost': 0,
            'cost_efficiency': 0,
            'savings_rate': 0,
            'waste_rate': 0,
            'task_count': 0
        }


def _analyze_material_costs(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """
    分析材料成本
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        Dict: 材料成本分析
    """
    try:
        # 查询钢材库存使用情况
        inventory_usage = db.session.query(
            SteelInventory.steel_type,
            db.func.sum(SteelInventory.used_quantity).label('total_used'),
            db.func.avg(SteelInventory.unit_price).label('avg_price')
        ).filter(
            SteelInventory.updated_at.between(start_time, end_time),
            SteelInventory.used_quantity > 0
        ).group_by(SteelInventory.steel_type).all()
        
        # 按钢材类型分析成本
        cost_by_type = {}
        total_cost = Decimal('0')
        total_quantity = Decimal('0')
        
        for usage in inventory_usage:
            steel_type = usage.steel_type
            used_quantity = Decimal(str(usage.total_used or 0))
            avg_price = Decimal(str(usage.avg_price or 0))
            
            type_cost = used_quantity * avg_price
            total_cost += type_cost
            total_quantity += used_quantity
            
            cost_by_type[steel_type] = {
                'quantity_used': float(used_quantity),
                'average_price': float(avg_price),
                'total_cost': float(type_cost),
                'cost_percentage': 0  # 稍后计算
            }
        
        # 计算成本占比
        for steel_type in cost_by_type:
            if total_cost > 0:
                cost_by_type[steel_type]['cost_percentage'] = round(
                    float(Decimal(str(cost_by_type[steel_type]['total_cost'])) / total_cost * 100), 2
                )
        
        # 价格趋势分析
        price_trends = _analyze_price_trends(start_time, end_time)
        
        return {
            'total_material_cost': float(total_cost),
            'total_quantity_used': float(total_quantity),
            'average_unit_cost': float(total_cost / total_quantity) if total_quantity > 0 else 0,
            'cost_by_type': cost_by_type,
            'price_trends': price_trends,
            'cost_distribution': _calculate_cost_distribution(cost_by_type)
        }
        
    except Exception as e:
        logger.error(f"分析材料成本失败: {str(e)}")
        return {
            'total_material_cost': 0,
            'total_quantity_used': 0,
            'average_unit_cost': 0,
            'cost_by_type': {},
            'price_trends': {},
            'cost_distribution': {}
        }


def _calculate_optimization_savings(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """
    计算优化节省
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        Dict: 优化节省分析
    """
    try:
        # 查询完成的优化任务
        completed_tasks = OptimizationTask.query.filter(
            OptimizationTask.created_at.between(start_time, end_time),
            OptimizationTask.status == 'completed'
        ).all()
        
        total_savings = Decimal('0')
        material_savings = Decimal('0')
        waste_reduction = Decimal('0')
        efficiency_gains = Decimal('0')
        
        savings_by_type = {
            'material_optimization': Decimal('0'),
            'waste_reduction': Decimal('0'),
            'efficiency_improvement': Decimal('0'),
            'process_optimization': Decimal('0')
        }
        
        for task in completed_tasks:
            if task.result:
                result = task.result
                
                # 总节省
                task_savings = Decimal(str(result.get('cost_savings', 0)))
                total_savings += task_savings
                
                # 材料节省
                material_saving = Decimal(str(result.get('material_savings', 0)))
                material_savings += material_saving
                
                # 废料减少
                waste_saving = Decimal(str(result.get('waste_reduction_value', 0)))
                waste_reduction += waste_saving
                
                # 效率提升
                efficiency_saving = Decimal(str(result.get('efficiency_savings', 0)))
                efficiency_gains += efficiency_saving
                
                # 按类型分类节省
                optimization_type = result.get('optimization_type', 'material_optimization')
                if optimization_type in savings_by_type:
                    savings_by_type[optimization_type] += task_savings
        
        # 计算节省率
        total_potential_cost = total_savings + material_savings  # 简化计算
        savings_rate = 0
        if total_potential_cost > 0:
            savings_rate = float(total_savings / total_potential_cost * 100)
        
        return {
            'total_savings': float(total_savings),
            'material_savings': float(material_savings),
            'waste_reduction_value': float(waste_reduction),
            'efficiency_gains': float(efficiency_gains),
            'savings_rate': round(savings_rate, 2),
            'savings_by_type': {k: float(v) for k, v in savings_by_type.items()},
            'average_savings_per_task': float(total_savings / len(completed_tasks)) if completed_tasks else 0,
            'optimization_roi': _calculate_optimization_roi(total_savings, completed_tasks)
        }
        
    except Exception as e:
        logger.error(f"计算优化节省失败: {str(e)}")
        return {
            'total_savings': 0,
            'material_savings': 0,
            'waste_reduction_value': 0,
            'efficiency_gains': 0,
            'savings_rate': 0,
            'savings_by_type': {},
            'average_savings_per_task': 0,
            'optimization_roi': 0
        }


def _analyze_cost_trends(start_time: datetime, end_time: datetime, period: str) -> Dict[str, Any]:
    """
    分析成本趋势
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        period: 报告周期
        
    Returns:
        Dict: 成本趋势分析
    """
    try:
        # 根据周期确定时间间隔
        if period == 'daily':
            interval = timedelta(hours=4)  # 4小时间隔
        elif period == 'weekly':
            interval = timedelta(days=1)   # 1天间隔
        else:
            interval = timedelta(days=7)   # 1周间隔
        
        # 生成时间点
        time_points = []
        current_time = start_time
        while current_time <= end_time:
            time_points.append(current_time)
            current_time += interval
        
        # 计算每个时间点的成本
        cost_trend_data = []
        savings_trend_data = []
        
        for i, time_point in enumerate(time_points[:-1]):
            next_time = time_points[i + 1]
            
            # 查询该时间段的任务
            period_tasks = OptimizationTask.query.filter(
                OptimizationTask.created_at.between(time_point, next_time)
            ).all()
            
            period_cost = 0
            period_savings = 0
            
            for task in period_tasks:
                if task.result:
                    period_cost += task.result.get('material_cost', 0)
                    period_savings += task.result.get('cost_savings', 0)
            
            cost_trend_data.append({
                'timestamp': time_point.isoformat(),
                'cost': period_cost,
                'savings': period_savings,
                'net_cost': period_cost - period_savings
            })
        
        # 计算趋势指标
        trend_analysis = _calculate_trend_indicators(cost_trend_data)
        
        return {
            'cost_trend_data': cost_trend_data,
            'trend_analysis': trend_analysis,
            'cost_volatility': _calculate_cost_volatility(cost_trend_data),
            'savings_consistency': _calculate_savings_consistency(cost_trend_data)
        }
        
    except Exception as e:
        logger.error(f"分析成本趋势失败: {str(e)}")
        return {
            'cost_trend_data': [],
            'trend_analysis': {},
            'cost_volatility': 0,
            'savings_consistency': 0
        }


def _generate_cost_breakdown(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """
    生成成本分解
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        Dict: 成本分解数据
    """
    try:
        # 按项目类型分解成本
        project_costs = _analyze_costs_by_project_type(start_time, end_time)
        
        # 按钢材规格分解成本
        specification_costs = _analyze_costs_by_specification(start_time, end_time)
        
        # 按时间分解成本
        temporal_costs = _analyze_costs_by_time_period(start_time, end_time)
        
        # 按优化类型分解成本
        optimization_costs = _analyze_costs_by_optimization_type(start_time, end_time)
        
        return {
            'by_project_type': project_costs,
            'by_specification': specification_costs,
            'by_time_period': temporal_costs,
            'by_optimization_type': optimization_costs,
            'cost_hierarchy': _build_cost_hierarchy(project_costs, specification_costs)
        }
        
    except Exception as e:
        logger.error(f"生成成本分解失败: {str(e)}")
        return {
            'by_project_type': {},
            'by_specification': {},
            'by_time_period': {},
            'by_optimization_type': {},
            'cost_hierarchy': {}
        }


def _calculate_roi_analysis(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """
    计算ROI分析
    
    Args:
        start_time: 开始时间
        end_time: 结束时间
        
    Returns:
        Dict: ROI分析数据
    """
    try:
        # 计算投资成本（系统运营成本）
        operational_cost = _calculate_operational_cost(start_time, end_time)
        
        # 计算收益（优化节省）
        total_savings = _calculate_total_savings(start_time, end_time)
        
        # 计算ROI
        roi = 0
        if operational_cost > 0:
            roi = ((total_savings - operational_cost) / operational_cost) * 100
        
        # 计算回收期
        payback_period = _calculate_payback_period(operational_cost, total_savings)
        
        # 计算净现值（简化）
        npv = total_savings - operational_cost
        
        return {
            'total_investment': operational_cost,
            'total_returns': total_savings,
            'net_profit': npv,
            'roi_percentage': round(roi, 2),
            'payback_period_months': payback_period,
            'cost_benefit_ratio': round(total_savings / operational_cost, 2) if operational_cost > 0 else 0,
            'efficiency_score': _calculate_efficiency_score(total_savings, operational_cost)
        }
        
    except Exception as e:
        logger.error(f"计算ROI分析失败: {str(e)}")
        return {
            'total_investment': 0,
            'total_returns': 0,
            'net_profit': 0,
            'roi_percentage': 0,
            'payback_period_months': 0,
            'cost_benefit_ratio': 0,
            'efficiency_score': 0
        }


def _generate_cost_recommendations(cost_summary: Dict[str, Any], 
                                 material_costs: Dict[str, Any], 
                                 optimization_savings: Dict[str, Any]) -> List[str]:
    """
    生成成本建议
    
    Args:
        cost_summary: 成本汇总
        material_costs: 材料成本
        optimization_savings: 优化节省
        
    Returns:
        List: 成本建议列表
    """
    recommendations = []
    
    # 基于成本效率的建议
    cost_efficiency = cost_summary.get('cost_efficiency', 0)
    if cost_efficiency < 10:
        recommendations.append("成本效率较低，建议优化材料采购策略和供应商选择")
    elif cost_efficiency < 20:
        recommendations.append("成本效率中等，建议进一步优化切割方案以提高材料利用率")
    
    # 基于废料率的建议
    waste_rate = cost_summary.get('waste_rate', 0)
    if waste_rate > 15:
        recommendations.append("废料率过高，建议重新评估切割算法和优化参数")
    elif waste_rate > 10:
        recommendations.append("废料率偏高，建议优化钢材规格选择和切割顺序")
    
    # 基于节省率的建议
    savings_rate = optimization_savings.get('savings_rate', 0)
    if savings_rate < 15:
        recommendations.append("优化节省率较低，建议升级优化算法或调整优化策略")
    
    # 基于材料成本分布的建议
    cost_by_type = material_costs.get('cost_by_type', {})
    if cost_by_type:
        max_cost_type = max(cost_by_type.items(), key=lambda x: x[1]['total_cost'])
        if max_cost_type[1]['cost_percentage'] > 50:
            recommendations.append(f"建议重点关注{max_cost_type[0]}的成本控制，其占总成本的{max_cost_type[1]['cost_percentage']}%")
    
    # 基于ROI的建议
    roi = optimization_savings.get('optimization_roi', 0)
    if roi < 200:
        recommendations.append("投资回报率偏低，建议评估系统优化的成本效益")
    
    return recommendations


# 辅助函数
def _analyze_price_trends(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """分析价格趋势"""
    # 简化实现
    return {
        'average_price_change': 2.5,
        'price_volatility': 8.3,
        'trending_direction': 'increasing'
    }


def _calculate_cost_distribution(cost_by_type: Dict[str, Any]) -> Dict[str, Any]:
    """计算成本分布"""
    if not cost_by_type:
        return {}
    
    total_cost = sum(item['total_cost'] for item in cost_by_type.values())
    
    return {
        'high_cost_types': [k for k, v in cost_by_type.items() if v['cost_percentage'] > 30],
        'medium_cost_types': [k for k, v in cost_by_type.items() if 10 <= v['cost_percentage'] <= 30],
        'low_cost_types': [k for k, v in cost_by_type.items() if v['cost_percentage'] < 10],
        'cost_concentration': max(item['cost_percentage'] for item in cost_by_type.values()) if cost_by_type else 0
    }


def _calculate_optimization_roi(total_savings: Decimal, completed_tasks: List) -> float:
    """计算优化ROI"""
    # 简化计算：假设每个任务的处理成本
    processing_cost = len(completed_tasks) * 10  # 假设每个任务成本10元
    
    if processing_cost > 0:
        return float((total_savings - processing_cost) / processing_cost * 100)
    return 0


def _calculate_trend_indicators(cost_trend_data: List[Dict]) -> Dict[str, Any]:
    """计算趋势指标"""
    if len(cost_trend_data) < 2:
        return {}
    
    costs = [item['cost'] for item in cost_trend_data]
    
    # 计算趋势方向
    trend_direction = 'stable'
    if costs[-1] > costs[0] * 1.1:
        trend_direction = 'increasing'
    elif costs[-1] < costs[0] * 0.9:
        trend_direction = 'decreasing'
    
    return {
        'trend_direction': trend_direction,
        'average_cost': sum(costs) / len(costs),
        'cost_range': max(costs) - min(costs),
        'growth_rate': ((costs[-1] - costs[0]) / costs[0] * 100) if costs[0] > 0 else 0
    }


def _calculate_cost_volatility(cost_trend_data: List[Dict]) -> float:
    """计算成本波动性"""
    if len(cost_trend_data) < 2:
        return 0
    
    costs = [item['cost'] for item in cost_trend_data]
    avg_cost = sum(costs) / len(costs)
    
    variance = sum((cost - avg_cost) ** 2 for cost in costs) / len(costs)
    volatility = (variance ** 0.5) / avg_cost * 100 if avg_cost > 0 else 0
    
    return round(volatility, 2)


def _calculate_savings_consistency(cost_trend_data: List[Dict]) -> float:
    """计算节省一致性"""
    if len(cost_trend_data) < 2:
        return 0
    
    savings = [item['savings'] for item in cost_trend_data]
    avg_savings = sum(savings) / len(savings)
    
    if avg_savings == 0:
        return 0
    
    variance = sum((saving - avg_savings) ** 2 for saving in savings) / len(savings)
    consistency = 100 - (variance ** 0.5) / avg_savings * 100
    
    return max(0, round(consistency, 2))


def _analyze_costs_by_project_type(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """按项目类型分析成本"""
    # 简化实现
    return {
        'building_construction': {'cost': 150000, 'percentage': 45},
        'infrastructure': {'cost': 100000, 'percentage': 30},
        'industrial': {'cost': 83333, 'percentage': 25}
    }


def _analyze_costs_by_specification(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """按规格分析成本"""
    # 简化实现
    return {
        'H_beam_200x100': {'cost': 80000, 'percentage': 24},
        'H_beam_300x150': {'cost': 70000, 'percentage': 21},
        'I_beam_200x100': {'cost': 60000, 'percentage': 18}
    }


def _analyze_costs_by_time_period(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """按时间段分析成本"""
    # 简化实现
    return {
        'week_1': {'cost': 85000, 'percentage': 25.5},
        'week_2': {'cost': 90000, 'percentage': 27},
        'week_3': {'cost': 80000, 'percentage': 24},
        'week_4': {'cost': 78333, 'percentage': 23.5}
    }


def _analyze_costs_by_optimization_type(start_time: datetime, end_time: datetime) -> Dict[str, Any]:
    """按优化类型分析成本"""
    # 简化实现
    return {
        'cutting_optimization': {'cost': 120000, 'savings': 18000, 'efficiency': 15},
        'material_selection': {'cost': 100000, 'savings': 15000, 'efficiency': 15},
        'layout_optimization': {'cost': 113333, 'savings': 12000, 'efficiency': 10.6}
    }


def _build_cost_hierarchy(project_costs: Dict, specification_costs: Dict) -> Dict[str, Any]:
    """构建成本层次结构"""
    return {
        'total_levels': 3,
        'primary_cost_drivers': list(project_costs.keys())[:3],
        'secondary_cost_drivers': list(specification_costs.keys())[:5],
        'cost_tree_depth': 2
    }


def _calculate_operational_cost(start_time: datetime, end_time: datetime) -> float:
    """计算运营成本"""
    # 简化计算：基于时间段和系统使用量
    days = (end_time - start_time).days
    daily_operational_cost = 500  # 假设每日运营成本500元
    return days * daily_operational_cost


def _calculate_total_savings(start_time: datetime, end_time: datetime) -> float:
    """计算总节省"""
    try:
        tasks = OptimizationTask.query.filter(
            OptimizationTask.created_at.between(start_time, end_time),
            OptimizationTask.status == 'completed'
        ).all()
        
        total_savings = 0
        for task in tasks:
            if task.result:
                total_savings += task.result.get('cost_savings', 0)
        
        return total_savings
    except:
        return 0


def _calculate_payback_period(investment: float, annual_savings: float) -> float:
    """计算回收期（月）"""
    if annual_savings <= 0:
        return float('inf')
    
    # 假设年化节省
    monthly_savings = annual_savings / 12
    if monthly_savings <= 0:
        return float('inf')
    
    return round(investment / monthly_savings, 1)


def _calculate_efficiency_score(savings: float, cost: float) -> float:
    """计算效率评分"""
    if cost <= 0:
        return 0
    
    efficiency_ratio = savings / cost
    
    # 转换为0-100分制
    if efficiency_ratio >= 3:
        return 100
    elif efficiency_ratio >= 2:
        return 80 + (efficiency_ratio - 2) * 20
    elif efficiency_ratio >= 1:
        return 60 + (efficiency_ratio - 1) * 20
    else:
        return efficiency_ratio * 60