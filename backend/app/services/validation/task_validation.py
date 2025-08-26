# -*- coding: utf-8 -*-
"""
任务验证服务
提供优化任务数据验证功能
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

from .field_validation import FieldValidationService

logger = logging.getLogger(__name__)


class TaskValidationService:
    """任务验证服务类"""
    
    def __init__(self):
        self.field_validator = FieldValidationService()
        self.valid_task_statuses = ['pending', 'running', 'completed', 'failed', 'cancelled']
        self.valid_task_types = ['optimization', 'cutting', 'matching', 'analysis']
        self.valid_priorities = ['low', 'medium', 'high', 'urgent']
    
    def validate_optimization_task(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """验证优化任务数据"""
        errors = []
        warnings = []
        
        try:
            # 必填字段验证
            required_fields = ['name']
            for field in required_fields:
                if field not in data or data[field] is None:
                    errors.append(f"缺少必填字段: {field}")
                elif str(data[field]).strip() == '':
                    errors.append(f"字段不能为空: {field}")
            
            # 任务名称验证
            if 'name' in data and data['name']:
                name = str(data['name']).strip()
                if len(name) < 2:
                    errors.append("任务名称至少需要2个字符")
                elif len(name) > 100:
                    errors.append("任务名称不能超过100个字符")
            
            # 任务类型验证
            if 'task_type' in data and data['task_type']:
                if data['task_type'] not in self.valid_task_types:
                    errors.append(f"无效的任务类型: {data['task_type']}")
            
            # 任务状态验证
            if 'status' in data and data['status']:
                if data['status'] not in self.valid_task_statuses:
                    errors.append(f"无效的任务状态: {data['status']}")
            
            # 优先级验证
            if 'priority' in data and data['priority']:
                if data['priority'] not in self.valid_priorities:
                    errors.append(f"无效的优先级: {data['priority']}")
            
            # 描述验证
            if 'description' in data and data['description']:
                description = str(data['description']).strip()
                if len(description) > 1000:
                    warnings.append("任务描述过长，建议简化")
            
            # 截止日期验证
            if 'deadline' in data and data['deadline']:
                deadline_result = self._validate_deadline(data['deadline'])
                if not deadline_result['valid']:
                    errors.extend(deadline_result['errors'])
                warnings.extend(deadline_result['warnings'])
            
            # 参数验证
            if 'parameters' in data and data['parameters']:
                params_result = self._validate_task_parameters(data['parameters'], data.get('task_type'))
                if not params_result['valid']:
                    errors.extend(params_result['errors'])
                warnings.extend(params_result['warnings'])
            
            # 约束条件验证
            if 'constraints' in data and data['constraints']:
                constraints_result = self._validate_task_constraints(data['constraints'])
                if not constraints_result['valid']:
                    errors.extend(constraints_result['errors'])
                warnings.extend(constraints_result['warnings'])
            
            return {
                'valid': len(errors) == 0,
                'errors': errors,
                'warnings': warnings
            }
            
        except Exception as e:
            logger.error(f"验证优化任务数据失败: {str(e)}")
            return {
                'valid': False,
                'errors': [f"验证过程出错: {str(e)}"],
                'warnings': []
            }
    
    def validate_task_status_change(self, current_status: str, new_status: str) -> Dict[str, Any]:
        """验证任务状态变更"""
        errors = []
        warnings = []
        
        try:
            # 验证状态值有效性
            if current_status not in self.valid_task_statuses:
                errors.append(f"当前状态无效: {current_status}")
            
            if new_status not in self.valid_task_statuses:
                errors.append(f"新状态无效: {new_status}")
            
            if errors:
                return {
                    'valid': False,
                    'errors': errors,
                    'warnings': warnings
                }
            
            # 状态转换规则
            valid_transitions = {
                'pending': ['running', 'cancelled'],
                'running': ['completed', 'failed', 'cancelled'],
                'completed': [],  # 完成后不能再转换
                'failed': ['pending'],  # 失败后可以重新开始
                'cancelled': ['pending']  # 取消后可以重新开始
            }
            
            if new_status not in valid_transitions.get(current_status, []):
                errors.append(f"不允许从 {current_status} 转换到 {new_status}")
            
            # 特殊情况警告
            if current_status == 'running' and new_status == 'cancelled':
                warnings.append("正在运行的任务将被取消，请确认操作")
            
            if current_status == 'completed' and new_status in ['pending', 'running']:
                warnings.append("已完成的任务不建议重新运行")
            
            return {
                'valid': len(errors) == 0,
                'errors': errors,
                'warnings': warnings
            }
            
        except Exception as e:
            logger.error(f"验证任务状态变更失败: {str(e)}")
            return {
                'valid': False,
                'errors': [f"验证过程出错: {str(e)}"],
                'warnings': []
            }
    
    def _validate_deadline(self, deadline) -> Dict[str, Any]:
        """验证截止日期"""
        errors = []
        warnings = []
        
        try:
            # 尝试解析日期
            if isinstance(deadline, str):
                deadline_dt = datetime.fromisoformat(deadline.replace('Z', '+00:00'))
            elif isinstance(deadline, datetime):
                deadline_dt = deadline
            else:
                errors.append("截止日期格式无效")
                return {
                    'valid': False,
                    'errors': errors,
                    'warnings': warnings
                }
            
            # 检查日期合理性
            now = datetime.now()
            if deadline_dt < now:
                errors.append("截止日期不能早于当前时间")
            elif deadline_dt < now + timedelta(hours=1):
                warnings.append("截止日期过于紧急（少于1小时）")
            elif deadline_dt > now + timedelta(days=365):
                warnings.append("截止日期过于遥远（超过1年）")
            
        except (ValueError, TypeError) as e:
            errors.append(f"截止日期解析失败: {str(e)}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_task_parameters(self, parameters: Dict[str, Any], task_type: str = None) -> Dict[str, Any]:
        """验证任务参数"""
        errors = []
        warnings = []
        
        try:
            if not isinstance(parameters, dict):
                errors.append("任务参数必须是字典格式")
                return {
                    'valid': False,
                    'errors': errors,
                    'warnings': warnings
                }
            
            # 根据任务类型验证特定参数
            if task_type == 'optimization':
                # 优化任务参数验证
                if 'algorithm' in parameters:
                    valid_algorithms = ['genetic', 'simulated_annealing', 'greedy', 'dynamic_programming']
                    if parameters['algorithm'] not in valid_algorithms:
                        errors.append(f"无效的优化算法: {parameters['algorithm']}")
                
                if 'max_iterations' in parameters:
                    try:
                        max_iter = int(parameters['max_iterations'])
                        if max_iter <= 0:
                            errors.append("最大迭代次数必须大于0")
                        elif max_iter > 10000:
                            warnings.append("最大迭代次数过大，可能影响性能")
                    except (ValueError, TypeError):
                        errors.append("最大迭代次数必须是有效整数")
                
                if 'tolerance' in parameters:
                    try:
                        tolerance = float(parameters['tolerance'])
                        if tolerance <= 0:
                            errors.append("容差必须大于0")
                        elif tolerance > 0.1:
                            warnings.append("容差过大，可能影响优化精度")
                    except (ValueError, TypeError):
                        errors.append("容差必须是有效数值")
            
            elif task_type == 'cutting':
                # 切割任务参数验证
                if 'cutting_method' in parameters:
                    valid_methods = ['laser', 'plasma', 'flame', 'waterjet']
                    if parameters['cutting_method'] not in valid_methods:
                        errors.append(f"无效的切割方法: {parameters['cutting_method']}")
                
                if 'kerf_width' in parameters:
                    try:
                        kerf = float(parameters['kerf_width'])
                        if kerf <= 0:
                            errors.append("切缝宽度必须大于0")
                        elif kerf > 10:
                            warnings.append("切缝宽度过大，请确认设备参数")
                    except (ValueError, TypeError):
                        errors.append("切缝宽度必须是有效数值")
            
        except Exception as e:
            logger.warning(f"任务参数验证出错: {str(e)}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _validate_task_constraints(self, constraints: List[Dict[str, Any]]) -> Dict[str, Any]:
        """验证任务约束条件"""
        errors = []
        warnings = []
        
        try:
            if not isinstance(constraints, list):
                errors.append("约束条件必须是列表格式")
                return {
                    'valid': False,
                    'errors': errors,
                    'warnings': warnings
                }
            
            for i, constraint in enumerate(constraints):
                if not isinstance(constraint, dict):
                    errors.append(f"约束条件 {i+1} 必须是字典格式")
                    continue
                
                # 检查必要字段
                if 'type' not in constraint:
                    errors.append(f"约束条件 {i+1} 缺少类型字段")
                    continue
                
                constraint_type = constraint['type']
                valid_types = ['material', 'dimension', 'quantity', 'cost', 'time']
                
                if constraint_type not in valid_types:
                    errors.append(f"约束条件 {i+1} 类型无效: {constraint_type}")
                    continue
                
                # 检查约束值
                if 'value' not in constraint:
                    errors.append(f"约束条件 {i+1} 缺少值字段")
                    continue
                
                # 根据约束类型验证值
                if constraint_type in ['dimension', 'quantity', 'cost', 'time']:
                    try:
                        value = float(constraint['value'])
                        if value < 0:
                            errors.append(f"约束条件 {i+1} 的值不能为负数")
                    except (ValueError, TypeError):
                        errors.append(f"约束条件 {i+1} 的值必须是有效数值")
                
                # 检查操作符
                if 'operator' in constraint:
                    valid_operators = ['=', '!=', '>', '>=', '<', '<=', 'in', 'not_in']
                    if constraint['operator'] not in valid_operators:
                        errors.append(f"约束条件 {i+1} 操作符无效: {constraint['operator']}")
            
            # 检查约束条件数量
            if len(constraints) > 20:
                warnings.append("约束条件过多，可能影响优化性能")
            
        except Exception as e:
            logger.warning(f"约束条件验证出错: {str(e)}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }