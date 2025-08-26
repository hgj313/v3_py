# -*- coding: utf-8 -*-
"""
钢材API数据验证模式
定义所有钢材相关的请求数据验证Schema
"""

from marshmallow import Schema, fields, validate


class DesignSteelSchema(Schema):
    """设计钢材数据模式"""
    name = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    specification = fields.Str(allow_none=True, validate=validate.Length(min=1, max=100))
    cross_section = fields.Str(allow_none=True, validate=validate.Length(min=1, max=50))
    length = fields.Float(required=True, validate=validate.Range(min=0.1))
    width = fields.Float(allow_none=True, validate=validate.Range(min=0.1))
    thickness = fields.Float(allow_none=True, validate=validate.Range(min=0.1))
    quantity = fields.Int(required=True, validate=validate.Range(min=1))
    material_type = fields.Str(allow_none=True, validate=validate.Length(max=50))
    material_grade = fields.Str(allow_none=True, validate=validate.Length(max=50))
    weight_per_meter = fields.Float(allow_none=True, validate=validate.Range(min=0))
    unit_price = fields.Float(allow_none=True, validate=validate.Range(min=0))
    max_welding_segments = fields.Int(allow_none=True, validate=validate.Range(min=1))
    min_segment_length = fields.Float(allow_none=True, validate=validate.Range(min=0.1))


class ModuleSteelSchema(Schema):
    """模块钢材数据模式"""
    name = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    material = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    length = fields.Float(required=True, validate=validate.Range(min=0.1))
    width = fields.Float(required=True, validate=validate.Range(min=0.1))
    thickness = fields.Float(required=True, validate=validate.Range(min=0.1))
    quantity = fields.Int(required=True, validate=validate.Range(min=1))
    material_grade = fields.Str(allow_none=True, validate=validate.Length(max=20))
    quality_grade = fields.Str(allow_none=True, validate=validate.Length(max=10))
    weight = fields.Float(allow_none=True, validate=validate.Range(min=0))
    unit_price = fields.Float(allow_none=True, validate=validate.Range(min=0))
    location = fields.Str(allow_none=True, validate=validate.Length(max=100))
    supplier = fields.Str(allow_none=True, validate=validate.Length(max=100))
    purchase_date = fields.DateTime(allow_none=True)
    batch_number = fields.Str(allow_none=True, validate=validate.Length(max=50))
    certificate_number = fields.Str(allow_none=True, validate=validate.Length(max=100))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=500))
    is_available = fields.Bool(load_default=True)
    reserved_quantity = fields.Int(allow_none=True, validate=validate.Range(min=0))


class SteelQuerySchema(Schema):
    """钢材查询参数模式"""
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    specification = fields.Str(allow_none=True)
    cross_section = fields.Str(allow_none=True)
    material_grade = fields.Str(allow_none=True)
    quality_grade = fields.Str(allow_none=True)
    min_length = fields.Float(allow_none=True, validate=validate.Range(min=0))
    max_length = fields.Float(allow_none=True, validate=validate.Range(min=0))
    min_quantity = fields.Int(allow_none=True, validate=validate.Range(min=0))
    max_quantity = fields.Int(allow_none=True, validate=validate.Range(min=0))
    is_available = fields.Bool(allow_none=True)
    location = fields.Str(allow_none=True)
    supplier = fields.Str(allow_none=True)
    search = fields.Str(allow_none=True, validate=validate.Length(max=100))
    sort_by = fields.Str(load_default='id')
    sort_order = fields.Str(load_default='desc')


class SteelUpdateSchema(Schema):
    """钢材更新数据模式"""
    specification = fields.Str(allow_none=True, validate=validate.Length(min=1, max=50))
    cross_section = fields.Str(allow_none=True, validate=validate.Length(min=1, max=50))
    length = fields.Float(allow_none=True, validate=validate.Range(min=0.1))
    quantity = fields.Int(required=True, validate=validate.Range(min=1))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=500))


class BatchCreateSchema(Schema):
    """批量创建钢材数据模式"""
    steels = fields.List(
        fields.Int(validate=validate.Range(min=1)),
        required=True,
        validate=validate.Length(min=1, max=100)
    )
    project_id = fields.Int(allow_none=True, validate=validate.Range(min=1))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=500))


class SteelMatchSchema(Schema):
    """钢材匹配数据模式"""
    specification = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    cross_section = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    length = fields.Float(required=True, validate=validate.Range(min=0.1))
    quantity = fields.Int(required=True, validate=validate.Range(min=1))
    material_grade = fields.Str(allow_none=True, validate=validate.Length(max=20))
    quality_grade = fields.Str(allow_none=True, validate=validate.Length(max=10))
    tolerance = fields.Float(allow_none=True, validate=validate.Range(min=0, max=1))
    allow_welding = fields.Bool(load_default=True)
    max_welding_segments = fields.Int(allow_none=True, validate=validate.Range(min=1))


class OptimizationConfigSchema(Schema):
    """优化配置数据模式"""
    algorithm_type = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=50)
    )
    max_iterations = fields.Int(allow_none=True, validate=validate.Range(min=1, max=10000))
    tolerance = fields.Float(allow_none=True, validate=validate.Range(min=0, max=1))
    use_welding = fields.Bool(load_default=True)
    max_welding_segments = fields.Int(allow_none=True, validate=validate.Range(min=1, max=10))
    waste_threshold = fields.Float(allow_none=True, validate=validate.Range(min=0, max=1))
    priority_weights = fields.Dict(allow_none=True)
    constraints = fields.Dict(allow_none=True)
    
    
class ReserveSchema(Schema):
    """预留钢材数据模式"""
    quantity = fields.Int(required=True, validate=validate.Range(min=1))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=500))


class SteelMatchingSchema(Schema):
    """钢材匹配查询模式"""
    specification = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    cross_section = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    length = fields.Float(required=True, validate=validate.Range(min=0.1))
    quantity = fields.Int(required=True, validate=validate.Range(min=1))
    material_grade = fields.Str(allow_none=True, validate=validate.Length(max=20))
    quality_grade = fields.Str(allow_none=True, validate=validate.Length(max=10))
    tolerance = fields.Float(allow_none=True, validate=validate.Range(min=0, max=1))


class OptimizationRequestSchema(Schema):
    """优化建议请求模式"""
    design_steels = fields.List(
        fields.Nested(DesignSteelSchema), 
        required=True, 
        validate=validate.Length(min=1, max=50)
    )
    optimization_type = fields.Str(
        load_default='cost', 
        validate=validate.OneOf(['cost', 'waste', 'time', 'comprehensive'])
    )
    constraints = fields.Dict(allow_none=True)


class BatchOperationSchema(Schema):
    """批量操作数据模式"""
    ids = fields.List(
        fields.Int(validate=validate.Range(min=1)), 
        required=True, 
        validate=validate.Length(min=1, max=100)
    )
    operation = fields.Str(
        required=True, 
        validate=validate.OneOf(['delete', 'reserve', 'release', 'update_location'])
    )
    data = fields.Dict(allow_none=True)


class ExportConfigSchema(Schema):
    """导出配置数据模式"""
    format = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=100)
    )
    include_summary = fields.Bool(load_default=True)
    include_details = fields.Bool(load_default=True)
    template_id = fields.Int(allow_none=True, validate=validate.Range(min=1))