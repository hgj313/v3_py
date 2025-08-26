# -*- coding: utf-8 -*-
"""
设计钢材控制器
处理设计钢材的CRUD操作
"""

from flask import Blueprint, request, jsonify, current_app
from marshmallow import ValidationError
from app.services.steel_service import SteelService
from app.services.validation_service import ValidationService
from app.services.file_service import FileService
from app.utils.cache import cache
from app.utils.response import success_response, error_response
from .steel_schemas import DesignSteelSchema, SteelQuerySchema, BatchCreateSchema


class DesignSteelController:
    """设计钢材控制器类"""
    
    def __init__(self):
        self.steel_service = SteelService()
        self.validation_service = ValidationService()
        self.file_service = FileService()
        self.design_steel_schema = DesignSteelSchema()
        self.query_schema = SteelQuerySchema()
        self.batch_create_schema = BatchCreateSchema()
    
    def create_design_steel(self):
        """创建设计钢材"""
        try:
            # 验证请求数据
            data = self.design_steel_schema.load(request.json)
            
            # 业务数据验证
            validation_result = self.validation_service.validate_design_steel(data)
            if not validation_result['valid']:
                return jsonify({
                    'success': False,
                    'message': '数据验证失败',
                    'errors': validation_result['errors']
                }), 400
            
            # 创建设计钢材
            result = self.steel_service.create_design_steel(data)
            
            if result['success']:
                # 清除相关缓存
                cache.clear()
                
                return jsonify({
                    'success': True,
                    'message': '设计钢材创建成功',
                    'data': result['steel']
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
            current_app.logger.error(f"创建设计钢材失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def get_design_steel(self, steel_id):
        """获取单个设计钢材"""
        try:
            result = self.steel_service.get_design_steel(steel_id)
            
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
            current_app.logger.error(f"获取设计钢材失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def list_design_steels(self):
        """获取设计钢材列表"""
        try:
            # 验证查询参数
            query_params = self.query_schema.load(request.args)
            
            # 获取设计钢材列表
            result = self.steel_service.get_design_steels(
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
            current_app.logger.error(f"获取设计钢材列表失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def update_design_steel(self, steel_id):
        """更新设计钢材"""
        try:
            # 验证请求数据
            data = self.design_steel_schema.load(request.json, partial=True)
            
            # 业务数据验证
            if data:  # 只有在有数据更新时才验证
                validation_result = self.validation_service.validate_design_steel_data(data)
                if not validation_result['is_valid']:
                    return jsonify({
                        'success': False,
                        'message': '数据验证失败',
                        'errors': validation_result['errors']
                    }), 400
            
            # 更新设计钢材
            result = self.steel_service.update_design_steel(steel_id, data)
            
            if result['success']:
                # 清除相关缓存
                cache.clear()
                
                return jsonify({
                    'success': True,
                    'message': '设计钢材更新成功',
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
            current_app.logger.error(f"更新设计钢材失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def delete_design_steel(self, steel_id):
        """删除设计钢材"""
        try:
            result = self.steel_service.delete_design_steel(steel_id)
            
            if result['success']:
                # 清除相关缓存
                cache.clear()
                
                return jsonify({
                    'success': True,
                    'message': '设计钢材删除成功'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': result['message']
                }), 404 if 'not found' in result['message'].lower() else 400
                
        except Exception as e:
            current_app.logger.error(f"删除设计钢材失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def batch_create_design_steels(self):
        """批量创建设计钢材"""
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
                    validated_steel = self.design_steel_schema.load(steel_data)
                    
                    # 业务数据验证
                    validation_result = self.validation_service.validate_design_steel_data(validated_steel)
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
            result = self.steel_service.batch_create_design_steels(validated_steels)
            
            if result['success']:
                # 清除相关缓存
                cache.clear()
                
                return jsonify({
                    'success': True,
                    'message': f'成功创建{len(result["data"])}条设计钢材',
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
            current_app.logger.error(f"批量创建设计钢材失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            }), 500
    
    def upload_design_steels(self):
        """上传设计钢材文件"""
        try:
            # 检查是否有文件
            if 'file' not in request.files:
                return error_response('没有选择文件')
            
            file = request.files['file']
            if file.filename == '':
                return error_response('文件名不能为空')
            
            # 验证文件格式
            if not file.filename.lower().endswith(('.xlsx', '.xls', '.csv')):
                return error_response('不支持的文件格式，请上传Excel或CSV文件')
            
            # 上传文件
            upload_result = self.file_service.upload_file(file, 'design_steel')
            
            if not upload_result['success']:
                return error_response(upload_result['error'])
            
            # 解析文件内容
            try:
                import pandas as pd
                file_path = upload_result['file_path']
                
                # 读取文件
                if file.filename.lower().endswith('.csv'):
                    df = pd.read_csv(file_path, encoding='utf-8')
                else:
                    df = pd.read_excel(file_path)
                
                # 列名映射（按照用户模板字段：构件编号、规格、长度、数量、面积、部件编号）
                column_mapping = {
                    '构件编号': 'name',
                    'name': 'name',
                    '规格': 'specification',
                    'specification': 'specification',
                    '长度': 'length', 
                    'length': 'length',
                    '数量': 'quantity',
                    'quantity': 'quantity',
                    '面积': 'area',  # 面积字段单独处理
                    'area': 'area',
                    '部件编号': 'component_id',
                    'component_id': 'component_id',
                    # 兼容其他可能的字段
                    '宽度': 'width',
                    'width': 'width', 
                    '厚度': 'thickness',
                    'thickness': 'thickness',
                    '截面': 'cross_section',
                    'cross_section': 'cross_section',
                    '材料类型': 'material_type',
                    'material_type': 'material_type'
                }
                
                # 重命名列
                df_renamed = df.rename(columns=column_mapping)
                
                # 验证必要的列
                required_columns = ['name', 'length']
                missing_columns = [col for col in required_columns if col not in df_renamed.columns]
                
                if missing_columns:
                    return error_response(f'文件缺少必要的列: {", ".join(missing_columns)}')
                
                # 转换数据格式
                steels_data = []
                validation_errors = []
                
                for index, row in df_renamed.iterrows():
                    try:
                        # 基础数据（按照用户模板字段）
                        steel_data = {
                            'name': str(row['name']),  # 构件编号
                            'length': float(row['length']),  # 长度
                            'quantity': int(row.get('quantity', 1)),  # 数量
                            'material_type': 'Q235'  # 默认材料类型
                        }
                        
                        # 处理规格字段
                        if 'specification' in df_renamed.columns and pd.notna(row['specification']):
                            steel_data['specification'] = str(row['specification'])
                            
                            # 尝试从规格中解析宽度和厚度（如：[]150*5）
                            spec = str(row['specification'])
                            import re
                            # 匹配 []数字*数字 格式，注意[]是一起的
                            match = re.search(r'\[\](\d+)\*(\d+)', spec)
                            if match:
                                steel_data['width'] = float(match.group(1))
                                steel_data['thickness'] = float(match.group(2))
                            else:
                                # 尝试匹配其他格式：数字*数字 或 数字x数字
                                match2 = re.search(r'(\d+)[\*x×](\d+)', spec)
                                if match2:
                                    steel_data['width'] = float(match2.group(1))
                                    steel_data['thickness'] = float(match2.group(2))
                        else:
                            steel_data['width'] = float(row.get('width', 100.0))
                            steel_data['thickness'] = float(row.get('thickness', 10.0))
                        
                        # 处理面积字段 - cross_section必须是字符串类型
                        if 'area' in df_renamed.columns and pd.notna(row['area']):
                            # 如果有面积字段，直接使用
                            steel_data['cross_section'] = str(row['area'])
                        elif 'cross_section' in df_renamed.columns and pd.notna(row['cross_section']):
                            # 如果有截面字段，使用截面
                            steel_data['cross_section'] = str(row['cross_section'])
                        else:
                            # 否则根据宽度和厚度计算
                            calculated_area = steel_data['width'] * steel_data['thickness']
                            steel_data['cross_section'] = str(calculated_area)
                        
                        # 注意：component_id字段在schema中不存在，暂时不处理
                        # component_id字段不在DesignSteelSchema中，已移除处理逻辑
                        
                        # 添加可选字段（仅当CSV中存在且schema支持时）
                        # 注意：不要重新处理已经设置的字段
                        optional_fields = {
                            'material_grade': str,
                            'weight_per_meter': float,
                            'unit_price': float,
                            'max_welding_segments': int,
                            'min_segment_length': float
                        }
                        
                        for field, field_type in optional_fields.items():
                            if field in df_renamed.columns and pd.notna(row[field]):
                                try:
                                    steel_data[field] = field_type(row[field])
                                except (ValueError, TypeError):
                                    pass  # 忽略转换错误，使用默认值
                        
                        # 验证数据
                        try:
                            validated_steel = self.design_steel_schema.load(steel_data)
                            validation_result = self.validation_service.validate_design_steel(validated_steel)
                            
                            if validation_result.get('valid', False):
                                steels_data.append(validated_steel)
                            else:
                                validation_errors.append({
                                    'row': index + 1,
                                    'errors': validation_result.get('errors', ['验证失败'])
                                })
                        except Exception as validation_error:
                            validation_errors.append({
                                'row': index + 1,
                                'errors': [f'验证错误: {str(validation_error)}']
                            })
                            
                    except Exception as e:
                        validation_errors.append({
                            'row': index + 1,
                            'errors': [f'数据格式错误: {str(e)}']
                        })
                
                # 如果有验证错误，返回错误信息
                if validation_errors:
                    return jsonify({
                        'success': False,
                        'message': '部分数据验证失败',
                        'validation_errors': validation_errors[:10],  # 只返回前10个错误
                        'total_errors': len(validation_errors)
                    })
                
                # 批量创建设计钢材
                if steels_data:
                    result = self.steel_service.batch_create_design_steels(steels_data)
                    
                    if result['success']:
                        # 清除相关缓存
                        cache.clear()
                        
                        return success_response(
                            data={
                                'imported_count': result['created_count'],
                                'created_steels': result['created_steels'],
                                'failed_count': result['failed_count'],
                                'failed_steels': result['failed_steels'],
                                'file_info': upload_result.get('file_info', {})
                            },
                            message=f'成功导入{result["created_count"]}条设计钢材'
                        )
                    else:
                        return error_response(result['message'])
                else:
                    return error_response('没有有效的数据可以导入')
                    
            except Exception as e:
                current_app.logger.error(f"文件解析失败: {str(e)}")
                return error_response(f'文件解析失败: {str(e)}')
                
        except Exception as e:
            current_app.logger.error(f"设计钢材文件上传失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': '服务器内部错误'
            })


# 全局控制器实例
_controller = DesignSteelController()

# 导出的函数
def create_design_steel():
    """创建设计钢材"""
    return _controller.create_design_steel()

def get_design_steel(steel_id):
    """获取设计钢材详情"""
    return _controller.get_design_steel(steel_id)

def list_design_steels():
    """获取设计钢材列表"""
    return _controller.list_design_steels()

def update_design_steel(steel_id):
    """更新设计钢材"""
    return _controller.update_design_steel(steel_id)

def delete_design_steel(steel_id):
    """删除设计钢材"""
    return _controller.delete_design_steel(steel_id)

def batch_create_design_steels():
    """批量创建设计钢材"""
    return _controller.batch_create_design_steels()

def upload_design_steels():
    """上传设计钢材文件"""
    return _controller.upload_design_steels()

# 创建蓝图并注册路由
def create_design_steel_blueprint():
    """创建设计钢材蓝图"""
    bp = Blueprint('design_steel', __name__, url_prefix='/api/design-steels')
    controller = DesignSteelController()
    
    # 注册路由
    bp.add_url_rule('', 'create', controller.create_design_steel, methods=['POST'])
    bp.add_url_rule('', 'list', controller.list_design_steels, methods=['GET'])
    bp.add_url_rule('/<int:steel_id>', 'get', controller.get_design_steel, methods=['GET'])
    bp.add_url_rule('/<int:steel_id>', 'update', controller.update_design_steel, methods=['PUT'])
    bp.add_url_rule('/<int:steel_id>', 'delete', controller.delete_design_steel, methods=['DELETE'])
    bp.add_url_rule('/batch', 'batch_create', controller.batch_create_design_steels, methods=['POST'])
    
    return bp

def create_upload_design_steel_blueprint():
    """创建设计钢材上传蓝图"""
    bp = Blueprint('upload_design_steel', __name__, url_prefix='/api')
    
    # 注册上传路由
    bp.add_url_rule('/upload-design-steels', 'upload', upload_design_steels, methods=['POST'])
    
    return bp