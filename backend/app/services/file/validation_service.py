# -*- coding: utf-8 -*-
"""
文件验证服务
负责验证文件和数据的格式正确性
"""

import logging
from typing import Dict, Any, List, Set
from werkzeug.datastructures import FileStorage

logger = logging.getLogger(__name__)


class FileValidationService:
    """文件验证服务"""
    
    def __init__(self):
        """初始化验证服务"""
        # 定义必需字段
        self.design_steel_required_fields = {
            'specification', 'length', 'quantity'
        }
        self.design_steel_optional_fields = {
            'material', 'unit_weight', 'total_weight', 'project', 
            'drawing_number', 'remarks'
        }
        
        self.module_steel_required_fields = {
            'specification', 'length', 'quantity'
        }
        self.module_steel_optional_fields = {
            'material', 'unit_weight', 'total_weight', 'module_name', 
            'position', 'remarks'
        }
        
        self.remainder_required_fields = {
            'specification', 'length', 'quantity'
        }
        self.remainder_optional_fields = {
            'material', 'unit_weight', 'total_weight', 'location', 
            'status', 'source', 'remarks'
        }
        
        logger.info("文件验证服务已初始化")
    
    def validate_file(self, file: FileStorage) -> Dict[str, Any]:
        """验证文件基本信息
        
        Args:
            file: 上传的文件对象
            
        Returns:
            验证结果字典
        """
        try:
            # 检查文件是否存在
            if not file or not file.filename:
                return {
                    'valid': False,
                    'error': '未选择文件或文件名为空'
                }
            
            # 检查文件名长度
            if len(file.filename) > 255:
                return {
                    'valid': False,
                    'error': '文件名过长，最大支持255个字符'
                }
            
            # 检查文件名中的特殊字符
            invalid_chars = ['<', '>', ':', '"', '|', '?', '*']
            if any(char in file.filename for char in invalid_chars):
                return {
                    'valid': False,
                    'error': f'文件名包含非法字符: {", ".join(invalid_chars)}'
                }
            
            return {
                'valid': True,
                'message': '文件基本验证通过'
            }
            
        except Exception as e:
            logger.error(f"文件验证失败: {str(e)}")
            return {
                'valid': False,
                'error': f'文件验证失败: {str(e)}'
            }
    
    def validate_design_steel_data(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """验证设计钢材数据
        
        Args:
            data: 设计钢材数据列表
            
        Returns:
            验证结果字典
        """
        try:
            if not data:
                return {
                    'valid': False,
                    'error': '数据为空'
                }
            
            errors = []
            warnings = []
            
            for i, item in enumerate(data, 1):
                # 验证必需字段
                missing_fields = self._check_required_fields(
                    item, self.design_steel_required_fields
                )
                if missing_fields:
                    errors.append(f'第{i}行缺少必需字段: {", ".join(missing_fields)}')
                
                # 验证数据类型和范围
                field_errors = self._validate_steel_fields(item, i)
                errors.extend(field_errors)
                
                # 验证业务逻辑
                business_warnings = self._validate_design_steel_business_logic(item, i)
                warnings.extend(business_warnings)
            
            if errors:
                return {
                    'valid': False,
                    'error': '数据验证失败',
                    'details': {
                        'errors': errors,
                        'warnings': warnings
                    }
                }
            
            result = {
                'valid': True,
                'message': f'设计钢材数据验证通过，共{len(data)}条记录'
            }
            
            if warnings:
                result['warnings'] = warnings
            
            return result
            
        except Exception as e:
            logger.error(f"设计钢材数据验证失败: {str(e)}")
            return {
                'valid': False,
                'error': f'数据验证失败: {str(e)}'
            }
    
    def validate_module_steel_data(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """验证模块钢材数据
        
        Args:
            data: 模块钢材数据列表
            
        Returns:
            验证结果字典
        """
        try:
            if not data:
                return {
                    'valid': False,
                    'error': '数据为空'
                }
            
            errors = []
            warnings = []
            
            for i, item in enumerate(data, 1):
                # 验证必需字段
                missing_fields = self._check_required_fields(
                    item, self.module_steel_required_fields
                )
                if missing_fields:
                    errors.append(f'第{i}行缺少必需字段: {", ".join(missing_fields)}')
                
                # 验证数据类型和范围
                field_errors = self._validate_steel_fields(item, i)
                errors.extend(field_errors)
                
                # 验证业务逻辑
                business_warnings = self._validate_module_steel_business_logic(item, i)
                warnings.extend(business_warnings)
            
            if errors:
                return {
                    'valid': False,
                    'error': '数据验证失败',
                    'details': {
                        'errors': errors,
                        'warnings': warnings
                    }
                }
            
            result = {
                'valid': True,
                'message': f'模块钢材数据验证通过，共{len(data)}条记录'
            }
            
            if warnings:
                result['warnings'] = warnings
            
            return result
            
        except Exception as e:
            logger.error(f"模块钢材数据验证失败: {str(e)}")
            return {
                'valid': False,
                'error': f'数据验证失败: {str(e)}'
            }
    
    def validate_remainder_data(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """验证余料数据
        
        Args:
            data: 余料数据列表
            
        Returns:
            验证结果字典
        """
        try:
            if not data:
                return {
                    'valid': False,
                    'error': '数据为空'
                }
            
            errors = []
            warnings = []
            
            for i, item in enumerate(data, 1):
                # 验证必需字段
                missing_fields = self._check_required_fields(
                    item, self.remainder_required_fields
                )
                if missing_fields:
                    errors.append(f'第{i}行缺少必需字段: {", ".join(missing_fields)}')
                
                # 验证数据类型和范围
                field_errors = self._validate_steel_fields(item, i)
                errors.extend(field_errors)
                
                # 验证业务逻辑
                business_warnings = self._validate_remainder_business_logic(item, i)
                warnings.extend(business_warnings)
            
            if errors:
                return {
                    'valid': False,
                    'error': '数据验证失败',
                    'details': {
                        'errors': errors,
                        'warnings': warnings
                    }
                }
            
            result = {
                'valid': True,
                'message': f'余料数据验证通过，共{len(data)}条记录'
            }
            
            if warnings:
                result['warnings'] = warnings
            
            return result
            
        except Exception as e:
            logger.error(f"余料数据验证失败: {str(e)}")
            return {
                'valid': False,
                'error': f'数据验证失败: {str(e)}'
            }
    
    def _check_required_fields(self, item: Dict[str, Any], 
                              required_fields: Set[str]) -> List[str]:
        """检查必需字段
        
        Args:
            item: 数据项
            required_fields: 必需字段集合
            
        Returns:
            缺失字段列表
        """
        missing_fields = []
        
        for field in required_fields:
            if field not in item or item[field] is None or str(item[field]).strip() == '':
                missing_fields.append(field)
        
        return missing_fields
    
    def _validate_steel_fields(self, item: Dict[str, Any], row_num: int) -> List[str]:
        """验证钢材字段
        
        Args:
            item: 数据项
            row_num: 行号
            
        Returns:
            错误信息列表
        """
        errors = []
        
        # 验证规格
        if 'specification' in item:
            spec = str(item['specification']).strip()
            if not spec:
                errors.append(f'第{row_num}行规格不能为空')
            elif len(spec) > 50:
                errors.append(f'第{row_num}行规格长度不能超过50个字符')
        
        # 验证长度
        if 'length' in item:
            try:
                length = float(item['length'])
                if length <= 0:
                    errors.append(f'第{row_num}行长度必须大于0')
                elif length > 20000:  # 20米
                    errors.append(f'第{row_num}行长度不能超过20000mm')
            except (ValueError, TypeError):
                errors.append(f'第{row_num}行长度必须是有效数字')
        
        # 验证数量
        if 'quantity' in item:
            try:
                quantity = int(item['quantity'])
                if quantity <= 0:
                    errors.append(f'第{row_num}行数量必须大于0')
                elif quantity > 10000:
                    errors.append(f'第{row_num}行数量不能超过10000')
            except (ValueError, TypeError):
                errors.append(f'第{row_num}行数量必须是有效整数')
        
        # 验证单重
        if 'unit_weight' in item and item['unit_weight'] is not None:
            try:
                unit_weight = float(item['unit_weight'])
                if unit_weight < 0:
                    errors.append(f'第{row_num}行单重不能为负数')
                elif unit_weight > 1000:  # 1000kg/m
                    errors.append(f'第{row_num}行单重不能超过1000kg/m')
            except (ValueError, TypeError):
                errors.append(f'第{row_num}行单重必须是有效数字')
        
        # 验证总重
        if 'total_weight' in item and item['total_weight'] is not None:
            try:
                total_weight = float(item['total_weight'])
                if total_weight < 0:
                    errors.append(f'第{row_num}行总重不能为负数')
            except (ValueError, TypeError):
                errors.append(f'第{row_num}行总重必须是有效数字')
        
        # 验证材质
        if 'material' in item and item['material'] is not None:
            material = str(item['material']).strip()
            valid_materials = ['Q235', 'Q345', 'Q390', 'Q420', 'Q460']
            if material and material not in valid_materials:
                errors.append(f'第{row_num}行材质应为: {", ".join(valid_materials)}')
        
        return errors
    
    def _validate_design_steel_business_logic(self, item: Dict[str, Any], 
                                            row_num: int) -> List[str]:
        """验证设计钢材业务逻辑
        
        Args:
            item: 数据项
            row_num: 行号
            
        Returns:
            警告信息列表
        """
        warnings = []
        
        # 检查总重量计算
        if all(key in item for key in ['unit_weight', 'length', 'quantity', 'total_weight']):
            try:
                calculated_weight = (
                    float(item['unit_weight']) * 
                    float(item['length']) * 
                    int(item['quantity']) / 1000  # 转换为吨
                )
                actual_weight = float(item['total_weight'])
                
                # 允许5%的误差
                if abs(calculated_weight - actual_weight) / max(calculated_weight, 0.001) > 0.05:
                    warnings.append(
                        f'第{row_num}行总重量可能有误，计算值: {calculated_weight:.3f}t，'
                        f'实际值: {actual_weight:.3f}t'
                    )
            except (ValueError, TypeError, ZeroDivisionError):
                pass
        
        # 检查项目信息
        if 'project' in item:
            project = str(item.get('project', '')).strip()
            if not project:
                warnings.append(f'第{row_num}行建议填写项目信息')
        
        return warnings
    
    def _validate_module_steel_business_logic(self, item: Dict[str, Any], 
                                            row_num: int) -> List[str]:
        """验证模块钢材业务逻辑
        
        Args:
            item: 数据项
            row_num: 行号
            
        Returns:
            警告信息列表
        """
        warnings = []
        
        # 检查模块名称
        if 'module_name' in item:
            module_name = str(item.get('module_name', '')).strip()
            if not module_name:
                warnings.append(f'第{row_num}行建议填写模块名称')
        
        # 检查位置信息
        if 'position' in item:
            position = str(item.get('position', '')).strip()
            if not position:
                warnings.append(f'第{row_num}行建议填写位置信息')
        
        return warnings
    
    def _validate_remainder_business_logic(self, item: Dict[str, Any], 
                                         row_num: int) -> List[str]:
        """验证余料业务逻辑
        
        Args:
            item: 数据项
            row_num: 行号
            
        Returns:
            警告信息列表
        """
        warnings = []
        
        # 检查状态
        if 'status' in item:
            status = str(item.get('status', '')).strip().lower()
            valid_statuses = ['available', 'used', 'reserved', 'damaged']
            if status and status not in valid_statuses:
                warnings.append(
                    f'第{row_num}行状态建议使用: {", ".join(valid_statuses)}'
                )
        
        # 检查位置信息
        if 'location' in item:
            location = str(item.get('location', '')).strip()
            if not location:
                warnings.append(f'第{row_num}行建议填写存放位置')
        
        # 检查来源信息
        if 'source' in item:
            source = str(item.get('source', '')).strip()
            if not source:
                warnings.append(f'第{row_num}行建议填写余料来源')
        
        return warnings
    
    def validate_data_consistency(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """验证数据一致性
        
        Args:
            data: 数据列表
            
        Returns:
            验证结果字典
        """
        try:
            warnings = []
            
            # 检查重复数据
            seen_items = set()
            for i, item in enumerate(data, 1):
                # 创建唯一标识
                key = (
                    item.get('specification', ''),
                    item.get('length', 0),
                    item.get('material', '')
                )
                
                if key in seen_items:
                    warnings.append(f'第{i}行可能存在重复数据')
                else:
                    seen_items.add(key)
            
            # 检查数据分布
            if len(data) > 100:
                warnings.append('数据量较大，建议分批处理')
            
            return {
                'valid': True,
                'warnings': warnings,
                'message': '数据一致性检查完成'
            }
            
        except Exception as e:
            logger.error(f"数据一致性验证失败: {str(e)}")
            return {
                'valid': False,
                'error': f'数据一致性验证失败: {str(e)}'
            }