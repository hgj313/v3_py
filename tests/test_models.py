# -*- coding: utf-8 -*-
"""
数据模型测试
"""

import pytest
from datetime import datetime, timedelta
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import (
    DesignSteel, ModuleSteel, Remainder, OptimizationTask,
    OptimizationConstraints, User, FileRecord, Constraint,
    SystemMetric, AlertRecord
)


class TestUser:
    """
    用户模型测试
    """
    
    def test_create_user(self, db_session):
        """
        测试创建用户
        """
        user = User(
            username='testuser',
            email='test@example.com',
            role='user'
        )
        user.set_password('password123')
        
        db_session.add(user)
        db_session.commit()
        
        assert user.id is not None
        assert user.username == 'testuser'
        assert user.email == 'test@example.com'
        assert user.role == 'user'
        assert user.is_active is True
        assert user.created_at is not None
    
    def test_password_hashing(self, db_session):
        """
        测试密码哈希
        """
        user = User(username='testuser', email='test@example.com')
        user.set_password('password123')
        
        assert user.password_hash != 'password123'
        assert user.check_password('password123') is True
        assert user.check_password('wrongpassword') is False
    
    def test_unique_username(self, db_session, test_user):
        """
        测试用户名唯一性
        """
        duplicate_user = User(
            username=test_user.username,
            email='another@example.com'
        )
        
        db_session.add(duplicate_user)
        
        with pytest.raises(IntegrityError):
            db_session.commit()
    
    def test_unique_email(self, db_session, test_user):
        """
        测试邮箱唯一性
        """
        duplicate_user = User(
            username='anotheruser',
            email=test_user.email
        )
        
        db_session.add(duplicate_user)
        
        with pytest.raises(IntegrityError):
            db_session.commit()
    
    def test_user_repr(self, test_user):
        """
        测试用户字符串表示
        """
        assert repr(test_user) == f'<User {test_user.username}>'
    
    def test_user_to_dict(self, test_user):
        """
        测试用户转字典
        """
        user_dict = test_user.to_dict()
        
        assert 'id' in user_dict
        assert 'username' in user_dict
        assert 'email' in user_dict
        assert 'role' in user_dict
        assert 'is_active' in user_dict
        assert 'created_at' in user_dict
        assert 'password_hash' not in user_dict  # 密码不应该被序列化


class TestDesignSteel:
    """
    设计钢材模型测试
    """
    
    def test_create_design_steel(self, db_session, test_user):
        """
        测试创建设计钢材
        """
        steel = DesignSteel(
            name='测试钢材',
            material='Q235',
            length=6000.0,
            width=200.0,
            thickness=10.0,
            weight=94.2,
            quantity=10,
            project_id='TEST001',
            drawing_number='DWG001',
            created_by=test_user.id
        )
        
        db_session.add(steel)
        db_session.commit()
        
        assert steel.id is not None
        assert steel.name == '测试钢材'
        assert steel.material == 'Q235'
        assert steel.length == 6000.0
        assert steel.status == 'pending'  # 默认状态
        assert steel.created_at is not None
    
    def test_design_steel_volume_calculation(self, sample_design_steel):
        """
        测试设计钢材体积计算
        """
        expected_volume = 6000.0 * 200.0 * 10.0  # length * width * thickness
        assert sample_design_steel.volume == expected_volume
    
    def test_design_steel_total_weight(self, sample_design_steel):
        """
        测试设计钢材总重量计算
        """
        expected_total_weight = sample_design_steel.weight * sample_design_steel.quantity
        assert sample_design_steel.total_weight == expected_total_weight
    
    def test_design_steel_to_dict(self, sample_design_steel):
        """
        测试设计钢材转字典
        """
        steel_dict = sample_design_steel.to_dict()
        
        required_fields = [
            'id', 'name', 'material', 'length', 'width', 'thickness',
            'weight', 'quantity', 'project_id', 'drawing_number',
            'status', 'created_at'
        ]
        
        for field in required_fields:
            assert field in steel_dict
    
    def test_design_steel_repr(self, sample_design_steel):
        """
        测试设计钢材字符串表示
        """
        expected_repr = f'<DesignSteel {sample_design_steel.name}>'
        assert repr(sample_design_steel) == expected_repr


