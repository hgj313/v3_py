# -*- coding: utf-8 -*-
"""
API控制器测试
"""

import pytest
import json
from unittest.mock import patch, Mock
from datetime import datetime

from app.models import (
    DesignSteel, ModuleSteel, Remainder, OptimizationTask,
    OptimizationConstraints
)
from app.utils.exceptions import ValidationError, OptimizationError


class TestAuthAPI:
    """
    认证API测试
    """
    
    def test_login_success(self, client, test_user):
        """
        测试登录成功
        """
        login_data = {
            'username': test_user.username,
            'password': 'testpassword'
        }
        
        response = client.post('/api/auth/login', json=login_data)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert 'access_token' in data['data']
        assert 'refresh_token' in data['data']
        assert data['data']['user']['username'] == test_user.username
    
    def test_login_invalid_credentials(self, client, test_user):
        """
        测试登录失败 - 无效凭据
        """
        login_data = {
            'username': test_user.username,
            'password': 'wrongpassword'
        }
        
        response = client.post('/api/auth/login', json=login_data)
        
        assert response.status_code == 401
        data = response.get_json()
        assert data['success'] is False
        assert '用户名或密码错误' in data['message']
    
    def test_login_missing_fields(self, client):
        """
        测试登录失败 - 缺少字段
        """
        login_data = {
            'username': 'testuser'
            # 缺少password字段
        }
        
        response = client.post('/api/auth/login', json=login_data)
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['success'] is False
        assert '缺少必填字段' in data['message']
    
    def test_register_success(self, client):
        """
        测试注册成功
        """
        register_data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'password123',
            'confirm_password': 'password123'
        }
        
        response = client.post('/api/auth/register', json=register_data)
        
        assert response.status_code == 201
        data = response.get_json()
        assert data['success'] is True
        assert data['data']['user']['username'] == 'newuser'
    
    def test_register_duplicate_username(self, client, test_user):
        """
        测试注册失败 - 用户名重复
        """
        register_data = {
            'username': test_user.username,
            'email': 'another@example.com',
            'password': 'password123',
            'confirm_password': 'password123'
        }
        
        response = client.post('/api/auth/register', json=register_data)
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['success'] is False
        assert '用户名已存在' in data['message']
    
    def test_refresh_token(self, client, auth_headers):
        """
        测试刷新令牌
        """
        # 首先获取refresh_token
        login_response = client.post('/api/auth/login', json={
            'username': 'testuser',
            'password': 'password123'
        })
        
        refresh_token = login_response.get_json()['data']['refresh_token']
        
        response = client.post('/api/auth/refresh', json={
            'refresh_token': refresh_token
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert 'access_token' in data['data']
    
    def test_logout(self, client, auth_headers):
        """
        测试登出
        """
        response = client.post('/api/auth/logout', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['message'] == '登出成功'


class TestDesignSteelAPI:
    """
    设计钢材API测试
    """
    
    def test_get_design_steels(self, client, auth_headers, sample_design_steel):
        """
        测试获取设计钢材列表
        """
        response = client.get('/api/design-steels', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert 'items' in data['data']
        assert 'pagination' in data['data']
        assert len(data['data']['items']) >= 1
    
    def test_get_design_steel_by_id(self, client, auth_headers, sample_design_steel):
        """
        测试根据ID获取设计钢材
        """
        response = client.get(f'/api/design-steels/{sample_design_steel.id}', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['data']['id'] == sample_design_steel.id
        assert data['data']['name'] == sample_design_steel.name
    
    def test_create_design_steel(self, client, auth_headers):
        """
        测试创建设计钢材
        """
        steel_data = {
            'name': '新钢材',
            'material': 'Q235',
            'length': 6000.0,
            'width': 200.0,
            'thickness': 10.0,
            'weight': 94.2,
            'quantity': 5,
            'project_id': 'PRJ001',
            'drawing_number': 'DWG001'
        }
        
        response = client.post('/api/design-steels', json=steel_data, headers=auth_headers)
        
        assert response.status_code == 201
        data = response.get_json()
        assert data['success'] is True
        assert data['data']['name'] == '新钢材'
        assert data['data']['material'] == 'Q235'
    
    def test_create_design_steel_validation_error(self, client, auth_headers):
        """
        测试创建设计钢材 - 验证错误
        """
        steel_data = {
            'name': '',  # 空名称
            'material': 'Q235',
            'length': -1000.0,  # 负长度
            'width': 200.0,
            'thickness': 10.0
        }
        
        response = client.post('/api/design-steels', json=steel_data, headers=auth_headers)
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['success'] is False
        assert 'validation_errors' in data
    
    def test_update_design_steel(self, client, auth_headers, sample_design_steel):
        """
        测试更新设计钢材
        """
        update_data = {
            'name': '更新的钢材名称',
            'quantity': 10
        }
        
        response = client.put(
            f'/api/design-steels/{sample_design_steel.id}',
            json=update_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['data']['name'] == '更新的钢材名称'
        assert data['data']['quantity'] == 10
    
    def test_delete_design_steel(self, client, auth_headers, sample_design_steel):
        """
        测试删除设计钢材
        """
        response = client.delete(
            f'/api/design-steels/{sample_design_steel.id}',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['message'] == '删除成功'
        
        # 验证已删除
        get_response = client.get(
            f'/api/design-steels/{sample_design_steel.id}',
            headers=auth_headers
        )
        assert get_response.status_code == 404
    
    def test_search_design_steels(self, client, auth_headers, sample_design_steel):
        """
        测试搜索设计钢材
        """
        response = client.get(
            '/api/design-steels/search',
            query_string={'q': sample_design_steel.material},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert len(data['data']['items']) >= 1
    
    def test_filter_design_steels(self, client, auth_headers, sample_design_steel):
        """
        测试过滤设计钢材
        """
        response = client.get(
            '/api/design-steels',
            query_string={
                'material': sample_design_steel.material,
                'status': 'pending'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        for item in data['data']['items']:
            assert item['material'] == sample_design_steel.material


class TestModuleSteelAPI:
    """
    模块钢材API测试
    """
    
    def test_get_module_steels(self, client, auth_headers, sample_module_steel):
        """
        测试获取模块钢材列表
        """
        response = client.get('/api/module-steels', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert len(data['data']['items']) >= 1
    
    def test_create_module_steel(self, client, auth_headers):
        """
        测试创建模块钢材
        """
        steel_data = {
            'name': '新模块钢材',
            'material': 'Q345',
            'length': 12000.0,
            'width': 300.0,
            'thickness': 15.0,
            'weight': 423.9,
            'quantity': 5,
            'supplier': '供应商A',
            'batch_number': 'BATCH001'
        }
        
        response = client.post('/api/module-steels', json=steel_data, headers=auth_headers)
        
        assert response.status_code == 201
        data = response.get_json()
        assert data['success'] is True
        assert data['data']['name'] == '新模块钢材'
        assert data['data']['supplier'] == '供应商A'
    
    def test_update_module_steel_quantity(self, client, auth_headers, sample_module_steel):
        """
        测试更新模块钢材数量
        """
        update_data = {
            'quantity': 20,
            'available_quantity': 18
        }
        
        response = client.put(
            f'/api/module-steels/{sample_module_steel.id}',
            json=update_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['data']['quantity'] == 20
        assert data['data']['available_quantity'] == 18


class TestOptimizationAPI:
    """
    优化API测试
    """
    
    def test_create_optimization_task(self, client, auth_headers):
        """
        测试创建优化任务
        """
        task_data = {
            'name': '测试优化任务',
            'description': '测试描述',
            'task_type': 'cutting_optimization',
            'priority': 'medium',
            'parameters': {
                'algorithm': 'genetic',
                'max_iterations': 1000,
                'population_size': 50
            }
        }
        
        with patch('app.tasks.optimization.optimize_steel_task.delay') as mock_task:
            mock_task.return_value.id = 'task_123'
            
            response = client.post('/api/optimization/tasks', json=task_data, headers=auth_headers)
            
            assert response.status_code == 201
            data = response.get_json()
            assert data['success'] is True
            assert data['data']['name'] == '测试优化任务'
            assert data['data']['status'] == 'pending'
            mock_task.assert_called_once()
    
    def test_get_optimization_tasks(self, client, auth_headers, sample_optimization_task):
        """
        测试获取优化任务列表
        """
        response = client.get('/api/optimization/tasks', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert len(data['data']['items']) >= 1
    
    def test_get_optimization_task_by_id(self, client, auth_headers, sample_optimization_task):
        """
        测试根据ID获取优化任务
        """
        response = client.get(
            f'/api/optimization/tasks/{sample_optimization_task.id}',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['data']['id'] == sample_optimization_task.id
    
    def test_start_optimization(self, client, auth_headers, sample_optimization_task):
        """
        测试启动优化
        """
        with patch('app.tasks.optimization.optimize_steel_task.delay') as mock_task:
            mock_task.return_value.id = 'celery_task_123'
            
            response = client.post(
                f'/api/optimization/tasks/{sample_optimization_task.id}/start',
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] is True
            assert data['data']['status'] == 'running'
            mock_task.assert_called_once()
    
    def test_cancel_optimization(self, client, auth_headers, sample_optimization_task):
        """
        测试取消优化
        """
        # 先设置任务为运行状态
        sample_optimization_task.status = 'running'
        sample_optimization_task.celery_task_id = 'celery_task_123'
        
        with patch('app.tasks.optimization.cancel_optimization_task.delay') as mock_cancel:
            mock_cancel.return_value = True
            
            response = client.post(
                f'/api/optimization/tasks/{sample_optimization_task.id}/cancel',
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] is True
            assert data['message'] == '优化任务已取消'
            mock_cancel.assert_called_once()
    
    def test_get_optimization_progress(self, client, auth_headers, sample_optimization_task):
        """
        测试获取优化进度
        """
        # 设置任务进度
        sample_optimization_task.progress = 75.0
        sample_optimization_task.status_message = '优化进行中'
        
        response = client.get(
            f'/api/optimization/tasks/{sample_optimization_task.id}/progress',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['data']['progress'] == 75.0
        assert data['data']['status_message'] == '优化进行中'
    
    def test_get_optimization_results(self, client, auth_headers, sample_optimization_task):
        """
        测试获取优化结果
        """
        # 设置任务为已完成状态
        sample_optimization_task.status = 'completed'
        sample_optimization_task.results = {
            'cutting_plans': [
                {
                    'design_steel_id': 1,
                    'module_steel_id': 1,
                    'cut_length': 6000.0,
                    'efficiency': 0.8
                }
            ],
            'total_efficiency': 0.8,
            'total_waste': 2000.0
        }
        
        response = client.get(
            f'/api/optimization/tasks/{sample_optimization_task.id}/results',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert 'cutting_plans' in data['data']
        assert data['data']['total_efficiency'] == 0.8


class TestConstraintAPI:
    """
    约束条件API测试
    """
    
    def test_create_constraint(self, client, auth_headers):
        """
        测试创建约束条件
        """
        constraint_data = {
            'name': '最小长度约束',
            'constraint_type': 'min_length',
            'target_type': 'design_steel',
            'parameters': {
                'min_value': 1000.0,
                'unit': 'mm'
            },
            'description': '设计钢材最小长度不能小于1000mm'
        }
        
        response = client.post('/api/constraints', json=constraint_data, headers=auth_headers)
        
        assert response.status_code == 201
        data = response.get_json()
        assert data['success'] is True
        assert data['data']['name'] == '最小长度约束'
        assert data['data']['constraint_type'] == 'min_length'
    
    def test_get_constraints(self, client, auth_headers):
        """
        测试获取约束条件列表
        """
        response = client.get('/api/constraints', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert 'items' in data['data']
    
    def test_validate_data_against_constraints(self, client, auth_headers):
        """
        测试数据约束验证
        """
        validation_data = {
            'target_type': 'design_steel',
            'data': {
                'name': '测试钢材',
                'material': 'Q235',
                'length': 2000.0,
                'width': 200.0,
                'thickness': 10.0
            }
        }
        
        response = client.post(
            '/api/constraints/validate',
            json=validation_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert 'is_valid' in data['data']
        assert 'violations' in data['data']


class TestFileAPI:
    """
    文件API测试
    """
    
    def test_upload_file(self, client, auth_headers, mock_file_upload):
        """
        测试文件上传
        """
        with patch('app.tasks.file.process_file_upload_task.delay') as mock_task:
            mock_task.return_value.id = 'file_task_123'
            
            response = client.post(
                '/api/files/upload',
                data={
                    'file': mock_file_upload,
                    'upload_type': 'design_steel_import',
                    'description': '设计钢材导入文件'
                },
                headers=auth_headers
            )
            
            assert response.status_code == 201
            data = response.get_json()
            assert data['success'] is True
            assert 'file_id' in data['data']
            mock_task.assert_called_once()
    
    def test_get_file_status(self, client, auth_headers):
        """
        测试获取文件状态
        """
        # 创建文件记录
        file_record = FileRecord(
            filename='test.xlsx',
            original_filename='测试文件.xlsx',
            file_path='/uploads/test.xlsx',
            file_size=1024,
            status='processing',
            uploaded_by=1
        )
        
        response = client.get(f'/api/files/{file_record.id}', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['data']['status'] == 'processing'
    
    def test_download_file(self, client, auth_headers):
        """
        测试文件下载
        """
        # 创建文件记录
        file_record = FileRecord(
            filename='test.xlsx',
            file_path='/uploads/test.xlsx',
            file_size=1024,
            status='completed',
            uploaded_by=1
        )
        
        with patch('flask.send_file') as mock_send:
            mock_send.return_value = 'file_content'
            
            response = client.get(
                f'/api/files/{file_record.id}/download',
                headers=auth_headers
            )
            
            # 注意：实际的文件下载测试可能需要更复杂的设置
            mock_send.assert_called_once()


class TestExportAPI:
    """
    导出API测试
    """
    
    def test_export_optimization_report(self, client, auth_headers, sample_optimization_task):
        """
        测试导出优化报告
        """
        export_data = {
            'task_id': sample_optimization_task.id,
            'format': 'excel',
            'include_charts': True,
            'include_details': True
        }
        
        with patch('app.tasks.export.export_optimization_report_task.delay') as mock_task:
            mock_task.return_value.id = 'export_task_123'
            
            response = client.post(
                '/api/export/optimization-report',
                json=export_data,
                headers=auth_headers
            )
            
            assert response.status_code == 202
            data = response.get_json()
            assert data['success'] is True
            assert 'export_id' in data['data']
            mock_task.assert_called_once()
    
    def test_export_inventory_report(self, client, auth_headers):
        """
        测试导出库存报告
        """
        export_data = {
            'report_type': 'inventory_summary',
            'format': 'pdf',
            'date_range': {
                'start_date': '2024-01-01',
                'end_date': '2024-12-31'
            }
        }
        
        with patch('app.tasks.export.export_inventory_report_task.delay') as mock_task:
            mock_task.return_value.id = 'export_task_456'
            
            response = client.post(
                '/api/export/inventory-report',
                json=export_data,
                headers=auth_headers
            )
            
            assert response.status_code == 202
            data = response.get_json()
            assert data['success'] is True
            mock_task.assert_called_once()
    
    def test_get_export_status(self, client, auth_headers):
        """
        测试获取导出状态
        """
        export_id = 'export_123'
        
        with patch('app.services.ExportService.get_export_status') as mock_status:
            mock_status.return_value = {
                'status': 'completed',
                'progress': 100.0,
                'file_path': '/exports/report.xlsx',
                'download_url': '/api/export/download/export_123'
            }
            
            response = client.get(f'/api/export/{export_id}/status', headers=auth_headers)
            
            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] is True
            assert data['data']['status'] == 'completed'
            assert data['data']['progress'] == 100.0


class TestStatisticsAPI:
    """
    统计API测试
    """
    
    def test_get_dashboard_statistics(self, client, auth_headers):
        """
        测试获取仪表板统计
        """
        with patch('app.services.StatisticsService.get_dashboard_stats') as mock_stats:
            mock_stats.return_value = {
                'total_design_steels': 100,
                'total_module_steels': 50,
                'total_remainders': 25,
                'active_optimizations': 5,
                'completed_optimizations': 45,
                'total_efficiency': 0.85,
                'recent_activities': []
            }
            
            response = client.get('/api/statistics/dashboard', headers=auth_headers)
            
            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] is True
            assert data['data']['total_design_steels'] == 100
            assert data['data']['total_efficiency'] == 0.85
    
    def test_get_optimization_statistics(self, client, auth_headers):
        """
        测试获取优化统计
        """
        query_params = {
            'start_date': '2024-01-01',
            'end_date': '2024-12-31',
            'group_by': 'month'
        }
        
        with patch('app.services.StatisticsService.get_optimization_stats') as mock_stats:
            mock_stats.return_value = {
                'total_tasks': 50,
                'completed_tasks': 45,
                'failed_tasks': 3,
                'cancelled_tasks': 2,
                'average_efficiency': 0.82,
                'monthly_stats': []
            }
            
            response = client.get(
                '/api/statistics/optimization',
                query_string=query_params,
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] is True
            assert data['data']['total_tasks'] == 50
            assert data['data']['average_efficiency'] == 0.82


class TestAPIErrorHandling:
    """
    API错误处理测试
    """
    
    def test_unauthorized_access(self, client):
        """
        测试未授权访问
        """
        response = client.get('/api/design-steels')
        
        assert response.status_code == 401
        data = response.get_json()
        assert data['success'] is False
        assert '未授权' in data['message']
    
    def test_invalid_json_format(self, client, auth_headers):
        """
        测试无效JSON格式
        """
        response = client.post(
            '/api/design-steels',
            data='invalid json',
            content_type='application/json',
            headers=auth_headers
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['success'] is False
        assert 'JSON格式错误' in data['message']
    
    def test_resource_not_found(self, client, auth_headers):
        """
        测试资源不存在
        """
        response = client.get('/api/design-steels/99999', headers=auth_headers)
        
        assert response.status_code == 404
        data = response.get_json()
        assert data['success'] is False
        assert '资源不存在' in data['message']
    
    def test_method_not_allowed(self, client, auth_headers):
        """
        测试方法不允许
        """
        response = client.patch('/api/design-steels', headers=auth_headers)
        
        assert response.status_code == 405
        data = response.get_json()
        assert data['success'] is False
        assert '方法不允许' in data['message']
    
    def test_rate_limiting(self, client, auth_headers):
        """
        测试速率限制
        """
        # 模拟大量请求
        with patch('flask_limiter.Limiter.limit') as mock_limit:
            mock_limit.side_effect = Exception('Rate limit exceeded')
            
            # 这里需要根据实际的速率限制配置来测试
            # 示例代码，实际实现可能不同
            for _ in range(100):
                response = client.get('/api/design-steels', headers=auth_headers)
                if response.status_code == 429:
                    break
            
            # 检查是否触发了速率限制
            # assert response.status_code == 429
    
    def test_internal_server_error(self, client, auth_headers):
        """
        测试内部服务器错误
        """
        with patch('app.services.DesignSteelService.get_all') as mock_service:
            mock_service.side_effect = Exception('Internal error')
            
            response = client.get('/api/design-steels', headers=auth_headers)
            
            assert response.status_code == 500
            data = response.get_json()
            assert data['success'] is False
            assert '内部服务器错误' in data['message']


class TestAPIPagination:
    """
    API分页测试
    """
    
    def test_pagination_parameters(self, client, auth_headers):
        """
        测试分页参数
        """
        response = client.get(
            '/api/design-steels',
            query_string={'page': 2, 'per_page': 10},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['data']['pagination']['page'] == 2
        assert data['data']['pagination']['per_page'] == 10
    
    def test_pagination_invalid_parameters(self, client, auth_headers):
        """
        测试无效分页参数
        """
        response = client.get(
            '/api/design-steels',
            query_string={'page': -1, 'per_page': 1000},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        # 应该使用默认值
        assert data['data']['pagination']['page'] == 1
        assert data['data']['pagination']['per_page'] <= 100  # 假设最大限制为100


class TestAPIFiltering:
    """
    API过滤测试
    """
    
    def test_filter_by_material(self, client, auth_headers, sample_design_steel):
        """
        测试按材料过滤
        """
        response = client.get(
            '/api/design-steels',
            query_string={'material': sample_design_steel.material},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        for item in data['data']['items']:
            assert item['material'] == sample_design_steel.material
    
    def test_filter_by_date_range(self, client, auth_headers):
        """
        测试按日期范围过滤
        """
        response = client.get(
            '/api/optimization/tasks',
            query_string={
                'start_date': '2024-01-01',
                'end_date': '2024-12-31'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
    
    def test_multiple_filters(self, client, auth_headers):
        """
        测试多重过滤
        """
        response = client.get(
            '/api/design-steels',
            query_string={
                'material': 'Q235',
                'status': 'pending',
                'min_length': 5000.0,
                'max_length': 10000.0
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True


class TestAPISorting:
    """
    API排序测试
    """
    
    def test_sort_by_name_asc(self, client, auth_headers):
        """
        测试按名称升序排序
        """
        response = client.get(
            '/api/design-steels',
            query_string={'sort': 'name', 'order': 'asc'},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        
        # 检查排序是否正确
        items = data['data']['items']
        if len(items) > 1:
            for i in range(len(items) - 1):
                assert items[i]['name'] <= items[i + 1]['name']
    
    def test_sort_by_created_at_desc(self, client, auth_headers):
        """
        测试按创建时间降序排序
        """
        response = client.get(
            '/api/design-steels',
            query_string={'sort': 'created_at', 'order': 'desc'},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        
        # 检查排序是否正确
        items = data['data']['items']
        if len(items) > 1:
            for i in range(len(items) - 1):
                assert items[i]['created_at'] >= items[i + 1]['created_at']


class TestAPIPerformance:
    """
    API性能测试
    """
    
    @pytest.mark.performance
    def test_api_response_time(self, client, auth_headers):
        """
        测试API响应时间
        """
        import time
        
        start_time = time.time()
        response = client.get('/api/design-steels', headers=auth_headers)
        end_time = time.time()
        
        response_time = end_time - start_time
        
        assert response.status_code == 200
        assert response_time < 2.0  # 响应时间应该小于2秒
    
    @pytest.mark.performance
    def test_concurrent_requests(self, client, auth_headers):
        """
        测试并发请求
        """
        import threading
        import time
        
        results = []
        
        def make_request():
            start_time = time.time()
            response = client.get('/api/design-steels', headers=auth_headers)
            end_time = time.time()
            results.append({
                'status_code': response.status_code,
                'response_time': end_time - start_time
            })
        
        # 创建10个并发请求
        threads = []
        for _ in range(10):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
        
        # 启动所有线程
        start_time = time.time()
        for thread in threads:
            thread.start()
        
        # 等待所有线程完成
        for thread in threads:
            thread.join()
        
        total_time = time.time() - start_time
        
        # 检查结果
        assert len(results) == 10
        for result in results:
            assert result['status_code'] == 200
            assert result['response_time'] < 5.0  # 单个请求不超过5秒
        
        assert total_time < 10.0  # 总时间不超过10秒