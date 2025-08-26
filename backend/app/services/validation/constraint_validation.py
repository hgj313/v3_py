# -*- coding: utf-8 -*-
"""
约束验证服务
提供约束条件验证功能
"""

import logging
from typing import Dict, List, Any, Optional, Union

logger = logging.getLogger(__name__)


class ConstraintValidationService:
    """约束验证服务类"""
    
    def __init__(self):
        self.valid_constraint_types = [
            'material', 'dimension', 'quantity', 'cost', 'time',
            'weight', 'location', 'supplier', 'quality'
        ]
        self.valid_operators = ['=', '!=', '>', '>=', '<', '<=', 'in', 'not_in', 'between']
        self.valid_priorities = ['low', 'medium', 'high', 'critical']
    
    def validate_optimization_constraints(self, constraints: List[Dict[str, Any]]) -> Dict[str, Any]:
        """验证优化约束条件"""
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
            
            if len(constraints) == 0:
                warnings.append("未设置任何约束条件")
                return {
                    'valid': True,
                    'errors': errors,
                    'warnings': warnings
                }
            
            # 验证每个约束条件
            for i, constraint in enumerate(constraints):
                constraint_result = self._validate_single_constraint(constraint, i + 1)
                if not constraint_result['valid']:
                    errors.extend(constraint_result['errors'])
                warnings.extend(constraint_result['warnings'])
            
            # 检查约束条件冲突
            conflict_result = self._check_constraint_conflicts(constraints)
            errors.extend(conflict_result['errors'])
            warnings.extend(conflict_result['warnings'])
            
            # 检查约束条件完整性
            completeness_result = self._check_constraint_completeness(constraints)
            warnings.extend(completeness_result['warnings'])
            
            return {
                'valid': len(errors) == 0,
                'errors': errors,
                'warnings': warnings
            }
            
        except Exception as e:
            logger.error(f"验证优化约束条件失败: {str(e)}")
            return {
                'valid': False,
                'errors': [f"验证过程出错: {str(e)}"],
                'warnings': []
            }
    
    def _validate_single_constraint(self, constraint: Dict[str, Any], index: int) -> Dict[str, Any]:
        """验证单个约束条件"""
        errors = []
        warnings = []
        
        try:
            if not isinstance(constraint, dict):
                errors.append(f"约束条件 {index} 必须是字典格式")
                return {
                    'valid': False,
                    'errors': errors,
                    'warnings': warnings
                }
            
            # 必填字段验证
            required_fields = ['type', 'operator', 'value']
            for field in required_fields:
                if field not in constraint:
                    errors.append(f"约束条件 {index} 缺少必填字段: {field}")
            
            if errors:
                return {
                    'valid': False,
                    'errors': errors,
                    'warnings': warnings
                }
            
            # 约束类型验证
            constraint_type = constraint['type']
            if constraint_type not in self.valid_constraint_types:
                errors.append(f"约束条件 {index} 类型无效: {constraint_type}")
            
            # 操作符验证
            operator = constraint['operator']
            if operator not in self.valid_operators:
                errors.append(f"约束条件 {index} 操作符无效: {operator}")
            
            # 值验证
            value_result = self._validate_constraint_value(
                constraint['value'], 
                constraint_type, 
                operator, 
                index
            )
            if not value_result['valid']:
                errors.extend(value_result['errors'])
            warnings.extend(value_result['warnings'])
            
            # 优先级验证
            if 'priority' in constraint:
                priority = constraint['priority']
                if priority not in self.valid_priorities:
                    errors.append(f"约束条件 {index} 优先级无效: {priority}")
            
            # 描述验证
            if 'description' in constraint:
                description = str(constraint['description']).strip()
                if len(description) > 200:
                    warnings.append(f"约束条件 {index} 描述过长")
            
            # 启用状态验证
            if 'enabled' in constraint:
                if not isinstance(constraint['enabled'], bool):
                    errors.append(f"约束条件 {index} 启用状态必须是布尔值")
            
            return {
                'valid': len(errors) == 0,
                'errors': errors,
                'warnings': warnings
            }
            
        except Exception as e:
            logger.warning(f"验证约束条件 {index} 出错: {str(e)}")
            return {
                'valid': False,
                'errors': [f"约束条件 {index} 验证出错: {str(e)}"],
                'warnings': []
            }
    
    def _validate_constraint_value(self, value: Any, constraint_type: str, operator: str, index: int) -> Dict[str, Any]:
        """验证约束条件值"""
        errors = []
        warnings = []
        
        try:
            # 根据约束类型验证值
            if constraint_type in ['dimension', 'quantity', 'cost', 'time', 'weight']:
                # 数值类型约束
                if operator == 'between':
                    if not isinstance(value, (list, tuple)) or len(value) != 2:
                        errors.append(f"约束条件 {index} 使用 between 操作符时，值必须是包含两个元素的列表")
                    else:
                        try:
                            min_val, max_val = float(value[0]), float(value[1])
                            if min_val >= max_val:
                                errors.append(f"约束条件 {index} 范围值无效：最小值必须小于最大值")
                            if min_val < 0 or max_val < 0:
                                errors.append(f"约束条件 {index} 值不能为负数")
                        except (ValueError, TypeError):
                            errors.append(f"约束条件 {index} 范围值必须是有效数值")
                elif operator in ['in', 'not_in']:
                    if not isinstance(value, (list, tuple)):
                        errors.append(f"约束条件 {index} 使用 {operator} 操作符时，值必须是列表")
                    else:
                        try:
                            for v in value:
                                float(v)
                        except (ValueError, TypeError):
                            errors.append(f"约束条件 {index} 列表中的值必须是有效数值")
                else:
                    try:
                        num_value = float(value)
                        if num_value < 0 and constraint_type in ['dimension', 'quantity', 'cost', 'weight']:
                            errors.append(f"约束条件 {index} 值不能为负数")
                        
                        # 特定类型的范围检查
                        if constraint_type == 'dimension' and num_value > 50000:  # 50m
                            warnings.append(f"约束条件 {index} 尺寸值过大: {num_value}mm")
                        elif constraint_type == 'quantity' and num_value > 10000:
                            warnings.append(f"约束条件 {index} 数量值过大: {num_value}")
                        elif constraint_type == 'cost' and num_value > 1000000:  # 100万
                            warnings.append(f"约束条件 {index} 成本值过大: {num_value}元")
                        
                    except (ValueError, TypeError):
                        errors.append(f"约束条件 {index} 值必须是有效数值")
            
            elif constraint_type == 'material':
                # 材质约束
                if operator in ['in', 'not_in']:
                    if not isinstance(value, (list, tuple)):
                        errors.append(f"约束条件 {index} 使用 {operator} 操作符时，值必须是列表")
                    elif len(value) == 0:
                        errors.append(f"约束条件 {index} 材质列表不能为空")
                elif operator in ['=', '!=']:
                    if not isinstance(value, str) or value.strip() == '':
                        errors.append(f"约束条件 {index} 材质值不能为空")
                else:
                    errors.append(f"约束条件 {index} 材质约束不支持操作符: {operator}")
            
            elif constraint_type in ['location', 'supplier']:
                # 字符串类型约束
                if operator in ['in', 'not_in']:
                    if not isinstance(value, (list, tuple)):
                        errors.append(f"约束条件 {index} 使用 {operator} 操作符时，值必须是列表")
                    elif len(value) == 0:
                        errors.append(f"约束条件 {index} 列表不能为空")
                elif operator in ['=', '!=']:
                    if not isinstance(value, str) or value.strip() == '':
                        errors.append(f"约束条件 {index} 值不能为空")
                else:
                    errors.append(f"约束条件 {index} {constraint_type} 约束不支持操作符: {operator}")
            
            elif constraint_type == 'quality':
                # 质量等级约束
                valid_qualities = ['A', 'B', 'C', 'D']
                if operator in ['in', 'not_in']:
                    if not isinstance(value, (list, tuple)):
                        errors.append(f"约束条件 {index} 使用 {operator} 操作符时，值必须是列表")
                    else:
                        for v in value:
                            if v not in valid_qualities:
                                errors.append(f"约束条件 {index} 无效的质量等级: {v}")
                elif operator in ['=', '!=']:
                    if value not in valid_qualities:
                        errors.append(f"约束条件 {index} 无效的质量等级: {value}")
                else:
                    errors.append(f"约束条件 {index} 质量约束不支持操作符: {operator}")
            
        except Exception as e:
            logger.warning(f"验证约束条件 {index} 值出错: {str(e)}")
            errors.append(f"约束条件 {index} 值验证出错")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _check_constraint_conflicts(self, constraints: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """检查约束条件冲突"""
        errors = []
        warnings = []
        
        try:
            # 按类型分组约束条件
            constraints_by_type = {}
            for i, constraint in enumerate(constraints):
                if 'type' not in constraint:
                    continue
                
                constraint_type = constraint['type']
                if constraint_type not in constraints_by_type:
                    constraints_by_type[constraint_type] = []
                constraints_by_type[constraint_type].append((i + 1, constraint))
            
            # 检查同类型约束条件冲突
            for constraint_type, type_constraints in constraints_by_type.items():
                if len(type_constraints) > 1:
                    conflict_result = self._check_same_type_conflicts(constraint_type, type_constraints)
                    errors.extend(conflict_result['errors'])
                    warnings.extend(conflict_result['warnings'])
            
        except Exception as e:
            logger.warning(f"检查约束条件冲突出错: {str(e)}")
        
        return {
            'errors': errors,
            'warnings': warnings
        }
    
    def _check_same_type_conflicts(self, constraint_type: str, constraints: List[tuple]) -> Dict[str, List[str]]:
        """检查同类型约束条件冲突"""
        errors = []
        warnings = []
        
        try:
            if constraint_type in ['dimension', 'quantity', 'cost', 'time', 'weight']:
                # 数值类型约束冲突检查
                for i in range(len(constraints)):
                    for j in range(i + 1, len(constraints)):
                        idx1, constraint1 = constraints[i]
                        idx2, constraint2 = constraints[j]
                        
                        # 检查互斥条件
                        if (constraint1['operator'] == '>' and constraint2['operator'] == '<' and
                            constraint1['value'] >= constraint2['value']):
                            errors.append(f"约束条件 {idx1} 和 {idx2} 冲突：无法同时满足")
                        
                        elif (constraint1['operator'] == '=' and constraint2['operator'] == '!=' and
                              constraint1['value'] == constraint2['value']):
                            errors.append(f"约束条件 {idx1} 和 {idx2} 冲突：相互矛盾")
            
            elif constraint_type == 'material':
                # 材质约束冲突检查
                equal_constraints = []
                not_equal_constraints = []
                
                for idx, constraint in constraints:
                    if constraint['operator'] == '=':
                        equal_constraints.append((idx, constraint['value']))
                    elif constraint['operator'] == '!=':
                        not_equal_constraints.append((idx, constraint['value']))
                
                # 检查多个等于约束
                if len(equal_constraints) > 1:
                    values = [val for _, val in equal_constraints]
                    if len(set(values)) > 1:
                        indices = [str(idx) for idx, _ in equal_constraints]
                        errors.append(f"约束条件 {', '.join(indices)} 冲突：不能同时等于不同材质")
                
                # 检查等于和不等于约束冲突
                for eq_idx, eq_val in equal_constraints:
                    for neq_idx, neq_val in not_equal_constraints:
                        if eq_val == neq_val:
                            errors.append(f"约束条件 {eq_idx} 和 {neq_idx} 冲突：相互矛盾")
            
        except Exception as e:
            logger.warning(f"检查同类型约束条件冲突出错: {str(e)}")
        
        return {
            'errors': errors,
            'warnings': warnings
        }
    
    def _check_constraint_completeness(self, constraints: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """检查约束条件完整性"""
        warnings = []
        
        try:
            constraint_types = set()
            for constraint in constraints:
                if 'type' in constraint:
                    constraint_types.add(constraint['type'])
            
            # 建议的基本约束类型
            recommended_types = ['material', 'dimension', 'quantity']
            missing_types = [t for t in recommended_types if t not in constraint_types]
            
            if missing_types:
                warnings.append(f"建议添加以下类型的约束条件: {', '.join(missing_types)}")
            
            # 检查约束条件数量
            if len(constraints) > 15:
                warnings.append("约束条件过多，可能影响优化性能")
            elif len(constraints) < 3:
                warnings.append("约束条件较少，可能无法充分约束优化结果")
            
        except Exception as e:
            logger.warning(f"检查约束条件完整性出错: {str(e)}")
        
        return {
            'warnings': warnings
        }