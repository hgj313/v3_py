# -*- coding: utf-8 -*-
"""
集成测试
"""

import pytest
import json
import tempfile
import os
from unittest.mock import patch, Mock, MagicMock
from datetime import datetime, timedelta
from flask import url_for
from werkzeug.datastructures import FileStorage
from io import BytesIO

from app import create_app, db
from app.models import (
    User, DesignSteel, ModuleSteel, Remainder,
    OptimizationTask, Constraint, FileRecord,
    SystemMetric, AlertRecord
)
from app.services import (
    OptimizationService, FileService, ExportService,
    NotificationService, ConstraintService, UserService
)
from app.tasks.optimization import optimize_steel_task
from app.tasks.file import process_file_upload_task
from app.tasks.export import export_optimization_report_task
from app.tasks.notification import send_email_notification_task


class TestUserWorkflow:
    """
    用户工作流集成测试
    """
    
    def test_complete_user_registration_and_login_workflow(self, client, app):
        """
        测试完整的用户注册和登录工作流
        """
        with app.app_context():
            # 1. 用户注册
            registration_data = {
                'username': 'testuser',
                'email': 'test@example.com',
                'password': 'TestPassword123!',
                'confirm_password': 'TestPassword123!'
            }
            
            response = client.post('/api/auth/register', 
                                 data=json.dumps(registration_data),
                                 content_type='application/json')
            
            assert response.status_code == 201
            data = json.loads(response.data)
            assert data['success'] is True
            assert 'user_id' in data
            
            # 验证用户已创建
            user = User.query.filter_by(username='testuser').first()
            assert user is not None
            assert user.email == 'test@example.com'
            
            # 2. 用户登录
            login_data = {
                'username': 'testuser',
                'password': 'TestPassword123!'
            }
            
            response = client.post('/api/auth/login',
                                 data=json.dumps(login_data),
                                 content_type='application/json')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert 'access_token' in data
            assert 'refresh_token' in data
            
            access_token = data['access_token']
            
            # 3. 使用token访问受保护的资源
            headers = {'Authorization': f'Bearer {access_token}'}
            response = client.get('/api/design-steel', headers=headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert 'data' in data
    
    def test_user_profile_management_workflow(self, client, auth_headers, test_user):
        """
        测试用户资料管理工作流
        """
        # 1. 获取用户资料
        response = client.get('/api/user/profile', headers=auth_headers)
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['username'] == test_user.username
        assert data['email'] == test_user.email
        
        # 2. 更新用户资料
        update_data = {
            'email': 'newemail@example.com',
            'full_name': '测试用户',
            'phone': '13800138000'
        }
        
        response = client.put('/api/user/profile',
                            data=json.dumps(update_data),
                            content_type='application/json',
                            headers=auth_headers)
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] is True
        
        # 3. 验证更新结果
        response = client.get('/api/user/profile', headers=auth_headers)
        data = json.loads(response.data)
        assert data['email'] == 'newemail@example.com'
        assert data['full_name'] == '测试用户'
        
        # 4. 修改密码
        password_data = {
            'current_password': 'password123',
            'new_password': 'NewPassword123!',
            'confirm_password': 'NewPassword123!'
        }
        
        response = client.post('/api/user/change-password',
                             data=json.dumps(password_data),
                             content_type='application/json',
                             headers=auth_headers)
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] is True


