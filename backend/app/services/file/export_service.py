# -*- coding: utf-8 -*-
"""
数据导出服务
负责将数据导出为各种格式的文件
"""

import os
import json
import logging
from typing import Dict, Any, List
import pandas as pd
from datetime import datetime

logger = logging.getLogger(__name__)


class DataExportService:
    """数据导出服务"""
    
    def __init__(self, file_manager):
        """初始化导出服务"""
        self.file_manager = file_manager
        logger.info("数据导出服务已初始化")
    
    def export_optimization_result(self, result_data: Dict[str, Any], 
                                 format: str = 'excel') -> Dict[str, Any]:
        """导出优化结果
        
        Args:
            result_data: 优化结果数据
            format: 导出格式 ('excel', 'csv', 'json')
            
        Returns:
            导出结果字典
        """
        try:
            # 生成文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'optimization_result_{timestamp}'
            
            # 根据格式导出
            if format.lower() == 'excel':
                return self.export_to_excel(result_data, f'{filename}.xlsx')
            elif format.lower() == 'csv':
                return self.export_to_csv(result_data, f'{filename}.csv')
            elif format.lower() == 'json':
                return self.export_to_json(result_data, f'{filename}.json')
            else:
                return {
                    'success': False,
                    'error': f'不支持的导出格式: {format}'
                }
                
        except Exception as e:
            logger.error(f"导出优化结果失败: {str(e)}")
            return {
                'success': False,
                'error': f'导出优化结果失败: {str(e)}'
            }
    
    def export_steel_data(self, steel_data: List[Dict[str, Any]], 
                         data_type: str = 'design', format: str = 'excel') -> Dict[str, Any]:
        """导出钢材数据
        
        Args:
            steel_data: 钢材数据列表
            data_type: 数据类型 ('design', 'module')
            format: 导出格式 ('excel', 'csv', 'json')
            
        Returns:
            导出结果字典
        """
        try:
            # 生成文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'{data_type}_steel_{timestamp}'
            
            # 准备导出数据
            export_data = {
                'steel_data': steel_data,
                'summary': self._generate_steel_summary(steel_data),
                'export_info': {
                    'data_type': data_type,
                    'export_time': datetime.now().isoformat(),
                    'total_count': len(steel_data)
                }
            }
            
            # 根据格式导出
            if format.lower() == 'excel':
                return self.export_to_excel(export_data, f'{filename}.xlsx')
            elif format.lower() == 'csv':
                return self.export_to_csv(export_data, f'{filename}.csv')
            elif format.lower() == 'json':
                return self.export_to_json(export_data, f'{filename}.json')
            else:
                return {
                    'success': False,
                    'error': f'不支持的导出格式: {format}'
                }
                
        except Exception as e:
            logger.error(f"导出钢材数据失败: {str(e)}")
            return {
                'success': False,
                'error': f'导出钢材数据失败: {str(e)}'
            }
    
    def export_remainder_data(self, remainder_data: List[Dict[str, Any]], 
                            format: str = 'excel') -> Dict[str, Any]:
        """导出余料数据
        
        Args:
            remainder_data: 余料数据列表
            format: 导出格式 ('excel', 'csv', 'json')
            
        Returns:
            导出结果字典
        """
        try:
            # 生成文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'remainder_data_{timestamp}'
            
            # 准备导出数据
            export_data = {
                'remainder_data': remainder_data,
                'summary': self._generate_remainder_summary(remainder_data),
                'export_info': {
                    'export_time': datetime.now().isoformat(),
                    'total_count': len(remainder_data)
                }
            }
            
            # 根据格式导出
            if format.lower() == 'excel':
                return self.export_to_excel(export_data, f'{filename}.xlsx')
            elif format.lower() == 'csv':
                return self.export_to_csv(export_data, f'{filename}.csv')
            elif format.lower() == 'json':
                return self.export_to_json(export_data, f'{filename}.json')
            else:
                return {
                    'success': False,
                    'error': f'不支持的导出格式: {format}'
                }
                
        except Exception as e:
            logger.error(f"导出余料数据失败: {str(e)}")
            return {
                'success': False,
                'error': f'导出余料数据失败: {str(e)}'
            }
    
    def export_to_excel(self, data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出到Excel文件
        
        Args:
            data: 要导出的数据
            filename: 文件名
            
        Returns:
            导出结果字典
        """
        try:
            # 确保导出目录存在
            self.file_manager.ensure_upload_directory()
            
            file_path = os.path.join(self.file_manager.upload_folder, filename)
            
            # 创建Excel写入器
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                # 处理不同类型的数据
                if 'steel_data' in data:
                    # 钢材数据
                    df_steel = pd.DataFrame(data['steel_data'])
                    df_steel.to_excel(writer, sheet_name='钢材数据', index=False)
                    
                    if 'summary' in data:
                        df_summary = pd.DataFrame([data['summary']])
                        df_summary.to_excel(writer, sheet_name='汇总信息', index=False)
                
                elif 'remainder_data' in data:
                    # 余料数据
                    df_remainder = pd.DataFrame(data['remainder_data'])
                    df_remainder.to_excel(writer, sheet_name='余料数据', index=False)
                    
                    if 'summary' in data:
                        df_summary = pd.DataFrame([data['summary']])
                        df_summary.to_excel(writer, sheet_name='汇总信息', index=False)
                
                elif 'optimization_results' in data:
                    # 优化结果
                    for sheet_name, sheet_data in data.items():
                        if isinstance(sheet_data, list) and sheet_data:
                            df = pd.DataFrame(sheet_data)
                            df.to_excel(writer, sheet_name=sheet_name[:31], index=False)
                
                else:
                    # 通用数据处理
                    flattened_data = self.flatten_dict_data(data)
                    df = pd.DataFrame([flattened_data])
                    df.to_excel(writer, sheet_name='数据', index=False)
            
            # 获取文件信息
            file_info = self.file_manager.get_file_info(file_path)
            
            logger.info(f"成功导出Excel文件: {filename}")
            
            return {
                'success': True,
                'filename': filename,
                'file_path': file_path,
                'file_info': file_info,
                'message': f'成功导出Excel文件: {filename}'
            }
            
        except Exception as e:
            logger.error(f"导出Excel文件失败: {str(e)}")
            return {
                'success': False,
                'error': f'导出Excel文件失败: {str(e)}'
            }
    
    def export_to_csv(self, data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出到CSV文件
        
        Args:
            data: 要导出的数据
            filename: 文件名
            
        Returns:
            导出结果字典
        """
        try:
            # 确保导出目录存在
            self.file_manager.ensure_upload_directory()
            
            file_path = os.path.join(self.file_manager.upload_folder, filename)
            
            # 处理不同类型的数据
            if 'steel_data' in data:
                df = pd.DataFrame(data['steel_data'])
            elif 'remainder_data' in data:
                df = pd.DataFrame(data['remainder_data'])
            elif 'optimization_results' in data:
                df = pd.DataFrame(data['optimization_results'])
            else:
                # 扁平化数据
                flattened_data = self.flatten_dict_data(data)
                df = pd.DataFrame([flattened_data])
            
            # 导出CSV
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
            
            # 获取文件信息
            file_info = self.file_manager.get_file_info(file_path)
            
            logger.info(f"成功导出CSV文件: {filename}")
            
            return {
                'success': True,
                'filename': filename,
                'file_path': file_path,
                'file_info': file_info,
                'message': f'成功导出CSV文件: {filename}'
            }
            
        except Exception as e:
            logger.error(f"导出CSV文件失败: {str(e)}")
            return {
                'success': False,
                'error': f'导出CSV文件失败: {str(e)}'
            }
    
    def export_to_json(self, data: Dict[str, Any], filename: str) -> Dict[str, Any]:
        """导出到JSON文件
        
        Args:
            data: 要导出的数据
            filename: 文件名
            
        Returns:
            导出结果字典
        """
        try:
            # 确保导出目录存在
            self.file_manager.ensure_upload_directory()
            
            file_path = os.path.join(self.file_manager.upload_folder, filename)
            
            # 导出JSON
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
            
            # 获取文件信息
            file_info = self.file_manager.get_file_info(file_path)
            
            logger.info(f"成功导出JSON文件: {filename}")
            
            return {
                'success': True,
                'filename': filename,
                'file_path': file_path,
                'file_info': file_info,
                'message': f'成功导出JSON文件: {filename}'
            }
            
        except Exception as e:
            logger.error(f"导出JSON文件失败: {str(e)}")
            return {
                'success': False,
                'error': f'导出JSON文件失败: {str(e)}'
            }
    
    def flatten_dict_data(self, data: Dict[str, Any], prefix: str = '') -> Dict[str, Any]:
        """扁平化字典数据
        
        Args:
            data: 要扁平化的字典
            prefix: 键名前缀
            
        Returns:
            扁平化后的字典
        """
        flattened = {}
        
        for key, value in data.items():
            new_key = f"{prefix}_{key}" if prefix else key
            
            if isinstance(value, dict):
                flattened.update(self.flatten_dict_data(value, new_key))
            elif isinstance(value, list):
                if value and isinstance(value[0], dict):
                    # 如果是字典列表，只取第一个作为示例
                    flattened.update(self.flatten_dict_data(value[0], new_key))
                else:
                    flattened[new_key] = str(value)
            else:
                flattened[new_key] = value
        
        return flattened
    
    def _generate_steel_summary(self, steel_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成钢材数据汇总
        
        Args:
            steel_data: 钢材数据列表
            
        Returns:
            汇总信息字典
        """
        try:
            total_quantity = sum(item.get('quantity', 0) for item in steel_data)
            total_weight = sum(item.get('total_weight', 0) for item in steel_data)
            
            # 按规格统计
            spec_stats = {}
            for item in steel_data:
                spec = item.get('specification', '未知')
                if spec not in spec_stats:
                    spec_stats[spec] = {'quantity': 0, 'weight': 0}
                spec_stats[spec]['quantity'] += item.get('quantity', 0)
                spec_stats[spec]['weight'] += item.get('total_weight', 0)
            
            return {
                'total_count': len(steel_data),
                'total_quantity': total_quantity,
                'total_weight': round(total_weight, 2),
                'specification_count': len(spec_stats),
                'top_specifications': sorted(
                    spec_stats.items(), 
                    key=lambda x: x[1]['weight'], 
                    reverse=True
                )[:5]
            }
            
        except Exception as e:
            logger.error(f"生成钢材汇总失败: {str(e)}")
            return {'error': f'生成汇总失败: {str(e)}'}
    
    def _generate_remainder_summary(self, remainder_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成余料数据汇总
        
        Args:
            remainder_data: 余料数据列表
            
        Returns:
            汇总信息字典
        """
        try:
            total_quantity = sum(item.get('quantity', 0) for item in remainder_data)
            total_weight = sum(item.get('total_weight', 0) for item in remainder_data)
            
            # 按状态统计
            status_stats = {}
            for item in remainder_data:
                status = item.get('status', '未知')
                if status not in status_stats:
                    status_stats[status] = {'count': 0, 'weight': 0}
                status_stats[status]['count'] += 1
                status_stats[status]['weight'] += item.get('total_weight', 0)
            
            # 按规格统计
            spec_stats = {}
            for item in remainder_data:
                spec = item.get('specification', '未知')
                if spec not in spec_stats:
                    spec_stats[spec] = {'quantity': 0, 'weight': 0}
                spec_stats[spec]['quantity'] += item.get('quantity', 0)
                spec_stats[spec]['weight'] += item.get('total_weight', 0)
            
            return {
                'total_count': len(remainder_data),
                'total_quantity': total_quantity,
                'total_weight': round(total_weight, 2),
                'status_distribution': status_stats,
                'specification_count': len(spec_stats),
                'top_specifications': sorted(
                    spec_stats.items(), 
                    key=lambda x: x[1]['weight'], 
                    reverse=True
                )[:5]
            }
            
        except Exception as e:
            logger.error(f"生成余料汇总失败: {str(e)}")
            return {'error': f'生成汇总失败: {str(e)}'}