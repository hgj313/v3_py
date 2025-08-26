# -*- coding: utf-8 -*-
"""
约束验证器
负责验证钢材数据和优化解决方案是否符合约束条件
"""

import logging
from typing import Dict, List, Any, Optional
from app.models.constraint import OptimizationConstraints

logger = logging.getLogger(__name__)


class ConstraintValidator:
    """约束条件验证器"""
    
    def __init__(self, constraints: OptimizationConstraints = None):
        self.constraints = constraints or self._get_default_constraints()
        
    def _get_default_constraints(self) -> OptimizationConstraints:
        """获取默认约束条件"""
        # 返回默认约束，实际应用中可从配置或数据库获取
        return OptimizationConstraints(
            name='默认约束条件',
            description='系统默认的优化约束条件',
            waste_threshold=50.0,
            expected_loss_rate=5.0,
            time_limit=30000,
            max_welding_segments=3,
            min_segment_length=100.0,
            welding_cost_per_joint=50.0,
            min_quality_grade='B',
            max_defect_rate=2.0,
            min_length=50.0,
            max_length=12000.0,
            length_tolerance=5.0,
            min_utilization_rate=85.0,
            scenario='default',
            is_active=True,
            is_default=True
        )
    
    def validate_design_steel(self, design_steel: Dict[str, Any]) -> Dict[str, Any]:
        """验证设计钢材"""
        violations = []
        warnings = []
        
        try:
            # 基本字段验证
            required_fields = ['specification', 'cross_section', 'length', 'quantity']
            for field in required_fields:
                if field not in design_steel or design_steel[field] is None:
                    violations.append(f"缺少必需字段: {field}")
            
            if violations:
                return {'is_valid': False, 'violations': violations, 'warnings': warnings}
            
            # 长度验证
            length = float(design_steel['length'])
            if length <= 0:
                violations.append("长度必须大于0")
            elif length < self.constraints.min_segment_length:
                warnings.append(f"长度 {length}mm 小于建议最小长度 {self.constraints.min_segment_length}mm")
            elif length > 12000:  # 常见最大长度限制
                warnings.append(f"长度 {length}mm 超过常见最大长度限制")
            
            # 数量验证
            quantity = int(design_steel['quantity'])
            if quantity <= 0:
                violations.append("数量必须大于0")
            elif quantity > self.constraints.max_quantity_per_batch:
                violations.append(f"数量 {quantity} 超过批次最大限制 {self.constraints.max_quantity_per_batch}")
            
            # 规格验证
            specification = design_steel['specification']
            if not self._validate_specification(specification):
                warnings.append(f"规格 {specification} 可能不是标准规格")
            
            # 截面验证
            cross_section = design_steel['cross_section']
            if not self._validate_cross_section(cross_section):
                warnings.append(f"截面 {cross_section} 可能不是标准截面")
            
            # 材质等级验证
            if 'material_grade' in design_steel:
                material_grade = design_steel['material_grade']
                if not self._validate_material_grade(material_grade):
                    violations.append(f"材质等级 {material_grade} 不符合要求")
            
            # 质量要求验证
            if 'quality_requirements' in design_steel:
                quality_reqs = design_steel['quality_requirements']
                if isinstance(quality_reqs, list):
                    for req in quality_reqs:
                        if req not in self.constraints.quality_requirements:
                            warnings.append(f"质量要求 {req} 不在标准要求列表中")
            
            # 成本验证
            if 'unit_price' in design_steel:
                unit_price = float(design_steel['unit_price'])
                if unit_price > self.constraints.max_cost_per_unit:
                    warnings.append(f"单价 {unit_price} 超过最大成本限制 {self.constraints.max_cost_per_unit}")
            
        except (ValueError, TypeError) as e:
            violations.append(f"数据类型错误: {str(e)}")
        except Exception as e:
            violations.append(f"验证过程发生错误: {str(e)}")
        
        return {
            'is_valid': len(violations) == 0,
            'violations': violations,
            'warnings': warnings
        }
    
    def validate_module_steel(self, module_steel: Dict[str, Any]) -> Dict[str, Any]:
        """验证模块钢材"""
        violations = []
        warnings = []
        
        try:
            # 基本字段验证
            required_fields = ['specification', 'cross_section', 'length', 'quantity']
            for field in required_fields:
                if field not in module_steel or module_steel[field] is None:
                    violations.append(f"缺少必需字段: {field}")
            
            if violations:
                return {'is_valid': False, 'violations': violations, 'warnings': warnings}
            
            # 长度验证
            length = float(module_steel['length'])
            if length <= 0:
                violations.append("长度必须大于0")
            elif length < self.constraints.min_segment_length:
                warnings.append(f"长度 {length}mm 小于建议最小长度")
            
            # 数量验证
            quantity = int(module_steel['quantity'])
            if quantity <= 0:
                violations.append("数量必须大于0")
            
            # 可用数量验证
            if 'available_quantity' in module_steel:
                available_quantity = int(module_steel['available_quantity'])
                if available_quantity < 0:
                    violations.append("可用数量不能为负数")
                elif available_quantity > quantity:
                    warnings.append("可用数量超过总数量")
            
            # 库存状态验证
            if 'status' in module_steel:
                status = module_steel['status']
                valid_statuses = ['available', 'reserved', 'used', 'waste']
                if status not in valid_statuses:
                    violations.append(f"无效的状态: {status}")
            
            # 位置验证
            if 'location' in module_steel:
                location = module_steel['location']
                if not location or len(location.strip()) == 0:
                    warnings.append("位置信息为空")
            
            # 质量等级验证
            if 'quality_grade' in module_steel:
                quality_grade = module_steel['quality_grade']
                valid_grades = ['A', 'B', 'C', 'D']
                if quality_grade not in valid_grades:
                    warnings.append(f"质量等级 {quality_grade} 不在标准等级中")
            
            # 环境条件验证
            if 'storage_environment' in module_steel:
                environment = module_steel['storage_environment']
                if environment not in self.constraints.environment_conditions:
                    warnings.append(f"存储环境 {environment} 不在允许条件中")
            
        except (ValueError, TypeError) as e:
            violations.append(f"数据类型错误: {str(e)}")
        except Exception as e:
            violations.append(f"验证过程发生错误: {str(e)}")
        
        return {
            'is_valid': len(violations) == 0,
            'violations': violations,
            'warnings': warnings
        }
    
    def validate_solution(self, solution: Dict[str, Any]) -> Dict[str, Any]:
        """验证优化解决方案"""
        violations = []
        warnings = []
        
        try:
            # 基本字段验证
            required_fields = ['design_steel_id', 'module_steel_id', 'cut_length', 'waste_length']
            for field in required_fields:
                if field not in solution or solution[field] is None:
                    violations.append(f"缺少必需字段: {field}")
            
            if violations:
                return {'is_valid': False, 'violations': violations, 'warnings': warnings}
            
            # 长度验证
            cut_length = float(solution['cut_length'])
            waste_length = float(solution['waste_length'])
            
            if cut_length <= 0:
                violations.append("切割长度必须大于0")
            
            if waste_length < 0:
                violations.append("废料长度不能为负数")
            
            # 废料率验证
            if cut_length > 0:
                waste_rate = (waste_length / cut_length) * 100
                if waste_rate > self.constraints.max_waste_rate:
                    violations.append(f"废料率 {waste_rate:.2f}% 超过最大限制 {self.constraints.max_waste_rate}%")
                
                # 利用率验证
                utilization_rate = ((cut_length - waste_length) / cut_length) * 100
                if utilization_rate < self.constraints.min_utilization_rate:
                    warnings.append(f"利用率 {utilization_rate:.2f}% 低于建议最小值 {self.constraints.min_utilization_rate}%")
            
            # 焊接段数验证
            welding_segments = solution.get('welding_segments', 1)
            if welding_segments > self.constraints.max_welding_segments:
                violations.append(f"焊接段数 {welding_segments} 超过最大限制 {self.constraints.max_welding_segments}")
            
            if welding_segments > 1 and not self.constraints.welding_allowed:
                violations.append("当前约束不允许焊接")
            
            # 焊接位置验证
            if 'welding_positions' in solution and solution['welding_positions']:
                welding_positions = solution['welding_positions']
                if len(welding_positions) != welding_segments - 1:
                    violations.append("焊接位置数量与焊接段数不匹配")
                
                # 验证每个焊接位置
                for i, pos in enumerate(welding_positions):
                    if pos <= 0 or pos >= cut_length:
                        violations.append(f"焊接位置 {i+1} 超出有效范围")
            
            # 废料阈值验证
            if waste_length > self.constraints.waste_threshold:
                warnings.append(f"废料长度 {waste_length}mm 超过阈值 {self.constraints.waste_threshold}mm")
            
            # 质量评分验证
            if 'quality_score' in solution:
                quality_score = float(solution['quality_score'])
                if quality_score < 0 or quality_score > 100:
                    warnings.append("质量评分应在0-100范围内")
            
            # 成本验证
            if 'cost' in solution:
                cost = float(solution['cost'])
                if cost < 0:
                    violations.append("成本不能为负数")
            
        except (ValueError, TypeError) as e:
            violations.append(f"数据类型错误: {str(e)}")
        except Exception as e:
            violations.append(f"验证过程发生错误: {str(e)}")
        
        return {
            'is_valid': len(violations) == 0,
            'violations': violations,
            'warnings': warnings
        }
    
    def validate_batch_constraints(self, solutions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """验证批次约束"""
        violations = []
        warnings = []
        
        try:
            if not solutions:
                return {'is_valid': True, 'violations': [], 'warnings': []}
            
            # 批次大小验证
            if len(solutions) > self.constraints.max_quantity_per_batch:
                violations.append(f"批次大小 {len(solutions)} 超过最大限制 {self.constraints.max_quantity_per_batch}")
            
            # 总废料率验证
            total_cut_length = sum(float(s.get('cut_length', 0)) for s in solutions)
            total_waste_length = sum(float(s.get('waste_length', 0)) for s in solutions)
            
            if total_cut_length > 0:
                batch_waste_rate = (total_waste_length / total_cut_length) * 100
                if batch_waste_rate > self.constraints.max_waste_rate:
                    violations.append(f"批次废料率 {batch_waste_rate:.2f}% 超过最大限制 {self.constraints.max_waste_rate}%")
            
            # 焊接统计
            welding_solutions = [s for s in solutions if s.get('welding_segments', 1) > 1]
            if welding_solutions:
                welding_rate = (len(welding_solutions) / len(solutions)) * 100
                if welding_rate > 50:  # 焊接比例过高警告
                    warnings.append(f"焊接解决方案比例 {welding_rate:.1f}% 较高，可能影响质量")
            
            # 成本统计
            total_cost = sum(float(s.get('cost', 0)) for s in solutions)
            if total_cost > 0:
                avg_cost = total_cost / len(solutions)
                if avg_cost > self.constraints.max_cost_per_unit:
                    warnings.append(f"平均成本 {avg_cost:.2f} 超过单位成本限制")
            
        except Exception as e:
            violations.append(f"批次验证过程发生错误: {str(e)}")
        
        return {
            'is_valid': len(violations) == 0,
            'violations': violations,
            'warnings': warnings
        }
    
    def _validate_specification(self, specification: str) -> bool:
        """验证规格是否为标准规格"""
        # 简化的规格验证，实际应用中可以更复杂
        standard_specs = [
            'H100', 'H125', 'H150', 'H175', 'H200', 'H250', 'H300', 'H350', 'H400',
            'I10', 'I12', 'I14', 'I16', 'I18', 'I20', 'I22', 'I25', 'I28', 'I32',
            'L50', 'L63', 'L75', 'L90', 'L100', 'L125', 'L140', 'L160', 'L180', 'L200'
        ]
        return any(spec in specification for spec in standard_specs)
    
    def _validate_cross_section(self, cross_section: str) -> bool:
        """验证截面是否为标准截面"""
        # 简化的截面验证
        return len(cross_section) > 0 and 'x' in cross_section
    
    def _validate_material_grade(self, material_grade: str) -> bool:
        """验证材质等级"""
        standard_grades = ['Q235', 'Q345', 'Q390', 'Q420', 'Q460', '16Mn', '20MnSi']
        return material_grade in standard_grades
    
    def get_constraint_summary(self) -> Dict[str, Any]:
        """获取约束条件摘要"""
        return {
            'max_waste_rate': self.constraints.max_waste_rate,
            'min_utilization_rate': self.constraints.min_utilization_rate,
            'max_welding_segments': self.constraints.max_welding_segments,
            'min_segment_length': self.constraints.min_segment_length,
            'waste_threshold': self.constraints.waste_threshold,
            'welding_allowed': self.constraints.welding_allowed,
            'max_quantity_per_batch': self.constraints.max_quantity_per_batch,
            'quality_requirements': self.constraints.quality_requirements,
            'environment_conditions': self.constraints.environment_conditions
        }