# -*- coding: utf-8 -*-
"""
钢材业务控制器
处理钢材匹配、优化建议、批量操作等业务功能
"""

from flask import Blueprint, request, jsonify, current_app
from marshmallow import ValidationError
from app.services.steel_service import SteelService
from app.services.optimization_service import OptimizationService
from app.services.validation_service import ValidationService
from app.utils.cache import cache
from .steel_schemas import (
    SteelMatchingSchema, 
    OptimizationRequestSchema, 
    BatchOperationSchema
)


class SteelBusinessController:
    """钢材业务控制器类"""
    
    def __init__(self):
        self.steel_service = SteelService()
        self.optimization_service = OptimizationService()
        self.validation_service = ValidationService()
        self.matching_schema = SteelMatchingSchema()
        self.optimization_schema = OptimizationRequestSchema()
        self.batch_operation_schema = BatchOperationSchema()
    
    def find_matching_steels(self):
        """查找匹配的钢材"""
        try:
            # 验证请求数据
            data = self.matching_schema.load(request.json)
            
            # 查找匹配的模块钢材
            result = self.steel_service.find_matching_module_steels(
                specification=data['specification'],
                cross_section=data['cross_section'],
                length=data['length'],
                quantity=data['quantity'],
                material_grade=data.get('material_grade'),
                quality_grade=data.get('quality_grade'),
                tolerance=data.get('tolerance', 0.1)
            )
            
            if result['success']:
                return jsonify({
                    'success': True,
                    'data': result['data'],
                    'matching_summary': result.get('summary', {})
                })
            else:
                return jsonify({
                    'success': False,
                    'message': result['message']
                }), 400
                
        except ValidationError as e:
            return jsonify({
                'success': False,
                'message': '请求数据格式错误',
                'errors': e.messages
            }), 400
        except Exception as e:
            current_app.logger.error(f"查找匹配钢材失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def get_optimization_recommendations(self):
        """获取优化建议"""
        try:
            # 验证请求数据
            data = self.optimization_schema.load(request.json)
            
            # 获取优化建议
            result = self.optimization_service.get_optimization_recommendations(
                design_steels=data['design_steels'],
                optimization_type=data['optimization_type'],
                constraints=data.get('constraints', {})
            )
            
            if result['success']:
                return jsonify({
                    'success': True,
                    'data': result['data'],
                    'optimization_summary': result.get('summary', {})
                })
            else:
                return jsonify({
                    'success': False,
                    'message': result['message']
                }), 400
                
        except ValidationError as e:
            return jsonify({
                'success': False,
                'message': '请求数据格式错误',
                'errors': e.messages
            }), 400
        except Exception as e:
            current_app.logger.error(f"获取优化建议失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def batch_operation(self):
        """批量操作"""
        try:
            # 验证请求数据
            data = self.batch_operation_schema.load(request.json)
            
            operation = data['operation']
            ids = data['ids']
            operation_data = data.get('data', {})
            
            # 限制批量操作数量
            if len(ids) > 100:
                return jsonify({
                    'success': False,
                    'message': '批量操作数量不能超过100条'
                }), 400
            
            # 根据操作类型执行相应的批量操作
            if operation == 'delete':
                result = self._batch_delete(ids)
            elif operation == 'reserve':
                result = self._batch_reserve(ids, operation_data)
            elif operation == 'release':
                result = self._batch_release(ids, operation_data)
            elif operation == 'update_location':
                result = self._batch_update_location(ids, operation_data)
            else:
                return jsonify({
                    'success': False,
                    'message': f'不支持的操作类型: {operation}'
                }), 400
            
            if result['success']:
                # 清除相关缓存
                cache.clear()
                
                return jsonify({
                    'success': True,
                    'message': result['message'],
                    'data': result.get('data', {})
                })
            else:
                return jsonify({
                    'success': False,
                    'message': result['message']
                }), 400
                
        except ValidationError as e:
            return jsonify({
                'success': False,
                'message': '请求数据格式错误',
                'errors': e.messages
            }), 400
        except Exception as e:
            current_app.logger.error(f"批量操作失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def _batch_delete(self, ids):
        """批量删除"""
        try:
            success_count = 0
            failed_ids = []
            
            for steel_id in ids:
                result = self.steel_service.delete_module_steel(steel_id)
                if result['success']:
                    success_count += 1
                else:
                    failed_ids.append(steel_id)
            
            message = f'成功删除{success_count}条记录'
            if failed_ids:
                message += f'，{len(failed_ids)}条记录删除失败'
            
            return {
                'success': True,
                'message': message,
                'data': {
                    'success_count': success_count,
                    'failed_ids': failed_ids
                }
            }
            
        except Exception as e:
            current_app.logger.error(f"批量删除失败: {str(e)}")
            return {
                'success': False,
                'message': '批量删除操作失败'
            }
    
    def _batch_reserve(self, ids, operation_data):
        """批量预留"""
        try:
            quantity = operation_data.get('quantity', 1)
            notes = operation_data.get('notes', '')
            
            success_count = 0
            failed_ids = []
            
            for steel_id in ids:
                result = self.steel_service.reserve_module_steel(steel_id, quantity, notes)
                if result['success']:
                    success_count += 1
                else:
                    failed_ids.append(steel_id)
            
            message = f'成功预留{success_count}条记录'
            if failed_ids:
                message += f'，{len(failed_ids)}条记录预留失败'
            
            return {
                'success': True,
                'message': message,
                'data': {
                    'success_count': success_count,
                    'failed_ids': failed_ids
                }
            }
            
        except Exception as e:
            current_app.logger.error(f"批量预留失败: {str(e)}")
            return {
                'success': False,
                'message': '批量预留操作失败'
            }
    
    def _batch_release(self, ids, operation_data):
        """批量释放预留"""
        try:
            quantity = operation_data.get('quantity', 1)
            notes = operation_data.get('notes', '')
            
            success_count = 0
            failed_ids = []
            
            for steel_id in ids:
                result = self.steel_service.release_module_steel(steel_id, quantity, notes)
                if result['success']:
                    success_count += 1
                else:
                    failed_ids.append(steel_id)
            
            message = f'成功释放{success_count}条记录的预留'
            if failed_ids:
                message += f'，{len(failed_ids)}条记录释放失败'
            
            return {
                'success': True,
                'message': message,
                'data': {
                    'success_count': success_count,
                    'failed_ids': failed_ids
                }
            }
            
        except Exception as e:
            current_app.logger.error(f"批量释放预留失败: {str(e)}")
            return {
                'success': False,
                'message': '批量释放预留操作失败'
            }
    
    def _batch_update_location(self, ids, operation_data):
        """批量更新位置"""
        try:
            location = operation_data.get('location', '')
            
            if not location:
                return {
                    'success': False,
                    'message': '位置信息不能为空'
                }
            
            success_count = 0
            failed_ids = []
            
            for steel_id in ids:
                result = self.steel_service.update_module_steel(steel_id, {'location': location})
                if result['success']:
                    success_count += 1
                else:
                    failed_ids.append(steel_id)
            
            message = f'成功更新{success_count}条记录的位置'
            if failed_ids:
                message += f'，{len(failed_ids)}条记录更新失败'
            
            return {
                'success': True,
                'message': message,
                'data': {
                    'success_count': success_count,
                    'failed_ids': failed_ids
                }
            }
            
        except Exception as e:
            current_app.logger.error(f"批量更新位置失败: {str(e)}")
            return {
                'success': False,
                'message': '批量更新位置操作失败'
            }
    
    def get_steel_statistics(self):
        """获取钢材统计信息"""
        try:
            result = self.steel_service.get_steel_statistics()
            
            if result['success']:
                return jsonify({
                    'success': True,
                    'data': result['summary']
                })
            else:
                return jsonify({
                    'success': False,
                    'message': result['message']
                }), 400
                
        except Exception as e:
            current_app.logger.error(f"获取钢材统计信息失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def export_steel_data(self):
        """导出钢材数据"""
        try:
            # 获取查询参数
            export_format = request.args.get('format', 'csv')
            steel_type = request.args.get('type', 'all')  # all, design, module
            
            # 验证导出格式
            if export_format not in ['csv', 'excel', 'json']:
                return jsonify({
                    'success': False,
                    'message': '不支持的导出格式'
                }), 400
            
            # 导出数据
            result = self.steel_service.export_steel_data(
                export_format=export_format,
                steel_type=steel_type
            )
            
            if result['success']:
                return jsonify({
                    'success': True,
                    'data': result['data'],
                    'download_url': result.get('download_url')
                })
            else:
                return jsonify({
                    'success': False,
                    'message': result['message']
                }), 400
                
        except Exception as e:
            current_app.logger.error(f"导出钢材数据失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500


# 全局控制器实例
_controller = SteelBusinessController()

# 导出的函数
def get_inventory_summary():
    """获取库存汇总"""
    return _controller.get_steel_statistics()

def find_matching_steels():
    """查找匹配的钢材"""
    return _controller.find_matching_steels()

def get_optimization_recommendations():
    """获取优化建议"""
    return _controller.get_optimization_recommendations()

def batch_operation():
    """批量操作"""
    return _controller.batch_operation()

# 创建蓝图并注册路由
def create_steel_business_blueprint():
    """创建钢材业务蓝图"""
    bp = Blueprint('steel_business', __name__, url_prefix='/api/steel')
    controller = SteelBusinessController()
    
    # 注册路由
    bp.add_url_rule('/matching', 'find_matching', controller.find_matching_steels, methods=['POST'])
    bp.add_url_rule('/optimization', 'optimization', controller.get_optimization_recommendations, methods=['POST'])
    bp.add_url_rule('/batch-operation', 'batch_operation', controller.batch_operation, methods=['POST'])
    bp.add_url_rule('/statistics', 'statistics', controller.get_steel_statistics, methods=['GET'])
    bp.add_url_rule('/export', 'export', controller.export_steel_data, methods=['GET'])
    
    return bp