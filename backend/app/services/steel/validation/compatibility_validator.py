# -*- coding: utf-8 -*-
"""
兼容性验证器

负责钢材之间的兼容性验证，包括：
- 尺寸兼容性检查
- 材料兼容性检查
- 质量等级兼容性检查
- 兼容性评分计算
- 兼容性建议生成
"""

from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

class CompatibilityValidator:
    """
    兼容性验证器类
    """
    
    # 材料兼容性矩阵
    MATERIAL_COMPATIBILITY = {
        # 碳钢系列
        'Q235': ['Q235', 'Q345', '16Mn'],
        'Q345': ['Q235', 'Q345', 'Q390', '16Mn'],
        'Q390': ['Q345', 'Q390', 'Q420'],
        'Q420': ['Q390', 'Q420', 'Q460'],
        'Q460': ['Q420', 'Q460'],
        '16Mn': ['Q235', 'Q345', '16Mn'],
        
        # 合金钢系列
        '20#': ['20#', '45#'],
        '45#': ['20#', '45#', '40Cr'],
        '40Cr': ['45#', '40Cr', '20CrMo'],
        '20CrMo': ['40Cr', '20CrMo'],
        
        # 不锈钢系列
        '304': ['304', '316', '321'],
        '316': ['304', '316', '316L'],
        '316L': ['316', '316L'],
        '321': ['304', '321', '310S'],
        '310S': ['321', '310S'],
        
        # 美标钢材
        'A36': ['A36', 'A572'],
        'A572': ['A36', 'A572', 'A992'],
        'A992': ['A572', 'A992'],
        'A588': ['A588']
    }
    
    def validate_steel_compatibility(self, steel1_data: Dict[str, Any], 
                                   steel2_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        验证两个钢材的兼容性
        
        Args:
            steel1_data: 第一个钢材数据
            steel2_data: 第二个钢材数据
            
        Returns:
            兼容性验证结果
        """
        try:
            # 材料兼容性检查
            material_result = self._check_material_compatibility(steel1_data, steel2_data)
            
            # 尺寸兼容性检查
            size_result = self._check_size_compatibility(steel1_data, steel2_data)
            
            # 质量等级兼容性检查
            quality_result = self._check_quality_compatibility(steel1_data, steel2_data)
            
            # 计算总体兼容性分数
            total_score = 100 - material_result['score_impact'] - size_result['score_impact'] - quality_result['score_impact']
            total_score = max(0, min(100, total_score))  # 确保分数在0-100之间
            
            # 收集所有问题
            all_issues = material_result['issues'] + size_result['issues'] + quality_result['issues']
            
            # 生成兼容性等级
            compatibility_level = self._get_compatibility_level(total_score)
            
            # 生成建议
            recommendations = self._generate_compatibility_recommendations(all_issues)
            
            return {
                'is_compatible': total_score >= 50,  # 50分以上认为兼容
                'compatibility_score': total_score,
                'compatibility_level': compatibility_level,
                'issues': all_issues,
                'recommendations': recommendations,
                'detailed_results': {
                    'material': material_result,
                    'size': size_result,
                    'quality': quality_result
                }
            }
            
        except Exception as e:
            logger.error(f"验证钢材兼容性失败: {str(e)}")
            return {
                'is_compatible': False,
                'compatibility_score': 0,
                'compatibility_level': 'unknown',
                'issues': [{
                    'type': 'validation_error',
                    'message': f'兼容性验证过程出错: {str(e)}',
                    'severity': 'critical'
                }],
                'recommendations': ['请检查钢材数据完整性后重新验证'],
                'detailed_results': {}
            }
    
    def _check_material_compatibility(self, steel1: Dict[str, Any], 
                                    steel2: Dict[str, Any]) -> Dict[str, Any]:
        """
        检查材料兼容性
        
        Args:
            steel1: 第一个钢材
            steel2: 第二个钢材
            
        Returns:
            材料兼容性检查结果
        """
        issues = []
        score_impact = 0
        
        material1 = steel1.get('material_type', '')
        material2 = steel2.get('material_type', '')
        
        if not material1 or not material2:
            issues.append({
                'type': 'missing_material',
                'message': '缺少材料类型信息',
                'severity': 'high',
                'score_impact': -30
            })
            score_impact += 30
        elif material1 == material2:
            # 完全相同的材料，兼容性最好
            pass
        elif material1 in self.MATERIAL_COMPATIBILITY and material2 in self.MATERIAL_COMPATIBILITY[material1]:
            # 兼容的材料
            issues.append({
                'type': 'material_compatible',
                'message': f'材料 {material1} 与 {material2} 兼容',
                'severity': 'info',
                'score_impact': -5
            })
            score_impact += 5
        else:
            # 不兼容的材料
            issues.append({
                'type': 'material_mismatch',
                'message': f'材料类型不兼容: {material1} vs {material2}',
                'severity': 'high',
                'score_impact': -25
            })
            score_impact += 25
        
        return {
            'issues': issues,
            'score_impact': score_impact
        }
    
    def _check_size_compatibility(self, steel1: Dict[str, Any], 
                                steel2: Dict[str, Any]) -> Dict[str, Any]:
        """
        检查尺寸兼容性
        
        Args:
            steel1: 第一个钢材
            steel2: 第二个钢材
            
        Returns:
            兼容性检查结果
        """
        issues = []
        score_impact = 0
        
        # 长度兼容性
        length1 = steel1.get('length', 0)
        length2 = steel2.get('length', 0)
        if length1 and length2:
            length_diff_ratio = abs(length1 - length2) / max(length1, length2)
            if length_diff_ratio > 0.2:
                issues.append({
                    'type': 'length_mismatch',
                    'message': f'长度差异较大: {length1}mm vs {length2}mm',
                    'severity': 'medium',
                    'score_impact': -15
                })
                score_impact += 15
            elif length_diff_ratio > 0.1:
                issues.append({
                    'type': 'length_minor_mismatch',
                    'message': f'长度有一定差异: {length1}mm vs {length2}mm',
                    'severity': 'low',
                    'score_impact': -5
                })
                score_impact += 5
        
        # 宽度兼容性
        width1 = steel1.get('width')
        width2 = steel2.get('width')
        if width1 and width2:
            width_diff_ratio = abs(width1 - width2) / max(width1, width2)
            if width_diff_ratio > 0.15:
                issues.append({
                    'type': 'width_mismatch',
                    'message': f'宽度差异较大: {width1}mm vs {width2}mm',
                    'severity': 'medium',
                    'score_impact': -10
                })
                score_impact += 10
            elif width_diff_ratio > 0.05:
                issues.append({
                    'type': 'width_minor_mismatch',
                    'message': f'宽度有一定差异: {width1}mm vs {width2}mm',
                    'severity': 'low',
                    'score_impact': -3
                })
                score_impact += 3
        
        # 厚度兼容性
        thickness1 = steel1.get('thickness')
        thickness2 = steel2.get('thickness')
        if thickness1 and thickness2:
            thickness_diff_ratio = abs(thickness1 - thickness2) / max(thickness1, thickness2)
            if thickness_diff_ratio > 0.2:
                issues.append({
                    'type': 'thickness_mismatch',
                    'message': f'厚度差异较大: {thickness1}mm vs {thickness2}mm',
                    'severity': 'medium',
                    'score_impact': -10
                })
                score_impact += 10
            elif thickness_diff_ratio > 0.1:
                issues.append({
                    'type': 'thickness_minor_mismatch',
                    'message': f'厚度有一定差异: {thickness1}mm vs {thickness2}mm',
                    'severity': 'low',
                    'score_impact': -3
                })
                score_impact += 3
        
        return {
            'issues': issues,
            'score_impact': score_impact
        }
    
    def _check_quality_compatibility(self, steel1: Dict[str, Any], 
                                   steel2: Dict[str, Any]) -> Dict[str, Any]:
        """
        检查质量等级兼容性
        
        Args:
            steel1: 第一个钢材
            steel2: 第二个钢材
            
        Returns:
            兼容性检查结果
        """
        issues = []
        score_impact = 0
        
        # 价格差异检查（作为质量指标之一）
        price1 = steel1.get('unit_price')
        price2 = steel2.get('unit_price')
        
        if price1 and price2:
            price_diff_ratio = abs(price1 - price2) / max(price1, price2)
            if price_diff_ratio > 0.5:
                issues.append({
                    'type': 'price_mismatch',
                    'message': f'价格差异较大: {price1}元 vs {price2}元，可能存在质量差异',
                    'severity': 'medium',
                    'score_impact': -8
                })
                score_impact += 8
            elif price_diff_ratio > 0.3:
                issues.append({
                    'type': 'price_minor_mismatch',
                    'message': f'价格有一定差异: {price1}元 vs {price2}元',
                    'severity': 'low',
                    'score_impact': -3
                })
                score_impact += 3
        
        # 可以添加更多质量相关的检查
        # 例如：表面处理、强度等级等
        
        return {
            'issues': issues,
            'score_impact': score_impact
        }
    
    def _get_compatibility_level(self, score: float) -> str:
        """
        获取兼容性等级
        
        Args:
            score: 兼容性分数
            
        Returns:
            兼容性等级
        """
        if score >= 90:
            return 'excellent'
        elif score >= 75:
            return 'good'
        elif score >= 60:
            return 'fair'
        elif score >= 50:
            return 'acceptable'
        else:
            return 'poor'
    
    def _generate_compatibility_recommendations(self, issues: List[Dict[str, Any]]) -> List[str]:
        """
        生成兼容性建议
        
        Args:
            issues: 兼容性问题列表
            
        Returns:
            建议列表
        """
        recommendations = []
        
        # 根据问题类型生成相应建议
        issue_types = [issue['type'] for issue in issues]
        
        if 'material_mismatch' in issue_types:
            recommendations.append('建议使用相同或兼容的材料类型以确保性能一致性')
        
        if any(t in issue_types for t in ['length_mismatch', 'width_mismatch', 'thickness_mismatch']):
            recommendations.append('建议选择尺寸更接近的钢材以减少加工难度和材料浪费')
        
        if 'price_mismatch' in issue_types:
            recommendations.append('价格差异较大，建议确认钢材质量等级是否匹配')
        
        if any(issue['severity'] == 'high' for issue in issues):
            recommendations.append('存在严重兼容性问题，建议重新选择钢材或调整设计方案')
        
        if not recommendations:
            recommendations.append('钢材兼容性良好，可以正常使用')
        
        return list(set(recommendations))  # 去重
    
    def batch_compatibility_check(self, steel_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        批量兼容性检查
        
        Args:
            steel_list: 钢材列表
            
        Returns:
            批量兼容性检查结果
        """
        if len(steel_list) < 2:
            return {
                'overall_compatible': True,
                'compatibility_matrix': [],
                'recommendations': ['钢材数量不足，无需兼容性检查']
            }
        
        compatibility_matrix = []
        all_compatible = True
        all_recommendations = set()
        
        # 两两比较
        for i in range(len(steel_list)):
            for j in range(i + 1, len(steel_list)):
                result = self.validate_steel_compatibility(steel_list[i], steel_list[j])
                
                compatibility_matrix.append({
                    'steel1_index': i,
                    'steel2_index': j,
                    'steel1_name': steel_list[i].get('name', f'钢材{i+1}'),
                    'steel2_name': steel_list[j].get('name', f'钢材{j+1}'),
                    'compatible': result['is_compatible'],
                    'score': result['compatibility_score'],
                    'level': result['compatibility_level']
                })
                
                if not result['is_compatible']:
                    all_compatible = False
                
                all_recommendations.update(result['recommendations'])
        
        return {
            'overall_compatible': all_compatible,
            'compatibility_matrix': compatibility_matrix,
            'recommendations': list(all_recommendations)
        }