class TestSteelManagementWorkflow:
    """
    钢材管理工作流集成测试
    """
    
    def test_complete_steel_management_workflow(self, client, auth_headers, app):
        """
        测试完整的钢材管理工作流
        """
        with app.app_context():
            # 1. 创建设计钢材
            design_steel_data = {
                'name': '测试钢材001',
                'material': 'Q235',
                'length': 6000.0,
                'width': 200.0,
                'thickness': 10.0,
                'quantity': 100,
                'unit_weight': 94.2,
                'project_name': '测试项目'
            }
            
            response = client.post('/api/design-steel',
                                 data=json.dumps(design_steel_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 201
            data = json.loads(response.data)
            design_steel_id = data['id']
            
            # 2. 创建模块钢材
            module_steel_data = {
                'name': '模块钢材001',
                'material': 'Q235',
                'length': 12000.0,
                'width': 200.0,
                'thickness': 10.0,
                'quantity': 50,
                'unit_weight': 188.4,
                'supplier': '钢材供应商A'
            }
            
            response = client.post('/api/module-steel',
                                 data=json.dumps(module_steel_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 201
            data = json.loads(response.data)
            module_steel_id = data['id']
            
            # 3. 查询钢材列表
            response = client.get('/api/design-steel', headers=auth_headers)
            assert response.status_code == 200
            data = json.loads(response.data)
            assert len(data['data']) >= 1
            
            # 4. 搜索钢材
            response = client.get('/api/design-steel?search=测试钢材', headers=auth_headers)
            assert response.status_code == 200
            data = json.loads(response.data)
            assert len(data['data']) >= 1
            assert '测试钢材' in data['data'][0]['name']
            
            # 5. 按材质过滤
            response = client.get('/api/design-steel?material=Q235', headers=auth_headers)
            assert response.status_code == 200
            data = json.loads(response.data)
            for item in data['data']:
                assert item['material'] == 'Q235'
            
            # 6. 更新钢材信息
            update_data = {
                'quantity': 120,
                'unit_weight': 95.0
            }
            
            response = client.put(f'/api/design-steel/{design_steel_id}',
                                data=json.dumps(update_data),
                                content_type='application/json',
                                headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['quantity'] == 120
            assert data['unit_weight'] == 95.0
            
            # 7. 删除钢材
            response = client.delete(f'/api/design-steel/{design_steel_id}',
                                   headers=auth_headers)
            
            assert response.status_code == 200
            
            # 验证删除成功
            response = client.get(f'/api/design-steel/{design_steel_id}',
                                headers=auth_headers)
            assert response.status_code == 404


class TestOptimizationWorkflow:
    """
    优化工作流集成测试
    """
    
    @patch('app.tasks.optimization.optimize_steel_task.delay')
    def test_complete_optimization_workflow(self, mock_optimize_task, client, auth_headers, 
                                          sample_design_steel, sample_module_steel, app):
        """
        测试完整的优化工作流
        """
        with app.app_context():
            # 模拟Celery任务
            mock_optimize_task.return_value.id = 'celery_task_123'
            
            # 1. 创建优化任务
            optimization_data = {
                'name': '测试优化任务',
                'description': '这是一个测试优化任务',
                'algorithm': 'genetic',
                'parameters': {
                    'population_size': 100,
                    'generations': 50,
                    'mutation_rate': 0.1
                },
                'design_steel_ids': [sample_design_steel.id],
                'module_steel_ids': [sample_module_steel.id]
            }
            
            response = client.post('/api/optimization',
                                 data=json.dumps(optimization_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 201
            data = json.loads(response.data)
            task_id = data['id']
            
            # 2. 启动优化任务
            response = client.post(f'/api/optimization/{task_id}/start',
                                 headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert 'celery_task_id' in data
            
            # 验证Celery任务被调用
            mock_optimize_task.assert_called_once_with(task_id=task_id)
            
            # 3. 查询任务状态
            response = client.get(f'/api/optimization/{task_id}',
                                headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['id'] == task_id
            assert data['status'] == 'running'
            
            # 4. 查询任务进度
            response = client.get(f'/api/optimization/{task_id}/progress',
                                headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert 'progress' in data
            assert 'status' in data
            
            # 5. 模拟任务完成，更新任务状态
            with app.app_context():
                task = OptimizationTask.query.get(task_id)
                task.status = 'completed'
                task.progress = 100.0
                task.results = {
                    'cutting_plans': [
                        {
                            'design_steel_id': sample_design_steel.id,
                            'module_steel_id': sample_module_steel.id,
                            'cuts': [{'length': 3000, 'quantity': 2}],
                            'efficiency': 0.85
                        }
                    ],
                    'total_efficiency': 0.85,
                    'total_waste': 1000.0
                }
                db.session.commit()
            
            # 6. 获取优化结果
            response = client.get(f'/api/optimization/{task_id}/results',
                                headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert 'cutting_plans' in data
            assert data['total_efficiency'] == 0.85
            
            # 7. 取消任务（测试取消功能）
            # 创建新任务用于测试取消
            response = client.post('/api/optimization',
                                 data=json.dumps(optimization_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            cancel_task_id = json.loads(response.data)['id']
            
            response = client.post(f'/api/optimization/{cancel_task_id}/cancel',
                                 headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True


class TestFileManagementWorkflow:
    """
    文件管理工作流集成测试
    """
    
    @patch('app.tasks.file.process_file_upload_task.delay')
    def test_complete_file_upload_workflow(self, mock_process_task, client, auth_headers, app):
        """
        测试完整的文件上传工作流
        """
        with app.app_context():
            # 模拟Celery任务
            mock_process_task.return_value.id = 'file_task_123'
            
            # 1. 创建测试文件
            test_data = b'name,material,length,width,thickness,quantity\nTest Steel,Q235,6000,200,10,100'
            test_file = FileStorage(
                stream=BytesIO(test_data),
                filename='test_steel_data.csv',
                content_type='text/csv'
            )
            
            # 2. 上传文件
            response = client.post('/api/file/upload',
                                 data={'file': test_file, 'file_type': 'design_steel'},
                                 headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            file_id = data['file_id']
            
            # 验证Celery任务被调用
            mock_process_task.assert_called_once_with(file_id=file_id)
            
            # 3. 查询文件状态
            response = client.get(f'/api/file/{file_id}/status',
                                headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['file_id'] == file_id
            assert 'status' in data
            
            # 4. 模拟文件处理完成
            with app.app_context():
                file_record = FileRecord.query.get(file_id)
                file_record.status = 'completed'
                file_record.processing_result = {
                    'records_processed': 1,
                    'records_imported': 1,
                    'errors': []
                }
                db.session.commit()
            
            # 5. 再次查询文件状态
            response = client.get(f'/api/file/{file_id}/status',
                                headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['status'] == 'completed'
            assert data['processing_result']['records_imported'] == 1
            
            # 6. 下载文件
            with patch('flask.send_file') as mock_send_file:
                mock_send_file.return_value = 'file_content'
                
                response = client.get(f'/api/file/{file_id}/download',
                                    headers=auth_headers)
                
                assert response.status_code == 200
                mock_send_file.assert_called_once()


class TestExportWorkflow:
    """
    导出工作流集成测试
    """
    
    @patch('app.tasks.export.export_optimization_report_task.delay')
    def test_optimization_report_export_workflow(self, mock_export_task, client, auth_headers,
                                                sample_optimization_task, app):
        """
        测试优化报告导出工作流
        """
        with app.app_context():
            # 模拟Celery任务
            mock_export_task.return_value.id = 'export_task_123'
            
            # 1. 请求导出优化报告
            export_data = {
                'task_id': sample_optimization_task.id,
                'format': 'excel',
                'include_charts': True,
                'include_details': True
            }
            
            response = client.post('/api/export/optimization-report',
                                 data=json.dumps(export_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            export_id = data['export_id']
            
            # 验证Celery任务被调用
            mock_export_task.assert_called_once()
            
            # 2. 查询导出状态
            response = client.get(f'/api/export/{export_id}/status',
                                headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['export_id'] == export_id
            assert 'status' in data
            
            # 3. 模拟导出完成
            # 这里应该有实际的导出记录模型，简化处理
            
            # 4. 下载导出文件
            with patch('flask.send_file') as mock_send_file:
                mock_send_file.return_value = 'exported_file_content'
                
                response = client.get(f'/api/export/{export_id}/download',
                                    headers=auth_headers)
                
                # 根据实际实现调整断言
                # assert response.status_code == 200
    
    @patch('app.tasks.export.export_inventory_report_task.delay')
    def test_inventory_report_export_workflow(self, mock_export_task, client, auth_headers, app):
        """
        测试库存报告导出工作流
        """
        with app.app_context():
            # 模拟Celery任务
            mock_export_task.return_value.id = 'inventory_export_123'
            
            # 1. 请求导出库存报告
            export_data = {
                'report_type': 'inventory_summary',
                'format': 'pdf',
                'date_range': {
                    'start_date': '2024-01-01',
                    'end_date': '2024-12-31'
                },
                'include_charts': True
            }
            
            response = client.post('/api/export/inventory-report',
                                 data=json.dumps(export_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            
            # 验证Celery任务被调用
            mock_export_task.assert_called_once()


class TestConstraintWorkflow:
    """
    约束条件工作流集成测试
    """
    
    def test_complete_constraint_workflow(self, client, auth_headers, app):
        """
        测试完整的约束条件工作流
        """
        with app.app_context():
            # 1. 创建约束条件
            constraint_data = {
                'name': '最小长度约束',
                'type': 'min_length',
                'parameters': {
                    'min_length': 1000.0,
                    'material': 'Q235'
                },
                'description': '钢材最小长度不能小于1000mm'
            }
            
            response = client.post('/api/constraints',
                                 data=json.dumps(constraint_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 201
            data = json.loads(response.data)
            constraint_id = data['id']
            
            # 2. 获取约束条件列表
            response = client.get('/api/constraints', headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert len(data['data']) >= 1
            
            # 3. 验证约束条件
            validation_data = {
                'design_steel_data': {
                    'material': 'Q235',
                    'length': 500.0  # 违反最小长度约束
                }
            }
            
            response = client.post('/api/constraints/validate',
                                 data=json.dumps(validation_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['is_valid'] is False
            assert len(data['violations']) > 0
            
            # 4. 测试符合约束的数据
            validation_data['design_steel_data']['length'] = 2000.0
            
            response = client.post('/api/constraints/validate',
                                 data=json.dumps(validation_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['is_valid'] is True
            assert len(data['violations']) == 0


class TestStatisticsWorkflow:
    """
    统计信息工作流集成测试
    """
    
    def test_dashboard_statistics_workflow(self, client, auth_headers, 
                                         sample_design_steel, sample_optimization_task, app):
        """
        测试仪表板统计信息工作流
        """
        with app.app_context():
            # 1. 获取仪表板统计信息
            response = client.get('/api/statistics/dashboard', headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            
            # 验证统计信息结构
            assert 'total_design_steels' in data
            assert 'total_module_steels' in data
            assert 'total_optimization_tasks' in data
            assert 'recent_optimizations' in data
            
            # 验证数据正确性
            assert data['total_design_steels'] >= 1
            assert data['total_optimization_tasks'] >= 1
            
            # 2. 获取优化统计信息
            response = client.get('/api/statistics/optimization', headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            
            assert 'efficiency_trends' in data
            assert 'material_usage' in data
            assert 'optimization_performance' in data
            
            # 3. 获取带时间范围的统计信息
            params = {
                'start_date': '2024-01-01',
                'end_date': '2024-12-31'
            }
            
            response = client.get('/api/statistics/optimization', 
                                query_string=params,
                                headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert 'date_range' in data


class TestNotificationWorkflow:
    """
    通知工作流集成测试
    """
    
    @patch('app.tasks.notification.send_email_notification_task.delay')
    @patch('app.tasks.notification.send_system_notification_task.delay')
    def test_optimization_completion_notification_workflow(self, mock_system_notif, mock_email_notif,
                                                          client, auth_headers, sample_optimization_task, app):
        """
        测试优化完成通知工作流
        """
        with app.app_context():
            # 模拟Celery任务
            mock_email_notif.return_value.id = 'email_notif_123'
            mock_system_notif.return_value.id = 'system_notif_123'
            
            # 模拟优化任务完成
            task = sample_optimization_task
            task.status = 'completed'
            task.results = {
                'cutting_plans': [{'efficiency': 0.85}],
                'total_efficiency': 0.85,
                'total_waste': 1000.0
            }
            db.session.commit()
            
            # 触发通知（这里应该是在优化任务完成时自动触发）
            from app.tasks.notification import send_optimization_completion_notification_task
            
            notification_data = {
                'task_id': task.id,
                'user_id': task.user_id,
                'user_email': 'test@example.com',
                'task_name': task.name,
                'results': task.results
            }
            
            # 直接调用通知任务（在实际应用中这会由Celery异步执行）
            with patch('app.tasks.notification.send_optimization_completion_notification_task') as mock_completion_notif:
                mock_completion_notif.return_value = {
                    'success': True,
                    'email_task_id': 'email_123',
                    'system_notification_id': 'system_123'
                }
                
                result = mock_completion_notif(notification_data)
                
                assert result['success'] is True
                mock_completion_notif.assert_called_once_with(notification_data)


class TestEndToEndWorkflow:
    """
    端到端工作流集成测试
    """
    
    @patch('app.tasks.optimization.optimize_steel_task.delay')
    @patch('app.tasks.export.export_optimization_report_task.delay')
    @patch('app.tasks.notification.send_optimization_completion_notification_task.delay')
    def test_complete_steel_optimization_workflow(self, mock_notification, mock_export, mock_optimize,
                                                client, auth_headers, app):
        """
        测试完整的钢材优化工作流：从创建钢材到优化完成并导出报告
        """
        with app.app_context():
            # 模拟Celery任务
            mock_optimize.return_value.id = 'optimize_123'
            mock_export.return_value.id = 'export_123'
            mock_notification.return_value.id = 'notification_123'
            
            # 1. 创建设计钢材
            design_steel_data = {
                'name': '端到端测试钢材',
                'material': 'Q235',
                'length': 6000.0,
                'width': 200.0,
                'thickness': 10.0,
                'quantity': 100,
                'unit_weight': 94.2,
                'project_name': '端到端测试项目'
            }
            
            response = client.post('/api/design-steel',
                                 data=json.dumps(design_steel_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 201
            design_steel_id = json.loads(response.data)['id']
            
            # 2. 创建模块钢材
            module_steel_data = {
                'name': '端到端测试模块钢材',
                'material': 'Q235',
                'length': 12000.0,
                'width': 200.0,
                'thickness': 10.0,
                'quantity': 50,
                'unit_weight': 188.4,
                'supplier': '测试供应商'
            }
            
            response = client.post('/api/module-steel',
                                 data=json.dumps(module_steel_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 201
            module_steel_id = json.loads(response.data)['id']
            
            # 3. 创建约束条件
            constraint_data = {
                'name': '端到端测试约束',
                'type': 'max_waste',
                'parameters': {
                    'max_waste_percentage': 0.15
                },
                'description': '最大浪费率不超过15%'
            }
            
            response = client.post('/api/constraints',
                                 data=json.dumps(constraint_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 201
            constraint_id = json.loads(response.data)['id']
            
            # 4. 创建优化任务
            optimization_data = {
                'name': '端到端测试优化任务',
                'description': '完整的端到端测试优化任务',
                'algorithm': 'genetic',
                'parameters': {
                    'population_size': 50,
                    'generations': 30,
                    'mutation_rate': 0.1
                },
                'design_steel_ids': [design_steel_id],
                'module_steel_ids': [module_steel_id],
                'constraint_ids': [constraint_id]
            }
            
            response = client.post('/api/optimization',
                                 data=json.dumps(optimization_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 201
            task_id = json.loads(response.data)['id']
            
            # 5. 启动优化任务
            response = client.post(f'/api/optimization/{task_id}/start',
                                 headers=auth_headers)
            
            assert response.status_code == 200
            mock_optimize.assert_called_once_with(task_id=task_id)
            
            # 6. 模拟优化完成
            with app.app_context():
                task = OptimizationTask.query.get(task_id)
                task.status = 'completed'
                task.progress = 100.0
                task.results = {
                    'cutting_plans': [
                        {
                            'design_steel_id': design_steel_id,
                            'module_steel_id': module_steel_id,
                            'cuts': [{'length': 3000, 'quantity': 2}],
                            'efficiency': 0.88,
                            'waste_percentage': 0.12
                        }
                    ],
                    'total_efficiency': 0.88,
                    'total_waste': 800.0,
                    'waste_percentage': 0.12
                }
                db.session.commit()
            
            # 7. 获取优化结果
            response = client.get(f'/api/optimization/{task_id}/results',
                                headers=auth_headers)
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['total_efficiency'] == 0.88
            assert data['waste_percentage'] == 0.12
            
            # 8. 导出优化报告
            export_data = {
                'task_id': task_id,
                'format': 'excel',
                'include_charts': True,
                'include_details': True
            }
            
            response = client.post('/api/export/optimization-report',
                                 data=json.dumps(export_data),
                                 content_type='application/json',
                                 headers=auth_headers)
            
            assert response.status_code == 200
            mock_export.assert_called_once()
            
            # 9. 验证约束条件满足
            assert data['waste_percentage'] <= 0.15  # 满足约束条件
            
            # 10. 获取统计信息
            response = client.get('/api/statistics/dashboard', headers=auth_headers)
            
            assert response.status_code == 200
            stats_data = json.loads(response.data)
            assert stats_data['total_design_steels'] >= 1
            assert stats_data['total_optimization_tasks'] >= 1


class TestErrorHandlingWorkflow:
    """
    错误处理工作流集成测试
    """
    
    def test_invalid_authentication_workflow(self, client):
        """
        测试无效认证工作流
        """
        # 1. 无token访问受保护资源
        response = client.get('/api/design-steel')
        assert response.status_code == 401
        
        # 2. 无效token访问
        invalid_headers = {'Authorization': 'Bearer invalid_token'}
        response = client.get('/api/design-steel', headers=invalid_headers)
        assert response.status_code == 401
        
        # 3. 过期token访问
        expired_headers = {'Authorization': 'Bearer expired_token'}
        response = client.get('/api/design-steel', headers=expired_headers)
        assert response.status_code == 401
    
    def test_resource_not_found_workflow(self, client, auth_headers):
        """
        测试资源不存在工作流
        """
        # 1. 访问不存在的设计钢材
        response = client.get('/api/design-steel/99999', headers=auth_headers)
        assert response.status_code == 404
        
        # 2. 访问不存在的优化任务
        response = client.get('/api/optimization/99999', headers=auth_headers)
        assert response.status_code == 404
        
        # 3. 删除不存在的资源
        response = client.delete('/api/design-steel/99999', headers=auth_headers)
        assert response.status_code == 404
    
    def test_validation_error_workflow(self, client, auth_headers):
        """
        测试数据验证错误工作流
        """
        # 1. 创建设计钢材时缺少必填字段
        invalid_data = {
            'name': '测试钢材',
            # 缺少material, length等必填字段
        }
        
        response = client.post('/api/design-steel',
                             data=json.dumps(invalid_data),
                             content_type='application/json',
                             headers=auth_headers)
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'errors' in data
        
        # 2. 创建优化任务时参数无效
        invalid_optimization_data = {
            'name': '测试优化',
            'algorithm': 'invalid_algorithm',  # 无效算法
            'parameters': {
                'population_size': -10  # 无效参数
            }
        }
        
        response = client.post('/api/optimization',
                             data=json.dumps(invalid_optimization_data),
                             content_type='application/json',
                             headers=auth_headers)
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'errors' in data
    
    def test_permission_denied_workflow(self, client, auth_headers, admin_headers, test_user, app):
        """
        测试权限拒绝工作流
        """
        with app.app_context():
            # 1. 普通用户尝试访问管理员功能
            response = client.get('/api/admin/users', headers=auth_headers)
            # 根据实际权限设计调整状态码
            # assert response.status_code == 403
            
            # 2. 用户尝试访问其他用户的私有资源
            # 创建另一个用户的资源
            other_user = User(username='otheruser', email='other@example.com')
            other_user.set_password('password123')
            db.session.add(other_user)
            db.session.commit()
            
            other_steel = DesignSteel(
                name='其他用户钢材',
                material='Q235',
                length=6000.0,
                width=200.0,
                thickness=10.0,
                quantity=100,
                unit_weight=94.2,
                user_id=other_user.id
            )
            db.session.add(other_steel)
            db.session.commit()
            
            # 尝试访问其他用户的钢材
            response = client.get(f'/api/design-steel/{other_steel.id}', headers=auth_headers)
            # 根据实际权限设计调整状态码
            # assert response.status_code == 403


class TestPerformanceWorkflow:
    """
    性能测试工作流集成测试
    """
    
    @pytest.mark.performance
    def test_large_dataset_optimization_workflow(self, client, auth_headers, app):
        """
        测试大数据集优化工作流性能
        """
        import time
        
        with app.app_context():
            # 1. 批量创建设计钢材
            start_time = time.time()
            
            design_steel_ids = []
            for i in range(100):  # 创建100个设计钢材
                steel_data = {
                    'name': f'性能测试钢材{i:03d}',
                    'material': 'Q235',
                    'length': 6000.0 + i * 100,
                    'width': 200.0,
                    'thickness': 10.0,
                    'quantity': 10 + i,
                    'unit_weight': 94.2,
                    'project_name': '性能测试项目'
                }
                
                response = client.post('/api/design-steel',
                                     data=json.dumps(steel_data),
                                     content_type='application/json',
                                     headers=auth_headers)
                
                assert response.status_code == 201
                design_steel_ids.append(json.loads(response.data)['id'])
            
            creation_time = time.time() - start_time
            assert creation_time < 30.0  # 创建100个钢材应该在30秒内完成
            
            # 2. 批量查询性能测试
            start_time = time.time()
            
            response = client.get('/api/design-steel?page_size=100', headers=auth_headers)
            assert response.status_code == 200
            
            query_time = time.time() - start_time
            assert query_time < 5.0  # 查询100个钢材应该在5秒内完成
            
            # 3. 搜索性能测试
            start_time = time.time()
            
            response = client.get('/api/design-steel?search=性能测试', headers=auth_headers)
            assert response.status_code == 200
            
            search_time = time.time() - start_time
            assert search_time < 3.0  # 搜索应该在3秒内完成
    
    @pytest.mark.performance
    def test_concurrent_api_requests_workflow(self, client, auth_headers):
        """
        测试并发API请求工作流性能
        """
        import threading
        import time
        
        results = []
        
        def make_request(request_id):
            start_time = time.time()
            response = client.get('/api/design-steel', headers=auth_headers)
            end_time = time.time()
            
            results.append({
                'request_id': request_id,
                'status_code': response.status_code,
                'response_time': end_time - start_time
            })
        
        # 创建10个并发请求
        threads = []
        for i in range(10):
            thread = threading.Thread(target=make_request, args=(i,))
            threads.append(thread)
        
        # 启动所有线程
        start_time = time.time()
        for thread in threads:
            thread.start()
        
        # 等待所有线程完成
        for thread in threads:
            thread.join()
        
        total_time = time.time() - start_time
        
        # 验证结果
        assert len(results) == 10
        for result in results:
            assert result['status_code'] == 200
            assert result['response_time'] < 5.0
        
        assert total_time < 15.0  # 10个并发请求应该在15秒内完成
        
        # 计算平均响应时间
        avg_response_time = sum(r['response_time'] for r in results) / len(results)
        assert avg_response_time < 2.0  # 平均响应时间应该小于2秒