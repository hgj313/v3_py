# -*- coding: utf-8 -*-
"""
测试配置文件
定义pytest fixtures和测试环境配置
"""

import os
import sys
import tempfile
import pytest
from datetime import datetime
from unittest.mock import Mock, patch
from pathlib import Path

# 添加backend目录到Python路径
backend_root = Path(__file__).parent.parent / 'backend'
sys.path.insert(0, str(backend_root))

from app import create_app, db
from app.models import DesignSteel, ModuleSteel, Remainder, OptimizationTask, User
from app.config import TestingConfig


@pytest.fixture(scope='session')
def app():
    """
    创建测试应用实例
    """
    # 创建临时数据库文件
    db_fd, db_path = tempfile.mkstemp()
    
    # 配置测试环境
    test_config = {
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}',
        'SQLALCHEMY_TRACK_MODIFICATIONS': False,
        'WTF_CSRF_ENABLED': False,
        'SECRET_KEY': 'test-secret-key',
        'JWT_SECRET_KEY': 'test-jwt-secret',
        'CELERY_TASK_ALWAYS_EAGER': True,
        'CELERY_TASK_EAGER_PROPAGATES': True,
        'REDIS_URL': 'redis://localhost:6379/15',  # 使用测试数据库
        'UPLOAD_FOLDER': tempfile.mkdtemp(),
        'MAX_CONTENT_LENGTH': 16 * 1024 * 1024,  # 16MB
    }
    
    app = create_app(test_config)
    
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()
    
    # 清理临时文件
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    """
    创建测试客户端
    """
    return app.test_client()


@pytest.fixture
def runner(app):
    """
    创建CLI测试运行器
    """
    return app.test_cli_runner()


@pytest.fixture
def db_session(app):
    """
    创建数据库会话
    """
    with app.app_context():
        yield db.session
        db.session.rollback()
        db.session.remove()


@pytest.fixture
def test_user(db_session):
    """
    创建测试用户
    """
    user = User(
        username='testuser',
        email='test@example.com',
        role='user',
        is_active=True,
        created_at=datetime.now()
    )
    user.set_password('testpassword')
    
    db_session.add(user)
    db_session.commit()
    
    return user


@pytest.fixture
def admin_user(db_session):
    """
    创建管理员用户
    """
    user = User(
        username='admin',
        email='admin@example.com',
        role='admin',
        is_active=True,
        created_at=datetime.now()
    )
    user.set_password('adminpassword')
    
    db_session.add(user)
    db_session.commit()
    
    return user


@pytest.fixture
def auth_headers(client, test_user):
    """
    获取认证头信息
    """
    # 登录获取token
    response = client.post('/api/auth/login', json={
        'username': test_user.username,
        'password': 'testpassword'
    })
    
    assert response.status_code == 200
    data = response.get_json()
    token = data['data']['access_token']
    
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
def admin_headers(client, admin_user):
    """
    获取管理员认证头信息
    """
    # 登录获取token
    response = client.post('/api/auth/login', json={
        'username': admin_user.username,
        'password': 'adminpassword'
    })
    
    assert response.status_code == 200
    data = response.get_json()
    token = data['data']['access_token']
    
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
def sample_design_steel(db_session, test_user):
    """
    创建示例设计钢材
    """
    steel = DesignSteel(
        name='测试钢材1',
        material='Q235',
        length=6000.0,
        width=200.0,
        thickness=10.0,
        weight=94.2,
        quantity=10,
        project_id='TEST001',
        drawing_number='DWG001',
        status='pending',
        created_by=test_user.id,
        created_at=datetime.now()
    )
    
    db_session.add(steel)
    db_session.commit()
    
    return steel


@pytest.fixture
def sample_module_steel(db_session, test_user):
    """
    创建示例模块钢材
    """
    steel = ModuleSteel(
        name='模块钢材1',
        material='Q345',
        length=12000.0,
        width=300.0,
        thickness=15.0,
        weight=423.9,
        quantity=5,
        supplier='供应商A',
        batch_number='BATCH001',
        status='available',
        created_by=test_user.id,
        created_at=datetime.now()
    )
    
    db_session.add(steel)
    db_session.commit()
    
    return steel


