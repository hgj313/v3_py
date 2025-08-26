# -*- coding: utf-8 -*-
"""
模块钢材控制器
处理模块钢材的CRUD操作和库存管理
"""

from flask import Blueprint, request, jsonify, current_app
from marshmallow import ValidationError
from app.services.steel_service import SteelService
from app.services.validation_service import ValidationService
from app.utils.cache import cache
from .steel_schemas import ModuleSteelSchema, SteelQuerySchema, ReserveSchema, BatchCreateSchema


class ModuleSteelController:
    """模块钢材控制器类"""
    
    def __init__(self):
        self.steel_service = SteelService()
        self.validation_service = ValidationService()
        self.module_steel_schema = ModuleSteelSchema()
        self.query_schema = SteelQuerySchema()
        self.reserve_schema = ReserveSchema()
        self.batch_create_schema = BatchCreateSchema()
    
    def create_module_steel(self):
        """创建模块钢材"""
        try:
            # 验证请求数据
            data = self.module_steel_schema.load(request.json)
            
            # 业务数据验证
            validation_result = self.validation_service.validate_module_steel_data(data)
            if not validation_result['is_valid']:
                return jsonify({
                    'success': False,
                    'message': '数据验证失败',
                    'errors': validation_result['errors']
                }), 400
            
            # 创建模块钢材
            result = self.steel_service.create_module_steel(data)
            
            if result['success']:
                # 清除相关缓存
                cache.clear()
                
                return jsonify({
                    'success': True,
                    'message': '模块钢材创建成功',
                    'data': result['data']
                }), 201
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
            current_app.logger.error(f"创建模块钢材失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def get_module_steel(self, steel_id):
        """获取单个模块钢材"""
        try:
            result = self.steel_service.get_module_steel(steel_id)
            
            if result['success']:
                return jsonify({
                    'success': True,
                    'data': result['data']
                })
            else:
                return jsonify({
                    'success': False,
                    'message': result['message']
                }), 404
                
        except Exception as e:
            current_app.logger.error(f"获取模块钢材失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def list_module_steels(self):
        """获取模块钢材列表"""
        try:
            # 验证查询参数
            query_params = self.query_schema.load(request.args)
            
            # 获取模块钢材列表
            result = self.steel_service.get_module_steels(
                page=query_params['page'],
                per_page=query_params['per_page'],
                filters={
                    k: v for k, v in query_params.items() 
                    if k not in ['page', 'per_page', 'sort_by', 'sort_order'] and v is not None
                },
                sort_by=query_params['sort_by'],
                sort_order=query_params['sort_order']
            )
            
            if result['success']:
                return jsonify({
                    'success': True,
                    'data': result['data'],
                    'pagination': result['pagination']
                })
            else:
                return jsonify({
                    'success': False,
                    'message': result['message']
                }), 400
                
        except ValidationError as e:
            return jsonify({
                'success': False,
                'message': '查询参数格式错误',
                'errors': e.messages
            }), 400
        except Exception as e:
            current_app.logger.error(f"获取模块钢材列表失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def update_module_steel(self, steel_id):
        """更新模块钢材"""
        try:
            # 验证请求数据
            data = self.module_steel_schema.load(request.json, partial=True)
            
            # 业务数据验证
            if data:  # 只有在有数据更新时才验证
                validation_result = self.validation_service.validate_module_steel_data(data)
                if not validation_result['is_valid']:
                    return jsonify({
                        'success': False,
                        'message': '数据验证失败',
                        'errors': validation_result['errors']
                    }), 400
            
            # 更新模块钢材
            result = self.steel_service.update_module_steel(steel_id, data)
            
            if result['success']:
                # 清除相关缓存
                cache.clear()
                
                return jsonify({
                    'success': True,
                    'message': '模块钢材更新成功',
                    'data': result['data']
                })
            else:
                return jsonify({
                    'success': False,
                    'message': result['message']
                }), 404 if 'not found' in result['message'].lower() else 400
                
        except ValidationError as e:
            return jsonify({
                'success': False,
                'message': '请求数据格式错误',
                'errors': e.messages
            }), 400
        except Exception as e:
            current_app.logger.error(f"更新模块钢材失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def delete_module_steel(self, steel_id):
        """删除模块钢材"""
        try:
            result = self.steel_service.delete_module_steel(steel_id)
            
            if result['success']:
                # 清除相关缓存
                cache.clear()
                
                return jsonify({
                    'success': True,
                    'message': '模块钢材删除成功'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': result['message']
                }), 404 if 'not found' in result['message'].lower() else 400
                
        except Exception as e:
            current_app.logger.error(f"删除模块钢材失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def reserve_module_steel(self, steel_id):
        """预留模块钢材"""
        try:
            # 验证请求数据
            data = self.reserve_schema.load(request.json)
            
            # 预留钢材
            result = self.steel_service.reserve_module_steel(
                steel_id, 
                data['quantity'], 
                data.get('notes')
            )
            
            if result['success']:
                # 清除相关缓存
                cache.clear()
                
                return jsonify({
                    'success': True,
                    'message': '钢材预留成功',
                    'data': result['data']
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
            current_app.logger.error(f"预留模块钢材失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def release_module_steel(self, steel_id):
        """释放模块钢材预留"""
        try:
            # 验证请求数据
            data = self.reserve_schema.load(request.json)
            
            # 释放预留
            result = self.steel_service.release_module_steel(
                steel_id, 
                data['quantity'], 
                data.get('notes')
            )
            
            if result['success']:
                # 清除相关缓存
                cache.clear()
                
                return jsonify({
                    'success': True,
                    'message': '钢材预留释放成功',
                    'data': result['data']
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
            current_app.logger.error(f"释放模块钢材预留失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def get_inventory_summary(self):
        """获取库存汇总"""
        try:
            result = self.steel_service.get_inventory_summary()
            
            if result['success']:
                return jsonify({
                    'success': True,
                    'data': result['data']
                })
            else:
                return jsonify({
                    'success': False,
                    'message': result['message']
                }), 400
                
        except Exception as e:
            current_app.logger.error(f"获取库存汇总失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def batch_create_module_steels(self):
        """批量创建模块钢材"""
        try:
            # 验证请求数据
            data = self.batch_create_schema.load(request.json)
            steels_data = data['steels']
            
            # 限制批量创建数量
            if len(steels_data) > 100:
                return jsonify({
                    'success': False,
                    'message': '批量创建数量不能超过100条'
                }), 400
            
            # 验证每个钢材数据
            validated_steels = []
            validation_errors = []
            
            for i, steel_data in enumerate(steels_data):
                try:
                    validated_steel = self.module_steel_schema.load(steel_data)
                    
                    # 业务数据验证
                    validation_result = self.validation_service.validate_module_steel_data(validated_steel)
                    if not validation_result['is_valid']:
                        validation_errors.append({
                            'index': i,
                            'errors': validation_result['errors']
                        })
                    else:
                        validated_steels.append(validated_steel)
                        
                except ValidationError as e:
                    validation_errors.append({
                        'index': i,
                        'errors': e.messages
                    })
            
            if validation_errors:
                return jsonify({
                    'success': False,
                    'message': '部分数据验证失败',
                    'validation_errors': validation_errors
                }), 400
            
            # 批量创建
            result = self.steel_service.batch_create_module_steels(validated_steels)
            
            if result['success']:
                # 清除相关缓存
                cache.clear()
                
                return jsonify({
                    'success': True,
                    'message': f'成功创建{len(result["data"])}条模块钢材',
                    'data': result['data']
                }), 201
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
            current_app.logger.error(f"批量创建模块钢材失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500


# 全局控制器实例
_controller = ModuleSteelController()

# 导出的函数
def create_module_steel():
    """创建模块钢材"""
    return _controller.create_module_steel()

def get_module_steel(steel_id):
    """获取模块钢材详情"""
    return _controller.get_module_steel(steel_id)

def list_module_steels():
    """获取模块钢材列表"""
    return _controller.list_module_steels()

def update_module_steel(steel_id):
    """更新模块钢材"""
    return _controller.update_module_steel(steel_id)

def delete_module_steel(steel_id):
    """删除模块钢材"""
    return _controller.delete_module_steel(steel_id)

def batch_create_module_steels():
    """批量创建模块钢材"""
    return _controller.batch_create_module_steels()

def reserve_module_steel(steel_id):
    """预留模块钢材"""
    return _controller.reserve_module_steel(steel_id)

def release_module_steel(steel_id):
    """释放模块钢材"""
    return _controller.release_module_steel(steel_id)

# 创建蓝图并注册路由
def create_module_steel_blueprint():
    """创建模块钢材蓝图"""
    bp = Blueprint('module_steel', __name__, url_prefix='/api/module-steels')
    controller = ModuleSteelController()
    
    # 注册路由
    bp.add_url_rule('', 'create', controller.create_module_steel, methods=['POST'])
    bp.add_url_rule('', 'list', controller.list_module_steels, methods=['GET'])
    bp.add_url_rule('/<int:steel_id>', 'get', controller.get_module_steel, methods=['GET'])
    bp.add_url_rule('/<int:steel_id>', 'update', controller.update_module_steel, methods=['PUT'])
    bp.add_url_rule('/<int:steel_id>', 'delete', controller.delete_module_steel, methods=['DELETE'])
    bp.add_url_rule('/<int:steel_id>/reserve', 'reserve', controller.reserve_module_steel, methods=['POST'])
    bp.add_url_rule('/<int:steel_id>/release', 'release', controller.release_module_steel, methods=['POST'])
    bp.add_url_rule('/inventory/summary', 'inventory_summary', controller.get_inventory_summary, methods=['GET'])
    bp.add_url_rule('/batch', 'batch_create', controller.batch_create_module_steels, methods=['POST'])
    
    return bp