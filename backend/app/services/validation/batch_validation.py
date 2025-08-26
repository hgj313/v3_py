# -*- coding: utf-8 -*-
"""
批量验证服务
提供批量数据验证功能
"""

import logging
from typing import Dict, List, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

from .steel_validation import SteelValidationService
from .remainder_validation import RemainderValidationService
from .task_validation import TaskValidationService
from .constraint_validation import ConstraintValidationService

logger = logging.getLogger(__name__)


class BatchValidationService:
    """批量验证服务类"""
    
    def __init__(self):
        self.steel_validator = SteelValidationService()
        self.remainder_validator = RemainderValidationService()
        self.task_validator = TaskValidationService()
        self.constraint_validator = ConstraintValidationService()
    
    def validate_batch_data(self, data_list: List[Dict[str, Any]], data_type: str, 
                           parallel: bool = True, max_workers: int = 4) -> Dict[str, Any]:
        """批量验证数据"""
        start_time = time.time()
        
        try:
            if not isinstance(data_list, list):
                return {
                    'valid': False,
                    'total_count': 0,
                    'valid_count': 0,
                    'error_count': 0,
                    'warning_count': 0,
                    'results': [],
                    'summary': {'errors': ['数据必须是列表格式'], 'warnings': []},
                    'processing_time': 0
                }
            
            if len(data_list) == 0:
                return {
                    'valid': True,
                    'total_count': 0,
                    'valid_count': 0,
                    'error_count': 0,
                    'warning_count': 0,
                    'results': [],
                    'summary': {'errors': [], 'warnings': ['没有数据需要验证']},
                    'processing_time': time.time() - start_time
                }
            
            # 选择验证器
            validator_func = self._get_validator_function(data_type)
            if not validator_func:
                return {
                    'valid': False,
                    'total_count': len(data_list),
                    'valid_count': 0,
                    'error_count': len(data_list),
                    'warning_count': 0,
                    'results': [],
                    'summary': {'errors': [f'不支持的数据类型: {data_type}'], 'warnings': []},
                    'processing_time': time.time() - start_time
                }
            
            # 执行验证
            if parallel and len(data_list) > 10:  # 数据量大时使用并行处理
                results = self._validate_parallel(data_list, validator_func, max_workers)
            else:
                results = self._validate_sequential(data_list, validator_func)
            
            # 统计结果
            summary = self._generate_batch_summary(results, data_type)
            
            processing_time = time.time() - start_time
            
            return {
                'valid': summary['error_count'] == 0,
                'total_count': summary['total_count'],
                'valid_count': summary['valid_count'],
                'error_count': summary['error_count'],
                'warning_count': summary['warning_count'],
                'results': results,
                'summary': {
                    'errors': summary['common_errors'],
                    'warnings': summary['common_warnings']
                },
                'processing_time': processing_time
            }
            
        except Exception as e:
            logger.error(f"批量验证失败: {str(e)}")
            return {
                'valid': False,
                'total_count': len(data_list) if isinstance(data_list, list) else 0,
                'valid_count': 0,
                'error_count': len(data_list) if isinstance(data_list, list) else 0,
                'warning_count': 0,
                'results': [],
                'summary': {'errors': [f'批量验证过程出错: {str(e)}'], 'warnings': []},
                'processing_time': time.time() - start_time
            }
    
    def _get_validator_function(self, data_type: str):
        """获取验证器函数"""
        validators = {
            'design_steel': self.steel_validator.validate_design_steel,
            'module_steel': self.steel_validator.validate_module_steel,
            'remainder': self.remainder_validator.validate_remainder,
            'optimization_task': self.task_validator.validate_optimization_task
        }
        return validators.get(data_type)
    
    def _validate_sequential(self, data_list: List[Dict[str, Any]], validator_func) -> List[Dict[str, Any]]:
        """顺序验证"""
        results = []
        
        for i, data in enumerate(data_list):
            try:
                result = validator_func(data)
                result['index'] = i
                result['data_id'] = data.get('id', f'item_{i}')
                results.append(result)
            except Exception as e:
                logger.warning(f"验证第 {i+1} 项数据失败: {str(e)}")
                results.append({
                    'index': i,
                    'data_id': data.get('id', f'item_{i}'),
                    'valid': False,
                    'errors': [f'验证过程出错: {str(e)}'],
                    'warnings': []
                })
        
        return results
    
    def _validate_parallel(self, data_list: List[Dict[str, Any]], validator_func, max_workers: int) -> List[Dict[str, Any]]:
        """并行验证"""
        results = [None] * len(data_list)
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交任务
            future_to_index = {
                executor.submit(self._validate_single_item, data, i, validator_func): i
                for i, data in enumerate(data_list)
            }
            
            # 收集结果
            for future in as_completed(future_to_index):
                index = future_to_index[future]
                try:
                    result = future.result()
                    results[index] = result
                except Exception as e:
                    logger.warning(f"并行验证第 {index+1} 项数据失败: {str(e)}")
                    results[index] = {
                        'index': index,
                        'data_id': data_list[index].get('id', f'item_{index}'),
                        'valid': False,
                        'errors': [f'验证过程出错: {str(e)}'],
                        'warnings': []
                    }
        
        return results
    
    def _validate_single_item(self, data: Dict[str, Any], index: int, validator_func) -> Dict[str, Any]:
        """验证单个数据项"""
        try:
            result = validator_func(data)
            result['index'] = index
            result['data_id'] = data.get('id', f'item_{index}')
            return result
        except Exception as e:
            return {
                'index': index,
                'data_id': data.get('id', f'item_{index}'),
                'valid': False,
                'errors': [f'验证过程出错: {str(e)}'],
                'warnings': []
            }
    
    def _generate_batch_summary(self, results: List[Dict[str, Any]], data_type: str) -> Dict[str, Any]:
        """生成批量验证摘要"""
        total_count = len(results)
        valid_count = sum(1 for r in results if r.get('valid', False))
        error_count = total_count - valid_count
        
        # 统计警告数量
        warning_count = 0
        for result in results:
            if 'warnings' in result and result['warnings']:
                warning_count += len(result['warnings'])
        
        # 收集常见错误和警告
        all_errors = []
        all_warnings = []
        
        for result in results:
            if 'errors' in result:
                all_errors.extend(result['errors'])
            if 'warnings' in result:
                all_warnings.extend(result['warnings'])
        
        # 统计错误和警告频率
        error_counts = {}
        warning_counts = {}
        
        for error in all_errors:
            error_counts[error] = error_counts.get(error, 0) + 1
        
        for warning in all_warnings:
            warning_counts[warning] = warning_counts.get(warning, 0) + 1
        
        # 获取最常见的错误和警告
        common_errors = sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        common_warnings = sorted(warning_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        # 格式化常见问题
        formatted_errors = []
        for error, count in common_errors:
            if count > 1:
                formatted_errors.append(f"{error} (出现 {count} 次)")
            else:
                formatted_errors.append(error)
        
        formatted_warnings = []
        for warning, count in common_warnings:
            if count > 1:
                formatted_warnings.append(f"{warning} (出现 {count} 次)")
            else:
                formatted_warnings.append(warning)
        
        return {
            'total_count': total_count,
            'valid_count': valid_count,
            'error_count': error_count,
            'warning_count': warning_count,
            'success_rate': (valid_count / total_count * 100) if total_count > 0 else 0,
            'common_errors': formatted_errors,
            'common_warnings': formatted_warnings
        }
    
    def get_validation_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """获取验证摘要"""
        try:
            if not results:
                return {
                    'total_items': 0,
                    'valid_items': 0,
                    'invalid_items': 0,
                    'success_rate': 0,
                    'error_types': {},
                    'warning_types': {},
                    'recommendations': []
                }
            
            total_items = len(results)
            valid_items = sum(1 for r in results if r.get('valid', False))
            invalid_items = total_items - valid_items
            success_rate = (valid_items / total_items * 100) if total_items > 0 else 0
            
            # 统计错误和警告类型
            error_types = {}
            warning_types = {}
            
            for result in results:
                if 'errors' in result:
                    for error in result['errors']:
                        # 提取错误类型（简化）
                        error_type = self._extract_error_type(error)
                        error_types[error_type] = error_types.get(error_type, 0) + 1
                
                if 'warnings' in result:
                    for warning in result['warnings']:
                        # 提取警告类型（简化）
                        warning_type = self._extract_warning_type(warning)
                        warning_types[warning_type] = warning_types.get(warning_type, 0) + 1
            
            # 生成建议
            recommendations = self._generate_recommendations(error_types, warning_types, success_rate)
            
            return {
                'total_items': total_items,
                'valid_items': valid_items,
                'invalid_items': invalid_items,
                'success_rate': round(success_rate, 2),
                'error_types': error_types,
                'warning_types': warning_types,
                'recommendations': recommendations
            }
            
        except Exception as e:
            logger.error(f"生成验证摘要失败: {str(e)}")
            return {
                'total_items': len(results) if results else 0,
                'valid_items': 0,
                'invalid_items': len(results) if results else 0,
                'success_rate': 0,
                'error_types': {},
                'warning_types': {},
                'recommendations': ['生成摘要时出错，请检查数据格式']
            }
    
    def _extract_error_type(self, error: str) -> str:
        """提取错误类型"""
        if '必填字段' in error or '不能为空' in error:
            return '必填字段错误'
        elif '格式' in error or '无效' in error:
            return '格式错误'
        elif '范围' in error or '超出' in error:
            return '数值范围错误'
        elif '冲突' in error or '矛盾' in error:
            return '逻辑冲突错误'
        else:
            return '其他错误'
    
    def _extract_warning_type(self, warning: str) -> str:
        """提取警告类型"""
        if '过大' in warning or '过小' in warning:
            return '数值异常警告'
        elif '建议' in warning or '推荐' in warning:
            return '优化建议'
        elif '检查' in warning or '确认' in warning:
            return '需要确认'
        else:
            return '其他警告'
    
    def _generate_recommendations(self, error_types: Dict[str, int], 
                                warning_types: Dict[str, int], success_rate: float) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        if success_rate < 50:
            recommendations.append('数据质量较差，建议检查数据源和录入流程')
        elif success_rate < 80:
            recommendations.append('数据质量一般，建议加强数据验证')
        
        # 根据错误类型生成建议
        if error_types.get('必填字段错误', 0) > 0:
            recommendations.append('存在必填字段缺失，请完善数据录入检查')
        
        if error_types.get('格式错误', 0) > 0:
            recommendations.append('存在格式错误，建议使用数据模板或增加格式验证')
        
        if error_types.get('数值范围错误', 0) > 0:
            recommendations.append('存在数值范围问题，建议设置合理的输入限制')
        
        if error_types.get('逻辑冲突错误', 0) > 0:
            recommendations.append('存在逻辑冲突，建议增加业务规则验证')
        
        # 根据警告类型生成建议
        if warning_types.get('数值异常警告', 0) > 0:
            recommendations.append('部分数值异常，建议人工复核')
        
        if warning_types.get('需要确认', 0) > 0:
            recommendations.append('部分数据需要人工确认，建议建立审核流程')
        
        if not recommendations:
            recommendations.append('数据质量良好，继续保持')
        
        return recommendations
