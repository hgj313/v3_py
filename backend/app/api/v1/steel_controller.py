# -*- coding: utf-8 -*-
"""
钢材API控制器
处理设计钢材和模块钢材的CRUD操作
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError
from datetime import datetime

from app import db
from app.models.steel import DesignSteel, ModuleSteel
from app.models.user import User
from app.utils.response import success_response, error_response
from app.utils.pagination import paginate_query
from app.utils.validation import validate_required_fields
from app.services.steel_service import SteelService

# 创建蓝图
steel_bp = Blueprint('steel_v1', __name__)

# ==================== 设计钢材API ====================

@steel_bp.route('/design-steels', methods=['GET'])
@jwt_required()
def get_design_steels():
    """
    获取设计钢材列表
    """
    try:
        user_id = get_jwt_identity()
        
        # 构建查询
        query = DesignSteel.query.filter_by(creator_id=user_id)
        
        # 过滤参数
        material = request.args.get('material')
        status = request.args.get('status')
        project_id = request.args.get('project_id')
        
        if material:
            query = query.filter(DesignSteel.material == material)
        if status:
            query = query.filter(DesignSteel.status == status)
        if project_id:
            query = query.filter(DesignSteel.project_id == project_id)
        
        # 分页
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        pagination = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        items = [steel.to_dict() for steel in pagination.items]
        
        return success_response({
            'items': items,
            'pagination': {
                'page': pagination.page,
                'pages': pagination.pages,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        })
        
    except Exception as e:
        return error_response(f'获取设计钢材列表失败: {str(e)}', 500)


@steel_bp.route('/design-steels/<int:steel_id>', methods=['GET'])
@jwt_required()
def get_design_steel(steel_id):
    """
    根据ID获取设计钢材
    """
    try:
        user_id = get_jwt_identity()
        
        steel = DesignSteel.query.filter_by(
            id=steel_id,
            created_by=user_id
        ).first()
        
        if not steel:
            return error_response('设计钢材不存在', 404)
        
        return success_response(steel.to_dict())
        
    except Exception as e:
        return error_response(f'获取设计钢材失败: {str(e)}', 500)


@steel_bp.route('/design-steels', methods=['POST'])
@jwt_required()
def create_design_steel():
    """
    创建设计钢材
    """
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        # 验证必需字段
        required_fields = ['name', 'material', 'length', 'width', 'thickness', 'quantity']
        validation_errors = validate_required_fields(data, required_fields)
        if validation_errors:
            return error_response('验证失败', 400, {'validation_errors': validation_errors})
        
        # 创建设计钢材
        steel = DesignSteel(
            name=data['name'],
            material=data['material'],
            length=float(data['length']),
            width=float(data['width']),
            thickness=float(data['thickness']),
            weight=data.get('weight'),
            quantity=int(data['quantity']),
            project_id=data.get('project_id'),
            drawing_number=data.get('drawing_number'),
            specification=data.get('specification'),
            notes=data.get('notes'),
            created_by=user_id,
            created_at=datetime.now()
        )
        
        db.session.add(steel)
        db.session.commit()
        
        return success_response(steel.to_dict(), 201)
        
    except IntegrityError as e:
        db.session.rollback()
        return error_response('数据完整性错误', 400)
    except Exception as e:
        db.session.rollback()
        return error_response(f'创建设计钢材失败: {str(e)}', 500)


@steel_bp.route('/design-steels/<int:steel_id>', methods=['PUT'])
@jwt_required()
def update_design_steel(steel_id):
    """
    更新设计钢材
    """
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        steel = DesignSteel.query.filter_by(
            id=steel_id,
            created_by=user_id
        ).first()
        
        if not steel:
            return error_response('设计钢材不存在', 404)
        
        # 更新字段
        updatable_fields = [
            'name', 'material', 'length', 'width', 'thickness', 
            'weight', 'quantity', 'project_id', 'drawing_number',
            'specification', 'notes', 'status'
        ]
        
        for field in updatable_fields:
            if field in data:
                if field in ['length', 'width', 'thickness', 'weight']:
                    setattr(steel, field, float(data[field]))
                elif field == 'quantity':
                    setattr(steel, field, int(data[field]))
                else:
                    setattr(steel, field, data[field])
        
        steel.updated_at = datetime.now()
        db.session.commit()
        
        return success_response(steel.to_dict())
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'更新设计钢材失败: {str(e)}', 500)


@steel_bp.route('/design-steels/<int:steel_id>', methods=['DELETE'])
@jwt_required()
def delete_design_steel(steel_id):
    """
    删除设计钢材
    """
    try:
        user_id = get_jwt_identity()
        
        steel = DesignSteel.query.filter_by(
            id=steel_id,
            created_by=user_id
        ).first()
        
        if not steel:
            return error_response('设计钢材不存在', 404)
        
        db.session.delete(steel)
        db.session.commit()
        
        return success_response({'message': '删除成功'})
        
    except Exception as e:
        db.session.rollback()
        return error_response(f'删除设计钢材失败: {str(e)}', 500)


# ==================== 模块钢材API ====================

@steel_bp.route('/module-steels', methods=['GET'])
@jwt_required()
def get_module_steels():
    """
    获取模块钢材列表
    """
    try:
        user_id = get_jwt_identity()
        
        # 构建查询
        query = ModuleSteel.query.filter_by(creator_id=user_id)
        
        # 过滤参数
        material = request.args.get('material')
        supplier = request.args.get('supplier')
        
        if material:
            query = query.filter(ModuleSteel.material_type == material)
        if supplier:
            query = query.filter(ModuleSteel.supplier == supplier)
        
        # 分页
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        pagination = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        items = [steel.to_dict() for steel in pagination.items]
        
        return success_response({
            'items': items,
            'pagination': {
                'page': pagination.page,
                'pages': pagination.pages,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        })
        
    except Exception as e:
        return error_response(f'获取模块钢材列表失败: {str(e)}', 500)


@steel_bp.route('/module-steels', methods=['POST'])
@jwt_required()
def create_module_steel():
    """
    创建模块钢材
    """
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        # 验证必需字段
        required_fields = ['name', 'material', 'length', 'width', 'thickness', 'quantity']
        validation_errors = validate_required_fields(data, required_fields)
        if validation_errors:
            return error_response('验证失败', 400, {'validation_errors': validation_errors})
        
        # 创建模块钢材
        steel = ModuleSteel(
            name=data['name'],
            material=data['material'],
            length=float(data['length']),
            width=float(data['width']),
            thickness=float(data['thickness']),
            weight=data.get('weight'),
            quantity=int(data['quantity']),
            supplier=data.get('supplier'),
            batch_number=data.get('batch_number'),
            unit_price=data.get('unit_price'),
            notes=data.get('notes'),
            created_by=user_id,
            created_at=datetime.now()
        )
        
        db.session.add(steel)
        db.session.commit()
        
        return success_response(steel.to_dict(), 201)
        
    except IntegrityError as e:
        db.session.rollback()
        return error_response('数据完整性错误', 400)
    except Exception as e:
        db.session.rollback()
        return error_response(f'创建模块钢材失败: {str(e)}', 500)


@steel_bp.route('/steel-stats', methods=['GET'])
@jwt_required()
def get_steel_statistics():
    """获取钢材统计信息"""
    try:
        steel_service = SteelService()
        result = steel_service.get_steel_statistics()
        
        if result['success']:
            return success_response(result['summary'])
        else:
            return error_response(result['message'], 400)
            
    except Exception as e:
        return error_response(f'获取钢材统计失败: {str(e)}', 500)