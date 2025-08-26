# -*- coding: utf-8 -*-
"""
服务层测试
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from app.services import (
    OptimizationService, FileService, ExportService,
    NotificationService, ConstraintService, UserService
)
from app.models import (
    DesignSteel, ModuleSteel, Remainder, OptimizationTask,
    Constraint, FileRecord, User
)
from app.exceptions import (
    ValidationError, OptimizationError, FileProcessingError,
    ConstraintViolationError
)


class TestOptimizationService:
    """
    优化服务测试
    """
    
    def test_create_optimization_task(self, db_session, test_user, mock_optimization_service):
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
        
        service = OptimizationService()
        task = service.create_task(task_data, test_user.id)
        
        assert task.name == '测试优化任务'
        assert task.task_type == 'cutting_optimization'
        assert task.created_by == test_user.id
        assert task.status == 'pending'
        assert task.parameters['algorithm'] == 'genetic'
    
    def test_validate_optimization_parameters(self, mock_optimization_service):
        """
        测试优化参数验证
        """
        service = OptimizationService()
        
        # 有效参数
        valid_params = {
            'algorithm': 'genetic',
            'max_iterations': 1000,
            'population_size': 50,
            'mutation_rate': 0.1
        }
        
        result = service.validate_parameters(valid_params)
        assert result is True
        
        # 无效参数
        invalid_params = {
            'algorithm': 'invalid_algorithm',
            'max_iterations': -1,
            'population_size': 0
        }
        
        with pytest.raises(ValidationError):
            service.validate_parameters(invalid_params)
    
    def test_run_cutting_optimization(self, db_session, test_user, sample_design_steel, sample_module_steel):
        """
        测试切割优化
        """
        service = OptimizationService()
        
        # 创建优化任务
        task_data = {
            'name': '切割优化任务',
            'task_type': 'cutting_optimization',
            'parameters': {
                'algorithm': 'genetic',
                'max_iterations': 100
            }
        }
        
        task = service.create_task(task_data, test_user.id)
        
        # 模拟优化过程
        with patch.object(service, '_run_genetic_algorithm') as mock_algorithm:
            mock_algorithm.return_value = {
                'cutting_plans': [
                    {
                        'design_steel_id': sample_design_steel.id,
                        'module_steel_id': sample_module_steel.id,
                        'cut_length': 6000.0,
                        'waste_length': 6000.0,
                        'efficiency': 0.5
                    }
                ],
                'total_efficiency': 0.5,
                'total_waste': 6000.0
            }
            
            result = service.run_optimization(task.id)
            
            assert result['status'] == 'completed'
            assert 'cutting_plans' in result
            assert result['total_efficiency'] == 0.5
            mock_algorithm.assert_called_once()
    
    def test_optimization_progress_tracking(self, db_session, test_user):
        """
        测试优化进度跟踪
        """
        service = OptimizationService()
        
        task_data = {
            'name': '进度测试任务',
            'task_type': 'cutting_optimization'
        }
        
        task = service.create_task(task_data, test_user.id)
        
        # 更新进度
        service.update_progress(task.id, 25.0, '开始优化')
        updated_task = OptimizationTask.query.get(task.id)
        assert updated_task.progress == 25.0
        assert updated_task.status_message == '开始优化'
        
        service.update_progress(task.id, 75.0, '优化中')
        updated_task = OptimizationTask.query.get(task.id)
        assert updated_task.progress == 75.0
        
        service.update_progress(task.id, 100.0, '优化完成')
        updated_task = OptimizationTask.query.get(task.id)
        assert updated_task.progress == 100.0
        assert updated_task.status == 'completed'
    
    def test_optimization_error_handling(self, db_session, test_user):
        """
        测试优化错误处理
        """
        service = OptimizationService()
        
        task_data = {
            'name': '错误测试任务',
            'task_type': 'cutting_optimization'
        }
        
        task = service.create_task(task_data, test_user.id)
        
        # 模拟优化错误
        with patch.object(service, '_run_genetic_algorithm') as mock_algorithm:
            mock_algorithm.side_effect = Exception('优化算法错误')
            
            with pytest.raises(OptimizationError):
                service.run_optimization(task.id)
            
            # 检查任务状态
            updated_task = OptimizationTask.query.get(task.id)
            assert updated_task.status == 'failed'
            assert '优化算法错误' in updated_task.error_message


class TestFileService:
    """
    文件服务测试
    """
    
    def test_upload_file(self, db_session, test_user, mock_file_upload):
        """
        测试文件上传
        """
        service = FileService()
        
        file_data = {
            'file': mock_file_upload,
            'upload_type': 'design_steel_import',
            'description': '设计钢材导入文件'
        }
        
        with patch.object(service, '_save_file') as mock_save:
            mock_save.return_value = '/uploads/test_file.xlsx'
            
            file_record = service.upload_file(file_data, test_user.id)
            
            assert file_record.original_filename == 'test_file.xlsx'
            assert file_record.upload_type == 'design_steel_import'
            assert file_record.uploaded_by == test_user.id
            assert file_record.status == 'uploaded'
            mock_save.assert_called_once()
    
    def test_validate_file_type(self, mock_file_service):
        """
        测试文件类型验证
        """
        service = FileService()
        
        # 有效文件类型
        valid_file = Mock()
        valid_file.filename = 'test.xlsx'
        valid_file.content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        
        assert service.validate_file_type(valid_file, ['xlsx']) is True
        
        # 无效文件类型
        invalid_file = Mock()
        invalid_file.filename = 'test.txt'
        invalid_file.content_type = 'text/plain'
        
        with pytest.raises(ValidationError):
            service.validate_file_type(invalid_file, ['xlsx'])
    
    def test_scan_file_for_virus(self, mock_file_service):
        """
        测试文件病毒扫描
        """
        service = FileService()
        
        # 模拟病毒扫描
        with patch.object(service, '_run_virus_scan') as mock_scan:
            mock_scan.return_value = {'is_clean': True, 'scan_result': 'No threats found'}
            
            result = service.scan_file('/path/to/file.xlsx')
            
            assert result['is_clean'] is True
            assert 'No threats found' in result['scan_result']
            mock_scan.assert_called_once_with('/path/to/file.xlsx')
    
    def test_process_excel_import(self, db_session, test_user):
        """
        测试Excel导入处理
        """
        service = FileService()
        
        # 模拟Excel数据
        excel_data = [
            {
                'name': '钢材1',
                'material': 'Q235',
                'length': 6000.0,
                'width': 200.0,
                'thickness': 10.0,
                'weight': 94.2,
                'quantity': 5
            },
            {
                'name': '钢材2',
                'material': 'Q345',
                'length': 8000.0,
                'width': 250.0,
                'thickness': 12.0,
                'weight': 188.4,
                'quantity': 3
            }
        ]
        
        with patch.object(service, '_read_excel_file') as mock_read:
            mock_read.return_value = excel_data
            
            result = service.process_import(
                '/path/to/file.xlsx',
                'design_steel',
                test_user.id
            )
            
            assert result['status'] == 'success'
            assert result['imported_count'] == 2
            assert result['failed_count'] == 0
            mock_read.assert_called_once()
    
    def test_generate_file_preview(self, mock_file_service):
        """
        测试文件预览生成
        """
        service = FileService()
        
        with patch.object(service, '_generate_excel_preview') as mock_preview:
            mock_preview.return_value = {
                'headers': ['name', 'material', 'length', 'width'],
                'rows': [
                    ['钢材1', 'Q235', 6000.0, 200.0],
                    ['钢材2', 'Q345', 8000.0, 250.0]
                ],
                'total_rows': 2
            }
            
            preview = service.generate_preview('/path/to/file.xlsx')
            
            assert 'headers' in preview
            assert 'rows' in preview
            assert preview['total_rows'] == 2
            mock_preview.assert_called_once()


class TestExportService:
    """
    导出服务测试
    """
    
    def test_export_optimization_report(self, db_session, test_user, sample_optimization_task):
        """
        测试优化报告导出
        """
        service = ExportService()
        
        export_params = {
            'task_id': sample_optimization_task.id,
            'format': 'excel',
            'include_charts': True,
            'include_details': True
        }
        
        with patch.object(service, '_generate_excel_report') as mock_generate:
            mock_generate.return_value = '/exports/optimization_report.xlsx'
            
            result = service.export_optimization_report(export_params, test_user.id)
            
            assert result['status'] == 'success'
            assert result['file_path'] == '/exports/optimization_report.xlsx'
            assert 'download_url' in result
            mock_generate.assert_called_once()
    
    def test_export_inventory_report(self, db_session, test_user):
        """
        测试库存报告导出
        """
        service = ExportService()
        
        export_params = {
            'report_type': 'inventory_summary',
            'format': 'pdf',
            'date_range': {
                'start_date': '2024-01-01',
                'end_date': '2024-12-31'
            }
        }
        
        with patch.object(service, '_generate_pdf_report') as mock_generate:
            mock_generate.return_value = '/exports/inventory_report.pdf'
            
            result = service.export_inventory_report(export_params, test_user.id)
            
            assert result['status'] == 'success'
            assert result['file_path'] == '/exports/inventory_report.pdf'
            mock_generate.assert_called_once()
    
    def test_batch_export(self, db_session, test_user):
        """
        测试批量导出
        """
        service = ExportService()
        
        export_requests = [
            {
                'type': 'optimization_report',
                'task_id': 1,
                'format': 'excel'
            },
            {
                'type': 'inventory_report',
                'format': 'pdf'
            }
        ]
        
        with patch.object(service, '_process_single_export') as mock_process:
            mock_process.side_effect = [
                {'status': 'success', 'file_path': '/exports/report1.xlsx'},
                {'status': 'success', 'file_path': '/exports/report2.pdf'}
            ]
            
            result = service.batch_export(export_requests, test_user.id)
            
            assert result['status'] == 'success'
            assert result['total_exports'] == 2
            assert result['successful_exports'] == 2
            assert result['failed_exports'] == 0
            assert mock_process.call_count == 2


class TestNotificationService:
    """
    通知服务测试
    """
    
    def test_send_email_notification(self, db_session, test_user, mock_notification_service):
        """
        测试发送邮件通知
        """
        service = NotificationService()
        
        notification_data = {
            'recipient_email': test_user.email,
            'subject': '优化任务完成通知',
            'template': 'optimization_completed',
            'context': {
                'user_name': test_user.username,
                'task_name': '测试优化任务',
                'completion_time': datetime.now().isoformat()
            }
        }
        
        with patch.object(service, '_send_email') as mock_send:
            mock_send.return_value = {'status': 'sent', 'message_id': 'msg_123'}
            
            result = service.send_email_notification(notification_data)
            
            assert result['status'] == 'sent'
            assert 'message_id' in result
            mock_send.assert_called_once()
    
    def test_send_system_notification(self, db_session, test_user):
        """
        测试发送系统通知
        """
        service = NotificationService()
        
        notification_data = {
            'user_id': test_user.id,
            'title': '系统维护通知',
            'message': '系统将于今晚进行维护',
            'notification_type': 'system_maintenance',
            'priority': 'medium'
        }
        
        result = service.send_system_notification(notification_data)
        
        assert result['status'] == 'sent'
        assert 'notification_id' in result
    
    def test_batch_notification(self, db_session, test_user, admin_user):
        """
        测试批量通知
        """
        service = NotificationService()
        
        notification_data = {
            'recipients': [test_user.id, admin_user.id],
            'title': '批量通知测试',
            'message': '这是一条批量通知',
            'notification_type': 'announcement'
        }
        
        with patch.object(service, '_send_single_notification') as mock_send:
            mock_send.return_value = {'status': 'sent'}
            
            result = service.send_batch_notification(notification_data)
            
            assert result['status'] == 'success'
            assert result['total_recipients'] == 2
            assert result['successful_sends'] == 2
            assert mock_send.call_count == 2


class TestConstraintService:
    """
    约束服务测试
    """
    
    def test_create_constraint(self, db_session, test_user):
        """
        测试创建约束条件
        """
        service = ConstraintService()
        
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
        
        constraint = service.create_constraint(constraint_data, test_user.id)
        
        assert constraint.name == '最小长度约束'
        assert constraint.constraint_type == 'min_length'
        assert constraint.is_active is True
        assert constraint.parameters['min_value'] == 1000.0
    
    def test_validate_design_steel_constraints(self, db_session, test_user):
        """
        测试设计钢材约束验证
        """
        service = ConstraintService()
        
        # 创建约束条件
        constraint = Constraint(
            name='最小长度约束',
            constraint_type='min_length',
            target_type='design_steel',
            parameters={'min_value': 1000.0},
            created_by=test_user.id
        )
        db_session.add(constraint)
        db_session.commit()
        
        # 测试有效数据
        valid_data = {
            'name': '测试钢材',
            'material': 'Q235',
            'length': 2000.0,
            'width': 200.0,
            'thickness': 10.0
        }
        
        result = service.validate_constraints(valid_data, 'design_steel')
        assert result['is_valid'] is True
        assert len(result['violations']) == 0
        
        # 测试无效数据
        invalid_data = {
            'name': '测试钢材',
            'material': 'Q235',
            'length': 500.0,  # 小于最小长度
            'width': 200.0,
            'thickness': 10.0
        }
        
        result = service.validate_constraints(invalid_data, 'design_steel')
        assert result['is_valid'] is False
        assert len(result['violations']) == 1
        assert result['violations'][0]['constraint_name'] == '最小长度约束'
    
    def test_constraint_rule_engine(self, db_session, test_user):
        """
        测试约束规则引擎
        """
        service = ConstraintService()
        
        # 创建复合约束
        constraints = [
            Constraint(
                name='长度范围约束',
                constraint_type='length_range',
                target_type='design_steel',
                parameters={'min_value': 1000.0, 'max_value': 12000.0},
                created_by=test_user.id
            ),
            Constraint(
                name='重量限制约束',
                constraint_type='max_weight',
                target_type='design_steel',
                parameters={'max_value': 500.0},
                created_by=test_user.id
            )
        ]
        
        db_session.add_all(constraints)
        db_session.commit()
        
        # 测试数据
        test_data = {
            'length': 8000.0,
            'weight': 300.0
        }
        
        result = service.validate_constraints(test_data, 'design_steel')
        assert result['is_valid'] is True
        
        # 测试违反约束的数据
        invalid_data = {
            'length': 15000.0,  # 超过最大长度
            'weight': 600.0     # 超过最大重量
        }
        
        result = service.validate_constraints(invalid_data, 'design_steel')
        assert result['is_valid'] is False
        assert len(result['violations']) == 2


class TestUserService:
    """
    用户服务测试
    """
    
    def test_create_user(self, db_session):
        """
        测试创建用户
        """
        service = UserService()
        
        user_data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'password123',
            'role': 'user'
        }
        
        user = service.create_user(user_data)
        
        assert user.username == 'newuser'
        assert user.email == 'newuser@example.com'
        assert user.role == 'user'
        assert user.check_password('password123') is True
        assert user.is_active is True
    
    def test_authenticate_user(self, db_session, test_user):
        """
        测试用户认证
        """
        service = UserService()
        
        # 正确的用户名和密码
        authenticated_user = service.authenticate(
            test_user.username,
            'password123'
        )
        assert authenticated_user is not None
        assert authenticated_user.id == test_user.id
        
        # 错误的密码
        failed_auth = service.authenticate(
            test_user.username,
            'wrongpassword'
        )
        assert failed_auth is None
        
        # 不存在的用户
        failed_auth = service.authenticate(
            'nonexistentuser',
            'password123'
        )
        assert failed_auth is None
    
    def test_update_user_profile(self, db_session, test_user):
        """
        测试更新用户资料
        """
        service = UserService()
        
        update_data = {
            'email': 'updated@example.com',
            'full_name': '更新的用户名',
            'phone': '13800138000'
        }
        
        updated_user = service.update_profile(test_user.id, update_data)
        
        assert updated_user.email == 'updated@example.com'
        assert updated_user.full_name == '更新的用户名'
        assert updated_user.phone == '13800138000'
    
    def test_change_password(self, db_session, test_user):
        """
        测试修改密码
        """
        service = UserService()
        
        # 正确的旧密码
        result = service.change_password(
            test_user.id,
            'password123',
            'newpassword123'
        )
        
        assert result is True
        assert test_user.check_password('newpassword123') is True
        assert test_user.check_password('password123') is False
        
        # 错误的旧密码
        result = service.change_password(
            test_user.id,
            'wrongoldpassword',
            'anotherpassword'
        )
        
        assert result is False
    
    def test_user_permissions(self, db_session, test_user, admin_user):
        """
        测试用户权限
        """
        service = UserService()
        
        # 普通用户权限
        user_permissions = service.get_user_permissions(test_user.id)
        assert 'read_own_data' in user_permissions
        assert 'create_optimization_task' in user_permissions
        assert 'admin_panel' not in user_permissions
        
        # 管理员权限
        admin_permissions = service.get_user_permissions(admin_user.id)
        assert 'read_own_data' in admin_permissions
        assert 'create_optimization_task' in admin_permissions
        assert 'admin_panel' in admin_permissions
        assert 'manage_users' in admin_permissions


class TestServiceIntegration:
    """
    服务集成测试
    """
    
    def test_optimization_with_constraints(self, db_session, test_user):
        """
        测试带约束条件的优化
        """
        optimization_service = OptimizationService()
        constraint_service = ConstraintService()
        
        # 创建约束条件
        constraint_data = {
            'name': '切割效率约束',
            'constraint_type': 'min_efficiency',
            'target_type': 'cutting_plan',
            'parameters': {'min_value': 0.8}
        }
        
        constraint = constraint_service.create_constraint(constraint_data, test_user.id)
        
        # 创建优化任务
        task_data = {
            'name': '约束优化任务',
            'task_type': 'cutting_optimization',
            'constraints': [constraint.id],
            'parameters': {
                'algorithm': 'genetic',
                'respect_constraints': True
            }
        }
        
        task = optimization_service.create_task(task_data, test_user.id)
        
        # 模拟优化过程
        with patch.object(optimization_service, '_run_constrained_optimization') as mock_opt:
            mock_opt.return_value = {
                'cutting_plans': [],
                'constraint_violations': [],
                'total_efficiency': 0.85
            }
            
            result = optimization_service.run_optimization(task.id)
            
            assert result['status'] == 'completed'
            assert result['total_efficiency'] >= 0.8  # 满足约束条件
            assert len(result['constraint_violations']) == 0
    
    def test_file_import_with_validation(self, db_session, test_user, mock_file_upload):
        """
        测试文件导入与验证集成
        """
        file_service = FileService()
        constraint_service = ConstraintService()
        
        # 创建导入约束
        constraint_data = {
            'name': '导入数据验证',
            'constraint_type': 'data_validation',
            'target_type': 'design_steel',
            'parameters': {
                'required_fields': ['name', 'material', 'length'],
                'length_range': {'min': 1000.0, 'max': 12000.0}
            }
        }
        
        constraint = constraint_service.create_constraint(constraint_data, test_user.id)
        
        # 模拟文件导入
        file_data = {
            'file': mock_file_upload,
            'upload_type': 'design_steel_import',
            'validation_constraints': [constraint.id]
        }
        
        with patch.object(file_service, '_read_excel_file') as mock_read:
            mock_read.return_value = [
                {
                    'name': '钢材1',
                    'material': 'Q235',
                    'length': 6000.0,
                    'width': 200.0
                },
                {
                    'name': '钢材2',
                    'material': 'Q345',
                    'length': 15000.0,  # 超过最大长度
                    'width': 250.0
                }
            ]
            
            result = file_service.process_import_with_validation(
                file_data,
                test_user.id
            )
            
            assert result['status'] == 'completed_with_errors'
            assert result['imported_count'] == 1  # 只有一条数据通过验证
            assert result['failed_count'] == 1
            assert len(result['validation_errors']) == 1
    
    def test_export_with_notification(self, db_session, test_user, sample_optimization_task):
        """
        测试导出完成后发送通知
        """
        export_service = ExportService()
        notification_service = NotificationService()
        
        export_params = {
            'task_id': sample_optimization_task.id,
            'format': 'excel',
            'notify_on_completion': True
        }
        
        with patch.object(export_service, '_generate_excel_report') as mock_export:
            mock_export.return_value = '/exports/report.xlsx'
            
            with patch.object(notification_service, 'send_email_notification') as mock_notify:
                mock_notify.return_value = {'status': 'sent'}
                
                result = export_service.export_with_notification(
                    export_params,
                    test_user.id
                )
                
                assert result['status'] == 'success'
                assert result['notification_sent'] is True
                mock_export.assert_called_once()
                mock_notify.assert_called_once()
                
                # 检查通知内容
                notification_call = mock_notify.call_args[0][0]
                assert notification_call['recipient_email'] == test_user.email
                assert '导出完成' in notification_call['subject']


class TestServicePerformance:
    """
    服务性能测试
    """
    
    @pytest.mark.performance
    def test_optimization_performance(self, db_session, test_user):
        """
        测试优化服务性能
        """
        import time
        
        service = OptimizationService()
        
        # 创建大量测试数据
        design_steels = []
        for i in range(100):
            steel = DesignSteel(
                name=f'钢材{i}',
                material='Q235',
                length=6000.0 + i * 100,
                width=200.0,
                thickness=10.0,
                weight=94.2,
                quantity=1,
                created_by=test_user.id
            )
            design_steels.append(steel)
        
        db_session.add_all(design_steels)
        db_session.commit()
        
        # 测试优化性能
        task_data = {
            'name': '性能测试任务',
            'task_type': 'cutting_optimization',
            'parameters': {
                'algorithm': 'genetic',
                'max_iterations': 100
            }
        }
        
        start_time = time.time()
        task = service.create_task(task_data, test_user.id)
        
        with patch.object(service, '_run_genetic_algorithm') as mock_algorithm:
            mock_algorithm.return_value = {
                'cutting_plans': [],
                'total_efficiency': 0.75
            }
            
            result = service.run_optimization(task.id)
            
        end_time = time.time()
        execution_time = end_time - start_time
        
        assert execution_time < 10.0  # 应该在10秒内完成
        assert result['status'] == 'completed'
    
    @pytest.mark.performance
    def test_file_processing_performance(self, db_session, test_user):
        """
        测试文件处理性能
        """
        import time
        
        service = FileService()
        
        # 模拟大文件数据
        large_data = []
        for i in range(1000):
            large_data.append({
                'name': f'钢材{i}',
                'material': 'Q235',
                'length': 6000.0,
                'width': 200.0,
                'thickness': 10.0,
                'weight': 94.2,
                'quantity': 1
            })
        
        with patch.object(service, '_read_excel_file') as mock_read:
            mock_read.return_value = large_data
            
            start_time = time.time()
            result = service.process_import(
                '/path/to/large_file.xlsx',
                'design_steel',
                test_user.id
            )
            end_time = time.time()
            
            execution_time = end_time - start_time
            
            assert execution_time < 30.0  # 应该在30秒内完成
            assert result['status'] == 'success'
            assert result['imported_count'] == 1000