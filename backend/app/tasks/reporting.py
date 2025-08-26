# -*- coding: utf-8 -*-
"""
报告生成任务模块
处理各种报告的生成和发送

重构说明：
原始文件已被拆分为多个子模块以提高可维护性：
- scheduler: 报告调度管理
- performance: 性能报告
- inventory: 库存报告
- optimization: 优化报告
- alerts: 告警报告
- trends: 趋势分析报告
- usage: 使用统计报告
- comprehensive: 综合报告
- cost_analysis: 成本分析报告
- utils: 报告工具函数
"""

# 导入所有报告任务以保持向后兼容性
from .reporting.scheduler import (
    daily_report_task,
    weekly_report_task,
    monthly_report_task
)

from .reporting.performance import (
    generate_performance_report_task
)

from .reporting.inventory import (
    generate_inventory_report_task
)

from .reporting.optimization import (
    generate_optimization_report_task
)

from .reporting.alerts import (
    generate_alert_report_task
)

from .reporting.trends import (
    generate_trend_report_task
)

from .reporting.usage import (
    generate_usage_statistics_report_task
)

from .reporting.comprehensive import (
    generate_comprehensive_report_task
)

from .reporting.cost_analysis import (
    generate_cost_analysis_report_task
)

from .reporting.utils import (
    send_daily_report_email,
    analyze_performance_trends,
    generate_performance_recommendations,
    generate_inventory_recommendations,
    analyze_optimization_performance,
    generate_optimization_recommendations
)

# 定义公开的API
__all__ = [
    # 调度任务
    'daily_report_task',
    'weekly_report_task', 
    'monthly_report_task',
    
    # 报告生成任务
    'generate_performance_report_task',
    'generate_inventory_report_task',
    'generate_optimization_report_task',
    'generate_alert_report_task',
    'generate_trend_report_task',
    'generate_usage_statistics_report_task',
    'generate_comprehensive_report_task',
    'generate_cost_analysis_report_task',
    
    # 工具函数
    'send_daily_report_email',
    'analyze_performance_trends',
    'generate_performance_recommendations',
    'generate_inventory_recommendations',
    'analyze_optimization_performance',
    'generate_optimization_recommendations'
]