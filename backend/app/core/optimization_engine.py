# -*- coding: utf-8 -*-
"""
优化引擎
统一管理和协调各种优化算法和策略
"""

import time
import logging
from typing import Dict, List, Any, Optional, Callable
from enum import Enum
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, Future

from app.core.optimizer import SteelOptimizerV3, OptimizationResult
from app.core.constraint_validator import ConstraintValidator
from app.models.constraint import OptimizationConstraints

logger = logging.getLogger(__name__)


class OptimizationStrategy(Enum):
    """优化策略枚举"""
    GREEDY = "greedy"  # 贪心算法
    GENETIC = "genetic"  # 遗传算法
    SIMULATED_ANNEALING = "simulated_annealing"  # 模拟退火
    HYBRID = "hybrid"  # 混合策略
    ADAPTIVE = "adaptive"  # 自适应策略


class OptimizationPriority(Enum):
    """优化优先级"""
    COST = "cost"  # 成本优先
    WASTE = "waste"  # 废料最小化
    QUALITY = "quality"  # 质量优先
    SPEED = "speed"  # 速度优先
    BALANCED = "balanced"  # 平衡策略


@dataclass
class OptimizationConfig:
    """优化配置"""
    strategy: OptimizationStrategy = OptimizationStrategy.GREEDY
    priority: OptimizationPriority = OptimizationPriority.BALANCED
    max_iterations: int = 1000
    timeout_seconds: int = 300
    parallel_workers: int = 4
    enable_caching: bool = True
    enable_progress_callback: bool = True
    quality_threshold: float = 80.0
    convergence_threshold: float = 0.01
    

@dataclass
class OptimizationProgress:
    """优化进度信息"""
    current_iteration: int = 0
    total_iterations: int = 0
    progress_percentage: float = 0.0
    current_best_score: float = float('inf')
    elapsed_time: float = 0.0
    estimated_remaining_time: float = 0.0
    status_message: str = ""
    

