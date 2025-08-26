# -*- coding: utf-8 -*-
"""
约束服务
提供约束条件的管理和验证功能
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.models.constraint import OptimizationConstraints
from app.core.constraint_validator import ConstraintValidator

logger = logging.getLogger(__name__)


class ConstraintService:
    """约束服务类"""
    
    def __init__(self):
        self.validator = ConstraintValidator()
        self._default_constraints = None
    
    def get_default_constraints(self) -> OptimizationConstraints:
        """获取默认约束条件"""
        if self._default_constraints is None:
            self._default_constraints = self._create_default_constraints()
        return self._default_constraints
    
    def create_constraints(self, constraint_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建约束条件"""
        try:
            # 验证约束数据
            validation_result = self._validate_constraint_data(constraint_data)
            if not validation_result['is_valid']:
                return {
                    'success': False,
                    'error': f"约束数据验证失败: {validation_result['errors']}"
                }
            
            # 创建约束记录
            constraints = OptimizationConstraints(
                name=constraint_data.get('name', f"约束_{datetime.now().strftime('%Y%m%d_%H%M%S')}"),
                description=constraint_data.get('description', ''),
                
                # 基本约束
                min_length=constraint_data.get('min_length', 100.0),
                max_length=constraint_data.get('max_length', 12000.0),
                min_quantity=constraint_data.get('min_quantity', 1),
                max_quantity=constraint_data.get('max_quantity', 10000),
                
                # 焊接约束
                allow_welding=constraint_data.get('allow_welding', True),
                max_welding_segments=constraint_data.get('max_welding_segments', 3),
                min_welding_length=constraint_data.get('min_welding_length', 200.0),
                welding_loss_rate=constraint_data.get('welding_loss_rate', 0.02),
                
                # 材料约束
                allowed_specifications=constraint_data.get('allowed_specifications', []),
                allowed_cross_sections=constraint_data.get('allowed_cross_sections', []),
                allowed_material_grades=constraint_data.get('allowed_material_grades', []),
                
                # 质量约束
                min_quality_score=constraint_data.get('min_quality_score', 0.7),
                max_defect_rate=constraint_data.get('max_defect_rate', 0.05),
                require_quality_certificate=constraint_data.get('require_quality_certificate', False),
                
                # 尺寸约束
                length_tolerance=constraint_data.get('length_tolerance', 5.0),
                cross_section_tolerance=constraint_data.get('cross_section_tolerance', 0.1),
                straightness_tolerance=constraint_data.get('straightness_tolerance', 2.0),
                
                # 数量约束
                batch_size_min=constraint_data.get('batch_size_min', 1),
                batch_size_max=constraint_data.get('batch_size_max', 100),
                total_quantity_limit=constraint_data.get('total_quantity_limit', 50000),
                
                # 成本约束
                max_unit_cost=constraint_data.get('max_unit_cost', 10000.0),
                max_total_cost=constraint_data.get('max_total_cost', 1000000.0),
                cost_optimization_weight=constraint_data.get('cost_optimization_weight', 0.3),
                
                # 环境约束
                max_waste_rate=constraint_data.get('max_waste_rate', 0.15),
                require_recycling=constraint_data.get('require_recycling', True),
                environmental_grade=constraint_data.get('environmental_grade', 'B'),
                
                # 高级约束
                priority_specifications=constraint_data.get('priority_specifications', []),
                exclude_specifications=constraint_data.get('exclude_specifications', []),
                custom_rules=constraint_data.get('custom_rules', {}),
                
                is_active=constraint_data.get('is_active', True),
                created_at=datetime.utcnow()
            )
            
            db.session.add(constraints)
            db.session.commit()
            
            logger.info(f"创建约束条件成功: {constraints.id} - {constraints.name}")
            
            return {
                'success': True,
                'constraint_id': constraints.id,
                'message': '约束条件创建成功'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"创建约束条件数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"创建约束条件发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"创建约束失败: {str(e)}"
            }
    
    def get_constraints(self, constraint_id: int) -> Dict[str, Any]:
        """获取约束条件"""
        try:
            constraints = OptimizationConstraints.query.get(constraint_id)
            if not constraints:
                return {
                    'success': False,
                    'error': f"约束条件 {constraint_id} 不存在"
                }
            
            return {
                'success': True,
                'constraints': constraints.to_dict()
            }
            
        except Exception as e:
            logger.error(f"获取约束条件失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取约束失败: {str(e)}"
            }
    
    def update_constraints(self, constraint_id: int, 
                          constraint_data: Dict[str, Any]) -> Dict[str, Any]:
        """更新约束条件"""
        try:
            constraints = OptimizationConstraints.query.get(constraint_id)
            if not constraints:
                return {
                    'success': False,
                    'error': f"约束条件 {constraint_id} 不存在"
                }
            
            # 验证约束数据
            validation_result = self._validate_constraint_data(constraint_data)
            if not validation_result['is_valid']:
                return {
                    'success': False,
                    'error': f"约束数据验证失败: {validation_result['errors']}"
                }
            
            # 更新约束字段
            for field, value in constraint_data.items():
                if hasattr(constraints, field) and field not in ['id', 'created_at']:
                    setattr(constraints, field, value)
            
            constraints.updated_at = datetime.utcnow()
            db.session.commit()
            
            logger.info(f"更新约束条件成功: {constraint_id}")
            
            return {
                'success': True,
                'message': '约束条件更新成功'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"更新约束条件数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"更新约束条件发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"更新约束失败: {str(e)}"
            }
    
    def delete_constraints(self, constraint_id: int) -> Dict[str, Any]:
        """删除约束条件"""
        try:
            constraints = OptimizationConstraints.query.get(constraint_id)
            if not constraints:
                return {
                    'success': False,
                    'error': f"约束条件 {constraint_id} 不存在"
                }
            
            db.session.delete(constraints)
            db.session.commit()
            
            logger.info(f"删除约束条件成功: {constraint_id}")
            
            return {
                'success': True,
                'message': '约束条件删除成功'
            }
            
        except SQLAlchemyError as e:
            db.session.rollback()
            logger.error(f"删除约束条件数据库错误: {str(e)}")
            return {
                'success': False,
                'error': f"数据库操作失败: {str(e)}"
            }
        except Exception as e:
            logger.error(f"删除约束条件发生错误: {str(e)}")
            return {
                'success': False,
                'error': f"删除约束失败: {str(e)}"
            }
    
    def list_constraints(self, page: int = 1, per_page: int = 20, 
                        active_only: bool = True) -> Dict[str, Any]:
        """获取约束条件列表"""
        try:
            query = OptimizationConstraints.query
            
            if active_only:
                query = query.filter(OptimizationConstraints.is_active == True)
            
            pagination = query.order_by(OptimizationConstraints.created_at.desc()).paginate(
                page=page, per_page=per_page, error_out=False
            )
            
            constraints_list = []
            for constraints in pagination.items:
                constraint_data = {
                    'id': constraints.id,
                    'name': constraints.name,
                    'description': constraints.description,
                    'is_active': constraints.is_active,
                    'created_at': constraints.created_at.isoformat() if constraints.created_at else None,
                    'updated_at': constraints.updated_at.isoformat() if constraints.updated_at else None,
                    'summary': constraints.get_summary()
                }
                constraints_list.append(constraint_data)
            
            return {
                'success': True,
                'constraints': constraints_list,
                'pagination': {
                    'page': pagination.page,
                    'per_page': pagination.per_page,
                    'total': pagination.total,
                    'pages': pagination.pages,
                    'has_prev': pagination.has_prev,
                    'has_next': pagination.has_next
                }
            }
            
        except Exception as e:
            logger.error(f"获取约束条件列表失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取约束列表失败: {str(e)}"
            }
    
    def validate_design_steel(self, design_steel_data: Dict[str, Any], 
                             constraints: OptimizationConstraints) -> Dict[str, Any]:
        """验证设计钢材"""
        try:
            violations = self.validator.validate_design_steel(design_steel_data, constraints)
            
            return {
                'success': True,
                'is_valid': len(violations) == 0,
                'violations': violations
            }
            
        except Exception as e:
            logger.error(f"验证设计钢材失败: {str(e)}")
            return {
                'success': False,
                'error': f"验证失败: {str(e)}"
            }
    
    def validate_module_steel(self, module_steel_data: Dict[str, Any], 
                             constraints: OptimizationConstraints) -> Dict[str, Any]:
        """验证模块钢材"""
        try:
            violations = self.validator.validate_module_steel(module_steel_data, constraints)
            
            return {
                'success': True,
                'is_valid': len(violations) == 0,
                'violations': violations
            }
            
        except Exception as e:
            logger.error(f"验证模块钢材失败: {str(e)}")
            return {
                'success': False,
                'error': f"验证失败: {str(e)}"
            }
    
    def validate_solution(self, solution_data: Dict[str, Any], 
                         constraints: OptimizationConstraints) -> Dict[str, Any]:
        """验证优化解决方案"""
        try:
            violations = self.validator.validate_solution(solution_data, constraints)
            warnings = self.validator.get_solution_warnings(solution_data, constraints)
            
            return {
                'success': True,
                'is_valid': len(violations) == 0,
                'violations': violations,
                'warnings': warnings
            }
            
        except Exception as e:
            logger.error(f"验证解决方案失败: {str(e)}")
            return {
                'success': False,
                'error': f"验证失败: {str(e)}"
            }
    
    def get_constraint_templates(self) -> Dict[str, Any]:
        """获取约束模板"""
        try:
            templates = {
                'basic': {
                    'name': '基本约束模板',
                    'description': '适用于一般钢材优化的基本约束条件',
                    'constraints': {
                        'min_length': 100.0,
                        'max_length': 12000.0,
                        'min_quantity': 1,
                        'max_quantity': 10000,
                        'allow_welding': True,
                        'max_welding_segments': 3,
                        'max_waste_rate': 0.15,
                        'min_quality_score': 0.7
                    }
                },
                'strict': {
                    'name': '严格约束模板',
                    'description': '适用于高质量要求的钢材优化',
                    'constraints': {
                        'min_length': 200.0,
                        'max_length': 10000.0,
                        'min_quantity': 1,
                        'max_quantity': 5000,
                        'allow_welding': False,
                        'max_waste_rate': 0.10,
                        'min_quality_score': 0.9,
                        'require_quality_certificate': True,
                        'length_tolerance': 2.0
                    }
                },
                'economic': {
                    'name': '经济约束模板',
                    'description': '适用于成本优先的钢材优化',
                    'constraints': {
                        'min_length': 50.0,
                        'max_length': 15000.0,
                        'min_quantity': 1,
                        'max_quantity': 20000,
                        'allow_welding': True,
                        'max_welding_segments': 5,
                        'max_waste_rate': 0.20,
                        'min_quality_score': 0.6,
                        'cost_optimization_weight': 0.7
                    }
                }
            }
            
            return {
                'success': True,
                'templates': templates
            }
            
        except Exception as e:
            logger.error(f"获取约束模板失败: {str(e)}")
            return {
                'success': False,
                'error': f"获取模板失败: {str(e)}"
            }
    
    def apply_template(self, template_name: str, 
                      custom_overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """应用约束模板"""
        try:
            templates_result = self.get_constraint_templates()
            if not templates_result['success']:
                return templates_result
            
            templates = templates_result['templates']
            if template_name not in templates:
                return {
                    'success': False,
                    'error': f"模板 {template_name} 不存在"
                }
            
            template = templates[template_name]
            constraint_data = template['constraints'].copy()
            constraint_data['name'] = template['name']
            constraint_data['description'] = template['description']
            
            # 应用自定义覆盖
            if custom_overrides:
                constraint_data.update(custom_overrides)
            
            return self.create_constraints(constraint_data)
            
        except Exception as e:
            logger.error(f"应用约束模板失败: {str(e)}")
            return {
                'success': False,
                'error': f"应用模板失败: {str(e)}"
            }
    
    def _validate_constraint_data(self, constraint_data: Dict[str, Any]) -> Dict[str, Any]:
        """验证约束数据"""
        errors = []
        warnings = []
        
        # 验证数值范围
        numeric_constraints = {
            'min_length': (0, 50000),
            'max_length': (0, 50000),
            'min_quantity': (0, 100000),
            'max_quantity': (0, 100000),
            'max_welding_segments': (1, 10),
            'min_welding_length': (0, 1000),
            'welding_loss_rate': (0, 1),
            'min_quality_score': (0, 1),
            'max_defect_rate': (0, 1),
            'length_tolerance': (0, 100),
            'cross_section_tolerance': (0, 10),
            'straightness_tolerance': (0, 50),
            'max_waste_rate': (0, 1),
            'cost_optimization_weight': (0, 1)
        }
        
        for field, (min_val, max_val) in numeric_constraints.items():
            if field in constraint_data:
                try:
                    value = float(constraint_data[field])
                    if value < min_val or value > max_val:
                        errors.append(f"{field} 值 {value} 超出有效范围 [{min_val}, {max_val}]")
                except (ValueError, TypeError):
                    errors.append(f"{field} 必须是数值类型")
        
        # 验证逻辑一致性
        if 'min_length' in constraint_data and 'max_length' in constraint_data:
            try:
                min_len = float(constraint_data['min_length'])
                max_len = float(constraint_data['max_length'])
                if min_len >= max_len:
                    errors.append("最小长度必须小于最大长度")
            except (ValueError, TypeError):
                pass
        
        if 'min_quantity' in constraint_data and 'max_quantity' in constraint_data:
            try:
                min_qty = int(constraint_data['min_quantity'])
                max_qty = int(constraint_data['max_quantity'])
                if min_qty >= max_qty:
                    errors.append("最小数量必须小于最大数量")
            except (ValueError, TypeError):
                pass
        
        # 验证列表字段
        list_fields = ['allowed_specifications', 'allowed_cross_sections', 
                      'allowed_material_grades', 'priority_specifications', 
                      'exclude_specifications']
        
        for field in list_fields:
            if field in constraint_data:
                if not isinstance(constraint_data[field], list):
                    errors.append(f"{field} 必须是列表类型")
        
        # 验证字典字段
        if 'custom_rules' in constraint_data:
            if not isinstance(constraint_data['custom_rules'], dict):
                errors.append("custom_rules 必须是字典类型")
        
        # 性能警告
        if 'max_quantity' in constraint_data:
            try:
                max_qty = int(constraint_data['max_quantity'])
                if max_qty > 50000:
                    warnings.append("最大数量过大可能影响优化性能")
            except (ValueError, TypeError):
                pass
        
        return {
            'is_valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def _create_default_constraints(self) -> OptimizationConstraints:
        """创建默认约束条件"""
        return OptimizationConstraints(
            name="默认约束",
            description="系统默认约束条件",
            
            # 基本约束
            min_length=100.0,
            max_length=12000.0,
            min_quantity=1,
            max_quantity=10000,
            
            # 焊接约束
            allow_welding=True,
            max_welding_segments=3,
            min_welding_length=200.0,
            welding_loss_rate=0.02,
            
            # 质量约束
            min_quality_score=0.7,
            max_defect_rate=0.05,
            require_quality_certificate=False,
            
            # 尺寸约束
            length_tolerance=5.0,
            cross_section_tolerance=0.1,
            straightness_tolerance=2.0,
            
            # 数量约束
            batch_size_min=1,
            batch_size_max=100,
            total_quantity_limit=50000,
            
            # 成本约束
            max_unit_cost=10000.0,
            max_total_cost=1000000.0,
            cost_optimization_weight=0.3,
            
            # 环境约束
            max_waste_rate=0.15,
            require_recycling=True,
            environmental_grade='B',
            
            # 高级约束
            priority_specifications=[],
            exclude_specifications=[],
            custom_rules={},
            
            is_active=True
        )
    
    def get_service_statistics(self) -> Dict[str, Any]:
        """获取服务统计信息"""
        try:
            total_constraints = OptimizationConstraints.query.count()
            active_constraints = OptimizationConstraints.query.filter_by(is_active=True).count()
            
            return {
                'total_constraints': total_constraints,
                'active_constraints': active_constraints,
                'available_templates': len(self.get_constraint_templates()['templates'])
            }
            
        except Exception as e:
            logger.error(f"获取服务统计信息失败: {str(e)}")
            return {
                'error': f"获取统计信息失败: {str(e)}"
            }