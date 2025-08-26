# -*- coding: utf-8 -*-
"""
报告任务模块 - 重构版本
使用模块化结构组织各种报告生成功能
"""

# 导入所有报告任务
from .scheduler import (
    daily_report_task,
    weekly_report_task,
    monthly_report_task
)

from .performance import (
    generate_performance_report_task
)

from .inventory import (
    generate_inventory_report_task
)

from .optimization import (
    generate_optimization_report_task
)

from .alerts import (
    generate_alert_report_task
)

from .trends import (
    generate_trend_report_task
)

from .usage import (
    generate_usage_statistics_report_task
)

from .comprehensive import (
    generate_comprehensive_report_task
)

from .cost_analysis import (
    generate_cost_analysis_report_task
)

# 保持向后兼容性的别名
__all__ = [
    'daily_report_task',
    'weekly_report_task',
    'monthly_report_task',
    'generate_performance_report_task',
    'generate_inventory_report_task',
    'generate_optimization_report_task',
    'generate_alert_report_task',
    'generate_trend_report_task',
    'generate_usage_statistics_report_task',
    'generate_comprehensive_report_task',
    'generate_cost_analysis_report_task'
]