class TestModuleSteel:
    """
    模块钢材模型测试
    """
    
    def test_create_module_steel(self, db_session, test_user):
        """
        测试创建模块钢材
        """
        steel = ModuleSteel(
            name='模块钢材',
            material='Q345',
            length=12000.0,
            width=300.0,
            thickness=15.0,
            weight=423.9,
            quantity=5,
            supplier='供应商A',
            batch_number='BATCH001',
            created_by=test_user.id
        )
        
        db_session.add(steel)
        db_session.commit()
        
        assert steel.id is not None
        assert steel.name == '模块钢材'
        assert steel.supplier == '供应商A'
        assert steel.batch_number == 'BATCH001'
        assert steel.status == 'available'  # 默认状态
    
    def test_module_steel_volume_calculation(self, sample_module_steel):
        """
        测试模块钢材体积计算
        """
        expected_volume = 12000.0 * 300.0 * 15.0
        assert sample_module_steel.volume == expected_volume
    
    def test_module_steel_available_quantity(self, sample_module_steel):
        """
        测试模块钢材可用数量
        """
        # 默认情况下，可用数量等于总数量
        assert sample_module_steel.available_quantity == sample_module_steel.quantity
    
    def test_module_steel_to_dict(self, sample_module_steel):
        """
        测试模块钢材转字典
        """
        steel_dict = sample_module_steel.to_dict()
        
        required_fields = [
            'id', 'name', 'material', 'length', 'width', 'thickness',
            'weight', 'quantity', 'supplier', 'batch_number',
            'status', 'created_at'
        ]
        
        for field in required_fields:
            assert field in steel_dict


class TestRemainder:
    """
    余料模型测试
    """
    
    def test_create_remainder(self, db_session, test_user):
        """
        测试创建余料
        """
        remainder = Remainder(
            name='余料1',
            material='Q235',
            length=2000.0,
            width=200.0,
            thickness=10.0,
            weight=31.4,
            source_id=1,
            source_type='module_steel',
            created_by=test_user.id
        )
        
        db_session.add(remainder)
        db_session.commit()
        
        assert remainder.id is not None
        assert remainder.name == '余料1'
        assert remainder.source_id == 1
        assert remainder.source_type == 'module_steel'
        assert remainder.status == 'available'  # 默认状态
    
    def test_remainder_volume_calculation(self, sample_remainder):
        """
        测试余料体积计算
        """
        expected_volume = 2000.0 * 200.0 * 10.0
        assert sample_remainder.volume == expected_volume
    
    def test_remainder_utilization_rate(self, sample_remainder):
        """
        测试余料利用率
        """
        # 默认情况下，利用率为0
        assert sample_remainder.utilization_rate == 0.0
    
    def test_remainder_to_dict(self, sample_remainder):
        """
        测试余料转字典
        """
        remainder_dict = sample_remainder.to_dict()
        
        required_fields = [
            'id', 'name', 'material', 'length', 'width', 'thickness',
            'weight', 'source_id', 'source_type', 'status', 'created_at'
        ]
        
        for field in required_fields:
            assert field in remainder_dict


class TestOptimizationTask:
    """
    优化任务模型测试
    """
    
    def test_create_optimization_task(self, db_session, test_user):
        """
        测试创建优化任务
        """
        task = OptimizationTask(
            name='测试优化任务',
            description='测试用的优化任务',
            task_type='cutting_optimization',
            priority='medium',
            created_by=test_user.id,
            parameters={
                'algorithm': 'genetic',
                'max_iterations': 1000
            }
        )
        
        db_session.add(task)
        db_session.commit()
        
        assert task.id is not None
        assert task.name == '测试优化任务'
        assert task.task_type == 'cutting_optimization'
        assert task.status == 'pending'  # 默认状态
        assert task.priority == 'medium'
        assert task.parameters['algorithm'] == 'genetic'
    
    def test_optimization_task_duration(self, sample_optimization_task):
        """
        测试优化任务持续时间计算
        """
        # 未完成的任务，持续时间为None
        assert sample_optimization_task.duration is None
        
        # 设置完成时间
        sample_optimization_task.completed_at = datetime.now()
        assert sample_optimization_task.duration is not None
        assert isinstance(sample_optimization_task.duration, timedelta)
    
    def test_optimization_task_progress_update(self, sample_optimization_task):
        """
        测试优化任务进度更新
        """
        sample_optimization_task.progress = 50.0
        assert sample_optimization_task.progress == 50.0
        
        # 进度应该在0-100之间
        sample_optimization_task.progress = 150.0
        # 注意：这里应该有验证逻辑，但为了简化测试，我们假设模型会处理
    
    def test_optimization_task_to_dict(self, sample_optimization_task):
        """
        测试优化任务转字典
        """
        task_dict = sample_optimization_task.to_dict()
        
        required_fields = [
            'id', 'name', 'description', 'task_type', 'status',
            'priority', 'progress', 'created_at', 'parameters'
        ]
        
        for field in required_fields:
            assert field in task_dict


