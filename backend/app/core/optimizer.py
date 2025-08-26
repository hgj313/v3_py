# -*- coding: utf-8 -*-
"""
钢材优化算法核心实现
基于原JavaScript SteelOptimizerV3的Python重构版本
"""

import time
import math
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict

from app.core.constraint_validator import ConstraintValidator
from app.models.steel import DesignSteel, ModuleSteel
from app.models.constraint import OptimizationConstraints

logger = logging.getLogger(__name__)


@dataclass
class OptimizationSolution:
    """优化解决方案数据类"""
    design_steel_id: int
    module_steel_id: int
    cut_length: float
    waste_length: float
    welding_segments: int = 1
    welding_positions: List[float] = None
    quality_score: float = 0.0
    cost: float = 0.0
    
    def __post_init__(self):
        if self.welding_positions is None:
            self.welding_positions = []


@dataclass
class OptimizationResult:
    """优化结果数据类"""
    solutions: List[OptimizationSolution]
    total_waste_length: float
    total_cost: float
    waste_rate: float
    execution_time: float
    statistics: Dict[str, Any]
    success: bool = True
    error_message: str = None


class SteelOptimizerV3:
    """钢材优化算法V3 - Python实现"""
    
    def __init__(self, constraints: OptimizationConstraints = None):
        self.constraints = constraints
        self.validator = ConstraintValidator(constraints)
        self.solutions = []
        self.statistics = {
            'total_iterations': 0,
            'successful_matches': 0,
            'constraint_violations': 0,
            'optimization_groups': 0
        }
        
    def optimize(self, design_steels: List[Dict[str, Any]], 
                module_steels: List[Dict[str, Any]],
                progress_callback: callable = None) -> OptimizationResult:
        """执行优化算法"""
        start_time = time.time()
        
        try:
            logger.info(f"开始优化: {len(design_steels)}个设计钢材, {len(module_steels)}个模块钢材")
            
            # 预验证约束条件
            validation_result = self._pre_validate_constraints(design_steels, module_steels)
            if not validation_result['is_valid']:
                return OptimizationResult(
                    solutions=[],
                    total_waste_length=0,
                    total_cost=0,
                    waste_rate=100.0,
                    execution_time=time.time() - start_time,
                    statistics=self.statistics,
                    success=False,
                    error_message=f"约束验证失败: {validation_result['violations']}"
                )
            
            # 按规格和截面分组优化
            optimization_groups = self._group_by_specification(design_steels, module_steels)
            self.statistics['optimization_groups'] = len(optimization_groups)
            
            # 并行优化各组
            all_solutions = []
            total_groups = len(optimization_groups)
            
            with ThreadPoolExecutor(max_workers=4) as executor:
                future_to_group = {
                    executor.submit(self._optimize_group, group_data): group_key 
                    for group_key, group_data in optimization_groups.items()
                }
                
                completed_groups = 0
                for future in as_completed(future_to_group):
                    group_key = future_to_group[future]
                    try:
                        group_solutions = future.result()
                        all_solutions.extend(group_solutions)
                        completed_groups += 1
                        
                        if progress_callback:
                            progress = (completed_groups / total_groups) * 100
                            progress_callback(progress, f"完成优化组 {group_key}")
                            
                    except Exception as e:
                        logger.error(f"优化组 {group_key} 失败: {str(e)}")
                        continue
            
            # 构建最终结果
            result = self._build_optimization_result(all_solutions, start_time)
            
            logger.info(f"优化完成: 找到{len(all_solutions)}个解决方案, "
                       f"废料率{result.waste_rate:.2f}%, 耗时{result.execution_time:.2f}秒")
            
            return result
            
        except Exception as e:
            logger.error(f"优化过程发生错误: {str(e)}")
            return OptimizationResult(
                solutions=[],
                total_waste_length=0,
                total_cost=0,
                waste_rate=100.0,
                execution_time=time.time() - start_time,
                statistics=self.statistics,
                success=False,
                error_message=str(e)
            )
    
    def _pre_validate_constraints(self, design_steels: List[Dict], 
                                module_steels: List[Dict]) -> Dict[str, Any]:
        """预验证约束条件"""
        violations = []
        warnings = []
        
        # 验证设计钢材
        for design in design_steels:
            validation = self.validator.validate_design_steel(design)
            if not validation['is_valid']:
                violations.extend(validation['violations'])
            warnings.extend(validation.get('warnings', []))
        
        # 验证模块钢材
        for module in module_steels:
            validation = self.validator.validate_module_steel(module)
            if not validation['is_valid']:
                violations.extend(validation['violations'])
            warnings.extend(validation.get('warnings', []))
        
        return {
            'is_valid': len(violations) == 0,
            'violations': violations,
            'warnings': warnings
        }
    
    def _group_by_specification(self, design_steels: List[Dict], 
                              module_steels: List[Dict]) -> Dict[str, Dict]:
        """按规格和截面分组"""
        groups = defaultdict(lambda: {'designs': [], 'modules': []})
        
        # 分组设计钢材
        for design in design_steels:
            key = f"{design['specification']}-{design['cross_section']}"
            groups[key]['designs'].append(design)
        
        # 分组模块钢材
        for module in module_steels:
            key = f"{module['specification']}-{module['cross_section']}"
            if key in groups:  # 只保留有对应设计的模块
                groups[key]['modules'].append(module)
        
        # 移除没有模块的组
        return {k: v for k, v in groups.items() if v['modules']}
    
    def _optimize_group(self, group_data: Dict[str, List]) -> List[OptimizationSolution]:
        """优化单个规格组"""
        designs = group_data['designs']
        modules = group_data['modules']
        
        solutions = []
        
        # 按长度排序 - 设计钢材升序，模块钢材降序
        designs_sorted = sorted(designs, key=lambda x: x['length'])
        modules_sorted = sorted(modules, key=lambda x: x['length'], reverse=True)
        
        # 为每个设计钢材寻找最优模块
        for design in designs_sorted:
            design_solutions = self._find_solutions_for_design(design, modules_sorted)
            solutions.extend(design_solutions)
            
            # 更新模块可用数量
            for solution in design_solutions:
                for module in modules_sorted:
                    if module['id'] == solution.module_steel_id:
                        module['available_quantity'] = module.get('available_quantity', module['quantity']) - 1
                        break
        
        return solutions
    
    def _find_solutions_for_design(self, design: Dict, modules: List[Dict]) -> List[OptimizationSolution]:
        """为单个设计钢材寻找解决方案"""
        required_length = design['length']
        required_quantity = design['quantity']
        max_welding = design.get('max_welding_segments', self.constraints.max_welding_segments if self.constraints else 1)
        
        solutions = []
        remaining_quantity = required_quantity
        
        while remaining_quantity > 0:
            best_solution = None
            best_score = float('inf')
            
            # 尝试直接切割
            for module in modules:
                if (module.get('available_quantity', module['quantity']) <= 0 or 
                    module['length'] < required_length):
                    continue
                
                solution = self._create_direct_cut_solution(design, module, required_length)
                if solution:
                    score = self._calculate_solution_score(solution)
                    if score < best_score:
                        best_score = score
                        best_solution = solution
            
            # 如果允许焊接，尝试焊接方案
            if max_welding > 1 and not best_solution:
                welding_solution = self._find_welding_solution(design, modules, required_length, max_welding)
                if welding_solution:
                    score = self._calculate_solution_score(welding_solution)
                    if score < best_score:
                        best_score = score
                        best_solution = welding_solution
            
            if best_solution:
                solutions.append(best_solution)
                remaining_quantity -= 1
                self.statistics['successful_matches'] += 1
            else:
                # 无法找到解决方案
                logger.warning(f"无法为设计钢材找到解决方案: {design['specification']}-{design['cross_section']} {required_length}mm")
                break
            
            self.statistics['total_iterations'] += 1
        
        return solutions
    
    def _create_direct_cut_solution(self, design: Dict, module: Dict, 
                                  required_length: float) -> Optional[OptimizationSolution]:
        """创建直接切割解决方案"""
        if module['length'] < required_length:
            return None
        
        waste_length = module['length'] - required_length
        
        # 检查废料阈值
        if (self.constraints and waste_length > self.constraints.waste_threshold):
            return None
        
        solution = OptimizationSolution(
            design_steel_id=design['id'],
            module_steel_id=module['id'],
            cut_length=module['length'],
            waste_length=waste_length,
            welding_segments=1
        )
        
        # 验证解决方案
        validation = self.validator.validate_solution(solution.__dict__)
        if not validation['is_valid']:
            self.statistics['constraint_violations'] += 1
            return None
        
        return solution
    
    def _find_welding_solution(self, design: Dict, modules: List[Dict], 
                             required_length: float, max_segments: int) -> Optional[OptimizationSolution]:
        """寻找焊接解决方案"""
        # 简化的焊接算法 - 寻找两段组合
        if max_segments < 2:
            return None
        
        min_segment_length = (self.constraints.min_segment_length 
                            if self.constraints else 100.0)
        
        for i, module1 in enumerate(modules):
            if (module1.get('available_quantity', module1['quantity']) <= 0 or 
                module1['length'] < min_segment_length):
                continue
            
            remaining_length = required_length - module1['length']
            if remaining_length <= 0 or remaining_length < min_segment_length:
                continue
            
            for j, module2 in enumerate(modules[i+1:], i+1):
                if (module2.get('available_quantity', module2['quantity']) <= 0 or 
                    module2['length'] < remaining_length):
                    continue
                
                total_length = module1['length'] + module2['length']
                waste_length = total_length - required_length
                
                if (self.constraints and waste_length > self.constraints.waste_threshold):
                    continue
                
                # 创建焊接解决方案（简化为使用第一个模块）
                solution = OptimizationSolution(
                    design_steel_id=design['id'],
                    module_steel_id=module1['id'],
                    cut_length=total_length,
                    waste_length=waste_length,
                    welding_segments=2,
                    welding_positions=[module1['length']]
                )
                
                # 验证解决方案
                validation = self.validator.validate_solution(solution.__dict__)
                if validation['is_valid']:
                    return solution
        
        return None
    
    def _calculate_solution_score(self, solution: OptimizationSolution) -> float:
        """计算解决方案评分（越低越好）"""
        # 废料惩罚
        waste_penalty = solution.waste_length * 1.0
        
        # 焊接惩罚
        welding_penalty = (solution.welding_segments - 1) * 100.0
        
        # 利用率奖励
        utilization_rate = ((solution.cut_length - solution.waste_length) / solution.cut_length) * 100
        utilization_bonus = (100 - utilization_rate) * 2.0
        
        return waste_penalty + welding_penalty + utilization_bonus
    
    def _build_optimization_result(self, solutions: List[OptimizationSolution], 
                                 start_time: float) -> OptimizationResult:
        """构建优化结果"""
        total_waste_length = sum(s.waste_length for s in solutions)
        total_cut_length = sum(s.cut_length for s in solutions)
        total_cost = sum(s.cost for s in solutions)
        
        waste_rate = (total_waste_length / total_cut_length * 100) if total_cut_length > 0 else 0
        execution_time = time.time() - start_time
        
        # 更新统计信息
        self.statistics.update({
            'total_solutions': len(solutions),
            'total_waste_length': total_waste_length,
            'total_cut_length': total_cut_length,
            'waste_rate': waste_rate,
            'average_utilization': 100 - waste_rate
        })
        
        return OptimizationResult(
            solutions=solutions,
            total_waste_length=total_waste_length,
            total_cost=total_cost,
            waste_rate=waste_rate,
            execution_time=execution_time,
            statistics=self.statistics,
            success=True
        )
    
    def get_optimization_summary(self) -> Dict[str, Any]:
        """获取优化摘要"""
        return {
            'algorithm_version': '3.0.0-python',
            'total_iterations': self.statistics.get('total_iterations', 0),
            'successful_matches': self.statistics.get('successful_matches', 0),
            'constraint_violations': self.statistics.get('constraint_violations', 0),
            'optimization_groups': self.statistics.get('optimization_groups', 0),
            'success_rate': (
                (self.statistics.get('successful_matches', 0) / 
                 max(1, self.statistics.get('total_iterations', 1))) * 100
            )
        }