@pytest.fixture
def sample_remainder(db_session, test_user):
    """
    创建示例余料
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
        status='available',
        created_by=test_user.id,
        created_at=datetime.now()
    )
    
    db_session.add(remainder)
    db_session.commit()
    
    return remainder


@pytest.fixture
def sample_optimization_task(db_session, test_user):
    """
    创建示例优化任务
    """
    task = OptimizationTask(
        name='测试优化任务',
        description='测试用的优化任务',
        task_type='cutting_optimization',
        status='pending',
        priority='medium',
        created_by=test_user.id,
        created_at=datetime.now(),
        parameters={
            'algorithm': 'genetic',
            'max_iterations': 1000,
            'population_size': 50
        }
    )
    
    db_session.add(task)
    db_session.commit()
    
    return task


@pytest.fixture
def mock_celery_task():
    """
    模拟Celery任务
    """
    with patch('app.tasks.optimization.optimize_steel_task.apply_async') as mock_task:
        mock_result = Mock()
        mock_result.id = 'test-task-id'
        mock_result.state = 'PENDING'
        mock_result.result = None
        mock_task.return_value = mock_result
        yield mock_task


@pytest.fixture
def mock_redis():
    """
    模拟Redis连接
    """
    with patch('app.utils.cache.redis_client') as mock_redis:
        mock_redis.get.return_value = None
        mock_redis.set.return_value = True
        mock_redis.delete.return_value = True
        mock_redis.exists.return_value = False
        yield mock_redis


@pytest.fixture
def mock_file_upload():
    """
    模拟文件上传
    """
    from werkzeug.datastructures import FileStorage
    from io import BytesIO
    
    # 创建模拟的Excel文件内容
    excel_content = b'\x50\x4b\x03\x04'  # ZIP文件头（Excel是ZIP格式）
    
    file_storage = FileStorage(
        stream=BytesIO(excel_content),
        filename='test.xlsx',
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    
    return file_storage


@pytest.fixture
def mock_optimization_service():
    """
    模拟优化服务
    """
    with patch('app.services.optimization_service.OptimizationService') as mock_service:
        mock_instance = Mock()
        mock_instance.optimize.return_value = {
            'success': True,
            'result': {
                'total_utilization': 85.5,
                'waste_percentage': 14.5,
                'cutting_plans': []
            },
            'execution_time': 2.5
        }
        mock_service.return_value = mock_instance
        yield mock_service


@pytest.fixture
def mock_file_service():
    """
    模拟文件服务
    """
    with patch('app.services.file_service.FileService') as mock_service:
        mock_instance = Mock()
        mock_instance.upload_file.return_value = {
            'success': True,
            'file_id': 'test-file-id',
            'filename': 'test.xlsx',
            'file_path': '/tmp/test.xlsx'
        }
        mock_instance.validate_file.return_value = {
            'valid': True,
            'errors': []
        }
        mock_service.return_value = mock_instance
        yield mock_service


@pytest.fixture
def mock_export_service():
    """
    模拟导出服务
    """
    with patch('app.services.export_service.ExportService') as mock_service:
        mock_instance = Mock()
        mock_instance.export_optimization_report.return_value = {
            'success': True,
            'export_id': 'test-export-id',
            'file_path': '/tmp/report.xlsx',
            'download_url': '/api/export/download/test-export-id'
        }
        mock_service.return_value = mock_instance
        yield mock_service


@pytest.fixture
def mock_notification_service():
    """
    模拟通知服务
    """
    with patch('app.services.notification_service.NotificationService') as mock_service:
        mock_instance = Mock()
        mock_instance.send_notification.return_value = {
            'success': True,
            'notification_id': 'test-notification-id'
        }
        mock_service.return_value = mock_instance
        yield mock_service


# 测试数据生成器
class TestDataGenerator:
    """
    测试数据生成器
    """
    
    @staticmethod
    def create_design_steel_data(**kwargs):
        """
        创建设计钢材测试数据
        """
        default_data = {
            'name': '测试钢材',
            'material': 'Q235',
            'length': 6000.0,
            'width': 200.0,
            'thickness': 10.0,
            'weight': 94.2,
            'quantity': 10,
            'project_id': 'TEST001',
            'drawing_number': 'DWG001'
        }
        default_data.update(kwargs)
        return default_data
    
    @staticmethod
    def create_module_steel_data(**kwargs):
        """
        创建模块钢材测试数据
        """
        default_data = {
            'name': '模块钢材',
            'material': 'Q345',
            'length': 12000.0,
            'width': 300.0,
            'thickness': 15.0,
            'weight': 423.9,
            'quantity': 5,
            'supplier': '供应商A',
            'batch_number': 'BATCH001'
        }
        default_data.update(kwargs)
        return default_data
    
    @staticmethod
    def create_optimization_task_data(**kwargs):
        """
        创建优化任务测试数据
        """
        default_data = {
            'name': '测试优化任务',
            'description': '测试用的优化任务',
            'task_type': 'cutting_optimization',
            'priority': 'medium',
            'parameters': {
                'algorithm': 'genetic',
                'max_iterations': 1000,
                'population_size': 50
            }
        }
        default_data.update(kwargs)
        return default_data


@pytest.fixture
def test_data_generator():
    """
    测试数据生成器fixture
    """
    return TestDataGenerator


# 测试工具函数
def assert_response_success(response, expected_status=200):
    """
    断言响应成功
    
    Args:
        response: Flask测试响应对象
        expected_status: 期望的状态码
    """
    assert response.status_code == expected_status
    assert response.is_json
    data = response.get_json()
    assert 'success' in data
    assert data['success'] is True
    return data


def assert_response_error(response, expected_status=400):
    """
    断言响应错误
    
    Args:
        response: Flask测试响应对象
        expected_status: 期望的状态码
    """
    assert response.status_code == expected_status
    assert response.is_json
    data = response.get_json()
    assert 'success' in data
    assert data['success'] is False
    assert 'error' in data
    return data


def assert_pagination_response(response, expected_status=200):
    """
    断言分页响应
    
    Args:
        response: Flask测试响应对象
        expected_status: 期望的状态码
    """
    data = assert_response_success(response, expected_status)
    assert 'data' in data
    assert 'pagination' in data
    
    pagination = data['pagination']
    assert 'page' in pagination
    assert 'per_page' in pagination
    assert 'total' in pagination
    assert 'pages' in pagination
    
    return data


# 性能测试装饰器
def performance_test(max_time=1.0):
    """
    性能测试装饰器
    
    Args:
        max_time: 最大执行时间（秒）
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            import time
            start_time = time.time()
            result = func(*args, **kwargs)
            end_time = time.time()
            execution_time = end_time - start_time
            assert execution_time <= max_time, f"测试执行时间 {execution_time:.2f}s 超过限制 {max_time}s"
            return result
        return wrapper
    return decorator