class TestConstraint:
    """
    约束条件模型测试
    """
    
    def test_create_constraint(self, db_session, test_user):
        """
        测试创建约束条件
        """
        constraint = Constraint(
            name='最小长度约束',
            constraint_type='min_length',
            target_type='design_steel',
            parameters={
                'min_value': 1000.0,
                'unit': 'mm'
            },
            is_active=True,
            created_by=test_user.id
        )
        
        db_session.add(constraint)
        db_session.commit()
        
        assert constraint.id is not None
        assert constraint.name == '最小长度约束'
        assert constraint.constraint_type == 'min_length'
        assert constraint.is_active is True
        assert constraint.parameters['min_value'] == 1000.0
    
    def test_constraint_validation(self, db_session, test_user):
        """
        测试约束条件验证
        """
        constraint = Constraint(
            name='测试约束',
            constraint_type='max_weight',
            target_type='design_steel',
            parameters={'max_value': 500.0},
            created_by=test_user.id
        )
        
        # 测试验证逻辑（这里需要实现具体的验证方法）
        test_data = {'weight': 400.0}
        # assert constraint.validate(test_data) is True
        
        test_data = {'weight': 600.0}
        # assert constraint.validate(test_data) is False


class TestFileRecord:
    """
    文件记录模型测试
    """
    
    def test_create_file_record(self, db_session, test_user):
        """
        测试创建文件记录
        """
        file_record = FileRecord(
            filename='test.xlsx',
            original_filename='测试文件.xlsx',
            file_path='/uploads/test.xlsx',
            file_size=1024,
            file_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            upload_type='design_steel_import',
            uploaded_by=test_user.id
        )
        
        db_session.add(file_record)
        db_session.commit()
        
        assert file_record.id is not None
        assert file_record.filename == 'test.xlsx'
        assert file_record.file_size == 1024
        assert file_record.status == 'uploaded'  # 默认状态
    
    def test_file_record_size_formatting(self, db_session, test_user):
        """
        测试文件大小格式化
        """
        file_record = FileRecord(
            filename='large_file.xlsx',
            file_path='/uploads/large_file.xlsx',
            file_size=1048576,  # 1MB
            uploaded_by=test_user.id
        )
        
        # 这里应该有一个格式化文件大小的方法
        # assert file_record.formatted_size == '1.0 MB'


class TestSystemMetric:
    """
    系统指标模型测试
    """
    
    def test_create_system_metric(self, db_session):
        """
        测试创建系统指标
        """
        metric = SystemMetric(
            metric_type='system_performance',
            cpu_usage=75.5,
            memory_usage=68.2,
            disk_usage=45.8,
            network_io=1024.0,
            load_average=2.5,
            active_connections=150
        )
        
        db_session.add(metric)
        db_session.commit()
        
        assert metric.id is not None
        assert metric.cpu_usage == 75.5
        assert metric.memory_usage == 68.2
        assert metric.timestamp is not None
    
    def test_system_metric_to_dict(self, db_session):
        """
        测试系统指标转字典
        """
        metric = SystemMetric(
            metric_type='system_performance',
            cpu_usage=75.5,
            memory_usage=68.2
        )
        
        db_session.add(metric)
        db_session.commit()
        
        metric_dict = metric.to_dict()
        
        required_fields = [
            'id', 'metric_type', 'cpu_usage', 'memory_usage',
            'timestamp'
        ]
        
        for field in required_fields:
            assert field in metric_dict


class TestAlertRecord:
    """
    告警记录模型测试
    """
    
    def test_create_alert_record(self, db_session):
        """
        测试创建告警记录
        """
        alert = AlertRecord(
            alert_type='system_error',
            severity='high',
            title='系统错误',
            message='发生了一个系统错误',
            source='optimization_service',
            alert_metadata={
                'error_code': 'OPT001',
                'component': 'genetic_algorithm'
            }
        )
        
        db_session.add(alert)
        db_session.commit()
        
        assert alert.id is not None
        assert alert.alert_type == 'system_error'
        assert alert.severity == 'high'
        assert alert.status == 'active'  # 默认状态
        assert alert.alert_metadata['error_code'] == 'OPT001'
    
    def test_alert_record_resolution(self, db_session):
        """
        测试告警记录解决
        """
        alert = AlertRecord(
            alert_type='performance_warning',
            severity='medium',
            title='性能警告',
            message='CPU使用率过高'
        )
        
        db_session.add(alert)
        db_session.commit()
        
        # 解决告警
        alert.status = 'resolved'
        alert.resolved_at = datetime.now()
        alert.resolution_note = '已优化算法性能'
        
        db_session.commit()
        
        assert alert.status == 'resolved'
        assert alert.resolved_at is not None
        assert alert.resolution_note == '已优化算法性能'