class OptimizationEngine:
    """优化引擎 - 统一的优化算法管理器"""
    
    def __init__(self, constraints: OptimizationConstraints = None, 
                 config: OptimizationConfig = None):
        self.constraints = constraints
        self.config = config or OptimizationConfig()
        self.validator = ConstraintValidator(constraints)
        self.optimizer = SteelOptimizerV3(constraints)
        
        # 缓存和状态管理
        self._cache = {} if self.config.enable_caching else None
        self._active_tasks = {}
        self._task_counter = 0
        
        logger.info(f"优化引擎初始化完成 - 策略: {self.config.strategy.value}, 优先级: {self.config.priority.value}")
    
    def optimize(self, design_steels: List[Dict[str, Any]], 
                module_steels: List[Dict[str, Any]],
                progress_callback: Optional[Callable[[OptimizationProgress], None]] = None) -> OptimizationResult:
        """执行优化"""
        task_id = self._generate_task_id()
        start_time = time.time()
        
        try:
            logger.info(f"开始优化任务 {task_id} - {len(design_steels)}个设计钢材, {len(module_steels)}个模块钢材")
            
            # 检查缓存
            cache_key = self._generate_cache_key(design_steels, module_steels)
            if self._cache and cache_key in self._cache:
                logger.info(f"从缓存获取优化结果: {cache_key}")
                return self._cache[cache_key]
            
            # 预处理和验证
            preprocessed_data = self._preprocess_data(design_steels, module_steels)
            if not preprocessed_data['is_valid']:
                return OptimizationResult(
                    solutions=[],
                    total_waste_length=0,
                    total_cost=0,
                    waste_rate=100.0,
                    execution_time=time.time() - start_time,
                    statistics={'error': 'Data preprocessing failed'},
                    success=False,
                    error_message=f"数据预处理失败: {preprocessed_data['error']}"
                )
            
            # 创建进度回调包装器
            internal_progress_callback = None
            if progress_callback and self.config.enable_progress_callback:
                internal_progress_callback = self._create_progress_wrapper(
                    progress_callback, task_id, start_time
                )
            
            # 根据策略选择优化算法
            result = self._execute_optimization_strategy(
                preprocessed_data['design_steels'],
                preprocessed_data['module_steels'],
                internal_progress_callback
            )
            
            # 后处理结果
            final_result = self._postprocess_result(result, task_id)
            
            # 缓存结果
            if self._cache and final_result.success:
                self._cache[cache_key] = final_result
            
            logger.info(f"优化任务 {task_id} 完成 - 成功: {final_result.success}, "
                       f"解决方案数: {len(final_result.solutions)}, 耗时: {final_result.execution_time:.2f}秒")
            
            return final_result
            
        except Exception as e:
            logger.error(f"优化任务 {task_id} 发生错误: {str(e)}")
            return OptimizationResult(
                solutions=[],
                total_waste_length=0,
                total_cost=0,
                waste_rate=100.0,
                execution_time=time.time() - start_time,
                statistics={'error': str(e)},
                success=False,
                error_message=f"优化过程发生错误: {str(e)}"
            )
        finally:
            # 清理任务状态
            if task_id in self._active_tasks:
                del self._active_tasks[task_id]
    
    def optimize_async(self, design_steels: List[Dict[str, Any]], 
                      module_steels: List[Dict[str, Any]],
                      progress_callback: Optional[Callable[[OptimizationProgress], None]] = None) -> Future:
        """异步执行优化"""
        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(self.optimize, design_steels, module_steels, progress_callback)
        
        task_id = self._generate_task_id()
        self._active_tasks[task_id] = {
            'future': future,
            'executor': executor,
            'start_time': time.time(),
            'status': 'running'
        }
        
        return future
    
    def get_optimization_status(self, task_id: str) -> Dict[str, Any]:
        """获取优化任务状态"""
        if task_id not in self._active_tasks:
            return {'status': 'not_found', 'message': '任务不存在'}
        
        task = self._active_tasks[task_id]
        future = task['future']
        
        if future.done():
            try:
                result = future.result()
                return {
                    'status': 'completed',
                    'success': result.success,
                    'execution_time': result.execution_time,
                    'solutions_count': len(result.solutions),
                    'waste_rate': result.waste_rate
                }
            except Exception as e:
                return {
                    'status': 'failed',
                    'error': str(e)
                }
        else:
            elapsed_time = time.time() - task['start_time']
            return {
                'status': 'running',
                'elapsed_time': elapsed_time,
                'estimated_remaining': max(0, self.config.timeout_seconds - elapsed_time)
            }
    
    def cancel_optimization(self, task_id: str) -> bool:
        """取消优化任务"""
        if task_id not in self._active_tasks:
            return False
        
        task = self._active_tasks[task_id]
        future = task['future']
        executor = task['executor']
        
        try:
            future.cancel()
            executor.shutdown(wait=False)
            task['status'] = 'cancelled'
            return True
        except Exception as e:
            logger.error(f"取消任务 {task_id} 失败: {str(e)}")
            return False
    
    def _preprocess_data(self, design_steels: List[Dict], 
                        module_steels: List[Dict]) -> Dict[str, Any]:
        """数据预处理"""
        try:
            # 数据清洗和标准化
            cleaned_designs = []
            for design in design_steels:
                # 标准化字段
                cleaned_design = {
                    'id': design.get('id'),
                    'specification': str(design.get('specification', '')).strip(),
                    'cross_section': str(design.get('cross_section', '')).strip(),
                    'length': float(design.get('length', 0)),
                    'quantity': int(design.get('quantity', 0)),
                    'material_grade': design.get('material_grade', 'Q235'),
                    'unit_price': float(design.get('unit_price', 0)),
                    'quality_requirements': design.get('quality_requirements', ['standard'])
                }
                
                # 验证数据
                validation = self.validator.validate_design_steel(cleaned_design)
                if validation['is_valid']:
                    cleaned_designs.append(cleaned_design)
                else:
                    logger.warning(f"设计钢材验证失败: {validation['violations']}")
            
            cleaned_modules = []
            for module in module_steels:
                cleaned_module = {
                    'id': module.get('id'),
                    'specification': str(module.get('specification', '')).strip(),
                    'cross_section': str(module.get('cross_section', '')).strip(),
                    'length': float(module.get('length', 0)),
                    'quantity': int(module.get('quantity', 0)),
                    'available_quantity': int(module.get('available_quantity', module.get('quantity', 0))),
                    'material_grade': module.get('material_grade', 'Q235'),
                    'unit_price': float(module.get('unit_price', 0)),
                    'location': module.get('location', ''),
                    'status': module.get('status', 'available')
                }
                
                validation = self.validator.validate_module_steel(cleaned_module)
                if validation['is_valid']:
                    cleaned_modules.append(cleaned_module)
                else:
                    logger.warning(f"模块钢材验证失败: {validation['violations']}")
            
            if not cleaned_designs:
                return {'is_valid': False, 'error': '没有有效的设计钢材数据'}
            
            if not cleaned_modules:
                return {'is_valid': False, 'error': '没有有效的模块钢材数据'}
            
            return {
                'is_valid': True,
                'design_steels': cleaned_designs,
                'module_steels': cleaned_modules
            }
            
        except Exception as e:
            return {'is_valid': False, 'error': str(e)}
    
    def _execute_optimization_strategy(self, design_steels: List[Dict], 
                                     module_steels: List[Dict],
                                     progress_callback: Optional[Callable] = None) -> OptimizationResult:
        """根据策略执行优化"""
        if self.config.strategy == OptimizationStrategy.GREEDY:
            return self.optimizer.optimize(design_steels, module_steels, progress_callback)
        
        elif self.config.strategy == OptimizationStrategy.ADAPTIVE:
            # 自适应策略：根据数据规模选择算法
            total_items = len(design_steels) + len(module_steels)
            if total_items < 100:
                return self.optimizer.optimize(design_steels, module_steels, progress_callback)
            else:
                # 对于大规模数据，可以实现更复杂的算法
                logger.info("使用自适应策略处理大规模数据")
                return self.optimizer.optimize(design_steels, module_steels, progress_callback)
        
        else:
            # 其他策略的占位符实现
            logger.warning(f"策略 {self.config.strategy.value} 尚未完全实现，使用默认贪心算法")
            return self.optimizer.optimize(design_steels, module_steels, progress_callback)
    
    def _postprocess_result(self, result: OptimizationResult, task_id: str) -> OptimizationResult:
        """后处理优化结果"""
        try:
            # 添加任务信息
            result.statistics['task_id'] = task_id
            result.statistics['strategy'] = self.config.strategy.value
            result.statistics['priority'] = self.config.priority.value
            
            # 质量评估
            if result.success and result.solutions:
                quality_score = self._calculate_solution_quality(result)
                result.statistics['quality_score'] = quality_score
                
                # 质量阈值检查
                if quality_score < self.config.quality_threshold:
                    result.statistics['quality_warning'] = f"解决方案质量 {quality_score:.1f} 低于阈值 {self.config.quality_threshold}"
            
            # 性能统计
            if result.execution_time > self.config.timeout_seconds * 0.8:
                result.statistics['performance_warning'] = "优化时间接近超时限制"
            
            return result
            
        except Exception as e:
            logger.error(f"后处理结果时发生错误: {str(e)}")
            return result
    
    def _calculate_solution_quality(self, result: OptimizationResult) -> float:
        """计算解决方案质量评分"""
        if not result.solutions:
            return 0.0
        
        # 基于多个指标计算质量评分
        waste_score = max(0, 100 - result.waste_rate * 2)  # 废料率越低分数越高
        utilization_score = 100 - result.waste_rate  # 利用率评分
        
        # 焊接惩罚
        welding_solutions = sum(1 for s in result.solutions if s.welding_segments > 1)
        welding_penalty = (welding_solutions / len(result.solutions)) * 20
        
        # 综合评分
        quality_score = (waste_score * 0.4 + utilization_score * 0.4) - welding_penalty
        return max(0, min(100, quality_score))
    
    def _create_progress_wrapper(self, callback: Callable, task_id: str, 
                               start_time: float) -> Callable:
        """创建进度回调包装器"""
        def wrapped_callback(progress: float, message: str = ""):
            try:
                elapsed_time = time.time() - start_time
                estimated_total = elapsed_time / (progress / 100) if progress > 0 else 0
                remaining_time = max(0, estimated_total - elapsed_time)
                
                progress_info = OptimizationProgress(
                    current_iteration=int(progress),
                    total_iterations=100,
                    progress_percentage=progress,
                    elapsed_time=elapsed_time,
                    estimated_remaining_time=remaining_time,
                    status_message=message
                )
                
                callback(progress_info)
                
            except Exception as e:
                logger.error(f"进度回调执行失败: {str(e)}")
        
        return wrapped_callback
    
    def _generate_task_id(self) -> str:
        """生成任务ID"""
        self._task_counter += 1
        return f"opt_{int(time.time())}_{self._task_counter}"
    
    def _generate_cache_key(self, design_steels: List[Dict], 
                          module_steels: List[Dict]) -> str:
        """生成缓存键"""
        import hashlib
        import json
        
        # 简化的缓存键生成
        data = {
            'designs': len(design_steels),
            'modules': len(module_steels),
            'strategy': self.config.strategy.value,
            'priority': self.config.priority.value
        }
        
        return hashlib.md5(json.dumps(data, sort_keys=True).encode()).hexdigest()
    
    def get_engine_statistics(self) -> Dict[str, Any]:
        """获取引擎统计信息"""
        return {
            'strategy': self.config.strategy.value,
            'priority': self.config.priority.value,
            'active_tasks': len(self._active_tasks),
            'cache_size': len(self._cache) if self._cache else 0,
            'total_tasks_processed': self._task_counter,
            'configuration': {
                'max_iterations': self.config.max_iterations,
                'timeout_seconds': self.config.timeout_seconds,
                'parallel_workers': self.config.parallel_workers,
                'enable_caching': self.config.enable_caching
            }
        }
    
    def clear_cache(self) -> None:
        """清空缓存"""
        if self._cache:
            self._cache.clear()
            logger.info("优化引擎缓存已清空")
    
    def update_config(self, new_config: OptimizationConfig) -> None:
        """更新配置"""
        self.config = new_config
        logger.info(f"优化引擎配置已更新 - 策略: {self.config.strategy.value}, 优先级: {self.config.priority.value}")