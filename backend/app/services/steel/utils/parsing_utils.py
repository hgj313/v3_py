# -*- coding: utf-8 -*-
"""
钢材解析工具模块

提供钢材相关的解析功能，包括规格解析、编码生成等
"""

from typing import Dict, Any, Optional
from datetime import datetime
import hashlib
import logging

logger = logging.getLogger(__name__)

class ParsingUtils:
    """钢材解析工具类"""
    
    # 支持的材料类型
    SUPPORTED_MATERIALS = {
        'Q235', 'Q345', 'Q390', 'Q420', 'Q460',
        '16Mn', '20#', '45#', '40Cr', '20CrMo',
        '304', '316', '316L', '321', '310S',
        'A36', 'A572', 'A992', 'A588'
    }
    
    @staticmethod
    def generate_steel_code(name: str, material_type: str, 
                          length: float, width: Optional[float] = None, 
                          thickness: Optional[float] = None) -> str:
        """
        生成钢材编码
        
        Args:
            name: 名称
            material_type: 材料类型
            length: 长度
            width: 宽度
            thickness: 厚度
            
        Returns:
            钢材编码
        """
        try:
            # 构建编码字符串
            code_parts = []
            
            # 材料类型前缀
            code_parts.append(material_type[:4].upper())
            
            # 尺寸信息
            if width and thickness:
                size_str = f"L{int(length)}W{int(width)}T{int(thickness)}"
            elif width:
                size_str = f"L{int(length)}W{int(width)}"
            else:
                size_str = f"L{int(length)}"
            
            code_parts.append(size_str)
            
            # 生成哈希后缀（基于名称）
            name_hash = hashlib.md5(name.encode('utf-8')).hexdigest()[:4].upper()
            code_parts.append(name_hash)
            
            return '-'.join(code_parts)
            
        except Exception as e:
            logger.error(f"生成钢材编码失败: {str(e)}")
            return f"STEEL-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    @staticmethod
    def parse_steel_specification(spec_string: str) -> Dict[str, Any]:
        """
        解析钢材规格字符串
        
        Args:
            spec_string: 规格字符串，如 "Q235 100x50x10" 或 "Q345 L200"
            
        Returns:
            解析结果
        """
        try:
            result = {
                'material_type': None,
                'length': None,
                'width': None,
                'thickness': None,
                'is_valid': False
            }
            
            if not spec_string:
                return result
            
            parts = spec_string.strip().split()
            if len(parts) < 2:
                return result
            
            # 解析材料类型
            material_part = parts[0]
            if material_part in ParsingUtils.SUPPORTED_MATERIALS:
                result['material_type'] = material_part
            
            # 解析尺寸
            size_part = parts[1]
            
            # 尝试不同的格式
            if 'x' in size_part:
                # 格式：100x50x10 或 100x50
                dimensions = size_part.split('x')
                if len(dimensions) >= 1:
                    result['length'] = float(dimensions[0])
                if len(dimensions) >= 2:
                    result['width'] = float(dimensions[1])
                if len(dimensions) >= 3:
                    result['thickness'] = float(dimensions[2])
            elif size_part.startswith('L'):
                # 格式：L200
                length_str = size_part[1:]
                result['length'] = float(length_str)
            else:
                # 纯数字，假设为长度
                result['length'] = float(size_part)
            
            result['is_valid'] = result['material_type'] is not None and result['length'] is not None
            return result
            
        except Exception as e:
            logger.error(f"解析钢材规格失败: {str(e)}")
            return {
                'material_type': None,
                'length': None,
                'width': None,
                'thickness': None,
                'is_valid': False,
                'error': str(e)
            }
    
    @staticmethod
    def parse_steel_code(steel_code: str) -> Dict[str, Any]:
        """
        解析钢材编码
        
        Args:
            steel_code: 钢材编码，如 "Q235-L1000W100T10-A1B2"
            
        Returns:
            解析结果
        """
        try:
            result = {
                'material_type': None,
                'length': None,
                'width': None,
                'thickness': None,
                'hash_suffix': None,
                'is_valid': False
            }
            
            if not steel_code:
                return result
            
            parts = steel_code.split('-')
            if len(parts) < 2:
                return result
            
            # 解析材料类型
            material_part = parts[0]
            # 尝试匹配已知材料类型
            for material in ParsingUtils.SUPPORTED_MATERIALS:
                if material_part.startswith(material):
                    result['material_type'] = material
                    break
            
            # 解析尺寸部分
            if len(parts) >= 2:
                size_part = parts[1]
                result.update(ParsingUtils._parse_size_string(size_part))
            
            # 解析哈希后缀
            if len(parts) >= 3:
                result['hash_suffix'] = parts[2]
            
            result['is_valid'] = (
                result['material_type'] is not None and 
                result['length'] is not None
            )
            
            return result
            
        except Exception as e:
            logger.error(f"解析钢材编码失败: {str(e)}")
            return {
                'material_type': None,
                'length': None,
                'width': None,
                'thickness': None,
                'hash_suffix': None,
                'is_valid': False,
                'error': str(e)
            }
    
    @staticmethod
    def _parse_size_string(size_string: str) -> Dict[str, Optional[float]]:
        """
        解析尺寸字符串
        
        Args:
            size_string: 尺寸字符串，如 "L1000W100T10"
            
        Returns:
            解析的尺寸
        """
        result = {
            'length': None,
            'width': None,
            'thickness': None
        }
        
        try:
            # 使用正则表达式或简单解析
            import re
            
            # 解析长度
            length_match = re.search(r'L(\d+(?:\.\d+)?)', size_string)
            if length_match:
                result['length'] = float(length_match.group(1))
            
            # 解析宽度
            width_match = re.search(r'W(\d+(?:\.\d+)?)', size_string)
            if width_match:
                result['width'] = float(width_match.group(1))
            
            # 解析厚度
            thickness_match = re.search(r'T(\d+(?:\.\d+)?)', size_string)
            if thickness_match:
                result['thickness'] = float(thickness_match.group(1))
            
        except Exception as e:
            logger.error(f"解析尺寸字符串失败: {str(e)}")
        
        return result
    
    @staticmethod
    def validate_material_type(material_type: str) -> Dict[str, Any]:
        """
        验证材料类型
        
        Args:
            material_type: 材料类型
            
        Returns:
            验证结果
        """
        try:
            result = {
                'is_valid': False,
                'normalized_type': None,
                'category': None,
                'suggestions': []
            }
            
            if not material_type:
                result['suggestions'] = list(ParsingUtils.SUPPORTED_MATERIALS)[:5]
                return result
            
            # 标准化输入
            normalized = material_type.strip().upper()
            
            # 精确匹配
            if normalized in ParsingUtils.SUPPORTED_MATERIALS:
                result['is_valid'] = True
                result['normalized_type'] = normalized
                result['category'] = ParsingUtils._get_material_category(normalized)
                return result
            
            # 模糊匹配
            suggestions = []
            for material in ParsingUtils.SUPPORTED_MATERIALS:
                if (
                    material.startswith(normalized) or 
                    normalized in material or
                    ParsingUtils._calculate_similarity(normalized, material) > 0.6
                ):
                    suggestions.append(material)
            
            result['suggestions'] = suggestions[:5]
            
            return result
            
        except Exception as e:
            logger.error(f"验证材料类型失败: {str(e)}")
            return {
                'is_valid': False,
                'normalized_type': None,
                'category': None,
                'suggestions': [],
                'error': str(e)
            }
    
    @staticmethod
    def _get_material_category(material_type: str) -> str:
        """
        获取材料分类
        
        Args:
            material_type: 材料类型
            
        Returns:
            材料分类
        """
        if material_type.startswith('Q'):
            return 'carbon_steel'
        elif material_type in ['304', '316', '316L', '321', '310S']:
            return 'stainless_steel'
        elif material_type.startswith('A'):
            return 'structural_steel'
        elif material_type in ['16Mn', '20#', '45#', '40Cr', '20CrMo']:
            return 'alloy_steel'
        else:
            return 'other'
    
    @staticmethod
    def _calculate_similarity(str1: str, str2: str) -> float:
        """
        计算字符串相似度
        
        Args:
            str1: 字符串1
            str2: 字符串2
            
        Returns:
            相似度 (0-1)
        """
        try:
            # 简单的相似度计算
            if not str1 or not str2:
                return 0.0
            
            # 计算公共字符数
            common_chars = 0
            for char in str1:
                if char in str2:
                    common_chars += 1
            
            # 相似度 = 公共字符数 / 最大长度
            max_length = max(len(str1), len(str2))
            similarity = common_chars / max_length if max_length > 0 else 0.0
            
            return similarity
            
        except Exception:
            return 0.0
    
    @staticmethod
    def extract_dimensions_from_name(name: str) -> Dict[str, Optional[float]]:
        """
        从名称中提取尺寸信息
        
        Args:
            name: 钢材名称
            
        Returns:
            提取的尺寸信息
        """
        try:
            result = {
                'length': None,
                'width': None,
                'thickness': None
            }
            
            if not name:
                return result
            
            import re
            
            # 匹配常见的尺寸格式
            patterns = [
                r'(\d+(?:\.\d+)?)\s*[×x]\s*(\d+(?:\.\d+)?)\s*[×x]\s*(\d+(?:\.\d+)?)',  # 长×宽×厚
                r'(\d+(?:\.\d+)?)\s*[×x]\s*(\d+(?:\.\d+)?)',  # 长×宽
                r'L\s*(\d+(?:\.\d+)?)\s*W\s*(\d+(?:\.\d+)?)\s*T\s*(\d+(?:\.\d+)?)',  # L长W宽T厚
                r'L\s*(\d+(?:\.\d+)?)\s*W\s*(\d+(?:\.\d+)?)',  # L长W宽
                r'L\s*(\d+(?:\.\d+)?)',  # L长
                r'长\s*(\d+(?:\.\d+)?)\s*宽\s*(\d+(?:\.\d+)?)\s*厚\s*(\d+(?:\.\d+)?)',  # 中文格式
                r'(\d+(?:\.\d+)?)\s*mm'  # 单一尺寸
            ]
            
            for pattern in patterns:
                match = re.search(pattern, name, re.IGNORECASE)
                if match:
                    groups = match.groups()
                    if len(groups) >= 1:
                        result['length'] = float(groups[0])
                    if len(groups) >= 2:
                        result['width'] = float(groups[1])
                    if len(groups) >= 3:
                        result['thickness'] = float(groups[2])
                    break
            
            return result
            
        except Exception as e:
            logger.error(f"从名称提取尺寸失败: {str(e)}")
            return {
                'length': None,
                'width': None,
                'thickness': None,
                'error': str(e)
            }