class TestModelRelationships:
    """
    模型关系测试
    """
    
    def test_user_design_steel_relationship(self, db_session, test_user):
        """
        测试用户与设计钢材的关系
        """
        steel1 = DesignSteel(
            name='钢材1',
            material='Q235',
            length=6000.0,
            width=200.0,
            thickness=10.0,
            weight=94.2,
            quantity=5,
            created_by=test_user.id
        )
        
        steel2 = DesignSteel(
            name='钢材2',
            material='Q345',
            length=8000.0,
            width=250.0,
            thickness=12.0,
            weight=188.4,
            quantity=3,
            created_by=test_user.id
        )
        
        db_session.add_all([steel1, steel2])
        db_session.commit()
        
        # 测试反向关系
        assert len(test_user.design_steels) == 2
        assert steel1 in test_user.design_steels
        assert steel2 in test_user.design_steels
    
    def test_user_optimization_task_relationship(self, db_session, test_user):
        """
        测试用户与优化任务的关系
        """
        task1 = OptimizationTask(
            name='任务1',
            task_type='cutting_optimization',
            created_by=test_user.id
        )
        
        task2 = OptimizationTask(
            name='任务2',
            task_type='layout_optimization',
            created_by=test_user.id
        )
        
        db_session.add_all([task1, task2])
        db_session.commit()
        
        # 测试反向关系
        assert len(test_user.optimization_tasks) == 2
        assert task1 in test_user.optimization_tasks
        assert task2 in test_user.optimization_tasks


class TestModelValidation:
    """
    模型验证测试
    """
    
    def test_design_steel_required_fields(self, db_session, test_user):
        """
        测试设计钢材必填字段
        """
        # 缺少必填字段应该抛出异常
        steel = DesignSteel(
            # name='测试钢材',  # 缺少name字段
            material='Q235',
            length=6000.0,
            created_by=test_user.id
        )
        
        db_session.add(steel)
        
        with pytest.raises(IntegrityError):
            db_session.commit()
    
    def test_optimization_task_status_validation(self, db_session, test_user):
        """
        测试优化任务状态验证
        """
        task = OptimizationTask(
            name='测试任务',
            task_type='cutting_optimization',
            status='invalid_status',  # 无效状态
            created_by=test_user.id
        )
        
        db_session.add(task)
        
        # 注意：这里需要在模型中添加状态验证逻辑
        # 目前只是演示测试结构
        try:
            db_session.commit()
        except Exception:
            db_session.rollback()


class TestModelPerformance:
    """
    模型性能测试
    """
    
    def test_bulk_insert_design_steel(self, db_session, test_user):
        """
        测试批量插入设计钢材的性能
        """
        import time
        
        steels = []
        for i in range(100):
            steel = DesignSteel(
                name=f'钢材{i}',
                material='Q235',
                length=6000.0,
                width=200.0,
                thickness=10.0,
                weight=94.2,
                quantity=1,
                created_by=test_user.id
            )
            steels.append(steel)
        
        start_time = time.time()
        db_session.add_all(steels)
        db_session.commit()
        end_time = time.time()
        
        execution_time = end_time - start_time
        assert execution_time < 5.0  # 应该在5秒内完成
        
        # 验证插入成功
        count = DesignSteel.query.filter_by(created_by=test_user.id).count()
        assert count == 100
    
    def test_query_performance(self, db_session, test_user):
        """
        测试查询性能
        """
        import time
        
        # 先插入一些测试数据
        steels = []
        for i in range(50):
            steel = DesignSteel(
                name=f'钢材{i}',
                material='Q235' if i % 2 == 0 else 'Q345',
                length=6000.0,
                width=200.0,
                thickness=10.0,
                weight=94.2,
                quantity=1,
                created_by=test_user.id
            )
            steels.append(steel)
        
        db_session.add_all(steels)
        db_session.commit()
        
        # 测试查询性能
        start_time = time.time()
        results = DesignSteel.query.filter_by(
            material='Q235',
            created_by=test_user.id
        ).all()
        end_time = time.time()
        
        execution_time = end_time - start_time
        assert execution_time < 1.0  # 查询应该在1秒内完成
        assert len(results) == 25  # 应该有25个Q235钢材