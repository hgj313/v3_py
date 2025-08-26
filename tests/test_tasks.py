# -*- coding: utf-8 -*-
"""
异步任务测试
"""

import pytest
import json
from unittest.mock import patch, Mock, MagicMock
from datetime import datetime, timedelta
from celery import Celery
from celery.exceptions import Retry

from app.tasks.optimization import (
    optimize_steel_task, batch_optimize_task,
    cancel_optimization_task, update_task_status,
    update_task_progress, process_optimization_results
)
from app.tasks.file import (
    process_file_upload_task, import_data_task,
    validate_file_task, convert_file_format_task
)
from app.tasks.export import (
    export_optimization_report_task, export_inventory_report_task,
    export_statistical_report_task, batch_export_task
)
from app.tasks.notification import (
    send_email_notification_task, send_batch_email_task,
    send_system_notification_task, send_optimization_completion_notification_task
)
from app.tasks.cleanup import (
    cleanup_temporary_files_task, cleanup_disk_space_task
)
from app.tasks.monitoring import (
    system_monitoring_task, health_check_task,
    performance_monitoring_task, database_monitoring_task
)
from app.tasks.reporting import (
    daily_report_task, weekly_report_task,
    monthly_report_task, generate_performance_report_task
)
from app.models import OptimizationTask, FileRecord, User
from app.exceptions import OptimizationError, FileError, ValidationError


class TestOptimizationTasks:
    """
    优化任务测试
    """
    
    @patch('app.tasks.optimization.OptimizationService')
    @patch('app.tasks.optimization.db')
    def test_optimize_steel_task_success(self, mock_db, mock_service):
        """
        测试钢材优化任务成功
        """
        # 模拟数据库查询
        mock_task = Mock()
        mock_task.id = 1
        mock_task.status = 'pending'
        mock_task.parameters = {'algorithm': 'genetic'}
        mock_db.session.query.return_value.get.return_value = mock_task
        
        # 模拟优化服务
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.optimize.return_value = {
            'cutting_plans': [{'design_steel_id': 1, 'efficiency': 0.8}],
            'total_efficiency': 0.8,
            'total_waste': 1000.0
        }
        
        # 执行任务
        result = optimize_steel_task(task_id=1)
        
        # 验证结果
        assert result['success'] is True
        assert result['task_id'] == 1
        assert 'results' in result
        mock_service_instance.optimize.assert_called_once()
    
    @patch('app.tasks.optimization.OptimizationService')
    @patch('app.tasks.optimization.db')
    def test_optimize_steel_task_not_found(self, mock_db, mock_service):
        """
        测试优化任务不存在
        """
        mock_db.session.query.return_value.get.return_value = None
        
        with pytest.raises(Exception) as exc_info:
            optimize_steel_task(task_id=999)
        
        assert '任务不存在' in str(exc_info.value)
    
    @patch('app.tasks.optimization.OptimizationService')
    @patch('app.tasks.optimization.db')
    def test_optimize_steel_task_already_running(self, mock_db, mock_service):
        """
        测试优化任务已在运行
        """
        mock_task = Mock()
        mock_task.id = 1
        mock_task.status = 'running'
        mock_db.session.query.return_value.get.return_value = mock_task
        
        with pytest.raises(Exception) as exc_info:
            optimize_steel_task(task_id=1)
        
        assert '任务已在运行' in str(exc_info.value)
    
    @patch('app.tasks.optimization.OptimizationService')
    @patch('app.tasks.optimization.db')
    def test_optimize_steel_task_optimization_error(self, mock_db, mock_service):
        """
        测试优化过程中出错
        """
        mock_task = Mock()
        mock_task.id = 1
        mock_task.status = 'pending'
        mock_task.parameters = {'algorithm': 'genetic'}
        mock_db.session.query.return_value.get.return_value = mock_task
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.optimize.side_effect = OptimizationError('优化失败')
        
        with pytest.raises(OptimizationError):
            optimize_steel_task(task_id=1)
        
        # 验证任务状态被更新为失败
        assert mock_task.status == 'failed'
    
    @patch('app.tasks.optimization.optimize_steel_task.delay')
    def test_batch_optimize_task(self, mock_optimize_task):
        """
        测试批量优化任务
        """
        task_ids = [1, 2, 3]
        mock_optimize_task.return_value.id = 'celery_task_123'
        
        result = batch_optimize_task(task_ids)
        
        assert result['success'] is True
        assert result['total_tasks'] == 3
        assert len(result['celery_task_ids']) == 3
        assert mock_optimize_task.call_count == 3
    
    @patch('app.tasks.optimization.current_app')
    def test_cancel_optimization_task(self, mock_app):
        """
        测试取消优化任务
        """
        mock_celery = Mock()
        mock_app.celery = mock_celery
        mock_celery.control.revoke.return_value = None
        
        result = cancel_optimization_task(celery_task_id='task_123')
        
        assert result['success'] is True
        mock_celery.control.revoke.assert_called_once_with('task_123', terminate=True)
    
    @patch('app.tasks.optimization.db')
    def test_update_task_status(self, mock_db):
        """
        测试更新任务状态
        """
        mock_task = Mock()
        mock_db.session.query.return_value.get.return_value = mock_task
        
        update_task_status(task_id=1, status='completed', message='优化完成')
        
        assert mock_task.status == 'completed'
        assert mock_task.status_message == '优化完成'
        mock_db.session.commit.assert_called_once()
    
    @patch('app.tasks.optimization.db')
    def test_update_task_progress(self, mock_db):
        """
        测试更新任务进度
        """
        mock_task = Mock()
        mock_db.session.query.return_value.get.return_value = mock_task
        
        update_task_progress(task_id=1, progress=75.0, message='优化进行中')
        
        assert mock_task.progress == 75.0
        assert mock_task.status_message == '优化进行中'
        mock_db.session.commit.assert_called_once()


class TestFileTasks:
    """
    文件任务测试
    """
    
    @patch('app.tasks.file.FileService')
    @patch('app.tasks.file.db')
    def test_process_file_upload_task_success(self, mock_db, mock_service):
        """
        测试文件上传处理任务成功
        """
        mock_file = Mock()
        mock_file.id = 1
        mock_file.file_path = '/uploads/test.xlsx'
        mock_file.status = 'pending'
        mock_db.session.query.return_value.get.return_value = mock_file
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.process_file.return_value = {
            'success': True,
            'records_processed': 100,
            'errors': []
        }
        
        result = process_file_upload_task(file_id=1)
        
        assert result['success'] is True
        assert result['file_id'] == 1
        assert result['records_processed'] == 100
        mock_service_instance.process_file.assert_called_once()
    
    @patch('app.tasks.file.FileService')
    @patch('app.tasks.file.db')
    def test_process_file_upload_task_virus_detected(self, mock_db, mock_service):
        """
        测试文件上传处理 - 检测到病毒
        """
        mock_file = Mock()
        mock_file.id = 1
        mock_file.file_path = '/uploads/virus.exe'
        mock_file.status = 'pending'
        mock_db.session.query.return_value.get.return_value = mock_file
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.scan_for_viruses.return_value = {
            'is_clean': False,
            'threats': ['Trojan.Generic']
        }
        
        with pytest.raises(FileError) as exc_info:
            process_file_upload_task(file_id=1)
        
        assert '病毒' in str(exc_info.value)
        assert mock_file.status == 'failed'
    
    @patch('app.tasks.file.ImportService')
    @patch('app.tasks.file.db')
    def test_import_data_task_success(self, mock_db, mock_service):
        """
        测试数据导入任务成功
        """
        import_data = {
            'file_path': '/uploads/data.xlsx',
            'data_type': 'design_steel',
            'user_id': 1
        }
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.import_data.return_value = {
            'success': True,
            'imported_count': 50,
            'skipped_count': 5,
            'error_count': 0
        }
        
        result = import_data_task(import_data)
        
        assert result['success'] is True
        assert result['imported_count'] == 50
        assert result['skipped_count'] == 5
        mock_service_instance.import_data.assert_called_once()
    
    @patch('app.tasks.file.FileService')
    def test_validate_file_task(self, mock_service):
        """
        测试文件验证任务
        """
        file_path = '/uploads/test.xlsx'
        validation_rules = {
            'max_size': 10 * 1024 * 1024,  # 10MB
            'allowed_types': ['xlsx', 'csv'],
            'required_columns': ['name', 'material', 'length']
        }
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.validate_file.return_value = {
            'is_valid': True,
            'errors': [],
            'warnings': ['某些行缺少可选字段']
        }
        
        result = validate_file_task(file_path, validation_rules)
        
        assert result['is_valid'] is True
        assert len(result['errors']) == 0
        assert len(result['warnings']) == 1
    
    @patch('app.tasks.file.FileService')
    def test_convert_file_format_task(self, mock_service):
        """
        测试文件格式转换任务
        """
        conversion_data = {
            'source_path': '/uploads/data.csv',
            'target_format': 'xlsx',
            'target_path': '/uploads/data.xlsx'
        }
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.convert_format.return_value = {
            'success': True,
            'output_path': '/uploads/data.xlsx',
            'file_size': 2048
        }
        
        result = convert_file_format_task(conversion_data)
        
        assert result['success'] is True
        assert result['output_path'] == '/uploads/data.xlsx'
        mock_service_instance.convert_format.assert_called_once()


class TestExportTasks:
    """
    导出任务测试
    """
    
    @patch('app.tasks.export.ExportService')
    def test_export_optimization_report_task(self, mock_service):
        """
        测试导出优化报告任务
        """
        export_data = {
            'task_id': 1,
            'format': 'excel',
            'include_charts': True,
            'user_id': 1
        }
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.export_optimization_report.return_value = {
            'success': True,
            'file_path': '/exports/optimization_report_1.xlsx',
            'file_size': 1024 * 1024
        }
        
        result = export_optimization_report_task(export_data)
        
        assert result['success'] is True
        assert 'file_path' in result
        assert result['file_size'] == 1024 * 1024
        mock_service_instance.export_optimization_report.assert_called_once()
    
    @patch('app.tasks.export.ExportService')
    def test_export_inventory_report_task(self, mock_service):
        """
        测试导出库存报告任务
        """
        export_data = {
            'report_type': 'inventory_summary',
            'format': 'pdf',
            'date_range': {
                'start_date': '2024-01-01',
                'end_date': '2024-12-31'
            },
            'user_id': 1
        }
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.export_inventory_report.return_value = {
            'success': True,
            'file_path': '/exports/inventory_report.pdf',
            'file_size': 512 * 1024
        }
        
        result = export_inventory_report_task(export_data)
        
        assert result['success'] is True
        assert result['file_path'].endswith('.pdf')
        mock_service_instance.export_inventory_report.assert_called_once()
    
    @patch('app.tasks.export.export_optimization_report_task.delay')
    @patch('app.tasks.export.export_inventory_report_task.delay')
    def test_batch_export_task(self, mock_inventory_export, mock_optimization_export):
        """
        测试批量导出任务
        """
        export_requests = [
            {'type': 'optimization_report', 'data': {'task_id': 1}},
            {'type': 'inventory_report', 'data': {'report_type': 'summary'}}
        ]
        
        mock_optimization_export.return_value.id = 'export_task_1'
        mock_inventory_export.return_value.id = 'export_task_2'
        
        result = batch_export_task(export_requests)
        
        assert result['success'] is True
        assert result['total_exports'] == 2
        assert len(result['celery_task_ids']) == 2
        mock_optimization_export.assert_called_once()
        mock_inventory_export.assert_called_once()


class TestNotificationTasks:
    """
    通知任务测试
    """
    
    @patch('app.tasks.notification.NotificationService')
    def test_send_email_notification_task_success(self, mock_service):
        """
        测试发送邮件通知任务成功
        """
        notification_data = {
            'to': 'user@example.com',
            'subject': '测试邮件',
            'body': '这是一封测试邮件',
            'html': '<p>这是一封测试邮件</p>'
        }
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.send_email.return_value = {
            'success': True,
            'message_id': 'msg_123'
        }
        
        result = send_email_notification_task(notification_data)
        
        assert result['success'] is True
        assert result['message_id'] == 'msg_123'
        mock_service_instance.send_email.assert_called_once()
    
    @patch('app.tasks.notification.NotificationService')
    def test_send_email_notification_task_failure(self, mock_service):
        """
        测试发送邮件通知任务失败
        """
        notification_data = {
            'to': 'invalid_email',
            'subject': '测试邮件',
            'body': '这是一封测试邮件'
        }
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.send_email.side_effect = Exception('SMTP错误')
        
        with pytest.raises(Exception) as exc_info:
            send_email_notification_task(notification_data)
        
        assert 'SMTP错误' in str(exc_info.value)
    
    @patch('app.tasks.notification.send_email_notification_task.delay')
    def test_send_batch_email_task(self, mock_send_email):
        """
        测试批量发送邮件任务
        """
        email_list = [
            {'to': 'user1@example.com', 'subject': '邮件1', 'body': '内容1'},
            {'to': 'user2@example.com', 'subject': '邮件2', 'body': '内容2'},
            {'to': 'user3@example.com', 'subject': '邮件3', 'body': '内容3'}
        ]
        
        mock_send_email.return_value.id = 'email_task_123'
        
        result = send_batch_email_task(email_list)
        
        assert result['success'] is True
        assert result['total_emails'] == 3
        assert len(result['celery_task_ids']) == 3
        assert mock_send_email.call_count == 3
    
    @patch('app.tasks.notification.NotificationService')
    def test_send_system_notification_task(self, mock_service):
        """
        测试发送系统通知任务
        """
        notification_data = {
            'user_id': 1,
            'type': 'optimization_completed',
            'title': '优化完成',
            'message': '您的优化任务已完成',
            'data': {'task_id': 123}
        }
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.send_system_notification.return_value = {
            'success': True,
            'notification_id': 'notif_123'
        }
        
        result = send_system_notification_task(notification_data)
        
        assert result['success'] is True
        assert result['notification_id'] == 'notif_123'
        mock_service_instance.send_system_notification.assert_called_once()
    
    @patch('app.tasks.notification.send_email_notification_task.delay')
    @patch('app.tasks.notification.send_system_notification_task.delay')
    def test_send_optimization_completion_notification_task(self, mock_system_notif, mock_email_notif):
        """
        测试发送优化完成通知任务
        """
        notification_data = {
            'task_id': 1,
            'user_id': 1,
            'user_email': 'user@example.com',
            'task_name': '钢材优化任务',
            'results': {
                'total_efficiency': 0.85,
                'total_waste': 1000.0
            }
        }
        
        mock_email_notif.return_value.id = 'email_task_123'
        mock_system_notif.return_value.id = 'system_notif_123'
        
        result = send_optimization_completion_notification_task(notification_data)
        
        assert result['success'] is True
        assert 'email_task_id' in result
        assert 'system_notification_id' in result
        mock_email_notif.assert_called_once()
        mock_system_notif.assert_called_once()


class TestCleanupTasks:
    """
    清理任务测试
    """
    
    @patch('app.tasks.cleanup.os.path.exists')
    @patch('app.tasks.cleanup.os.remove')
    @patch('app.tasks.cleanup.os.listdir')
    def test_cleanup_temporary_files_task(self, mock_listdir, mock_remove, mock_exists):
        """
        测试清理临时文件任务
        """
        # 模拟临时文件
        mock_listdir.return_value = ['temp1.tmp', 'temp2.tmp', 'keep.xlsx']
        mock_exists.return_value = True
        
        result = cleanup_temporary_files_task()
        
        assert result['success'] is True
        assert result['files_cleaned'] >= 0
        # 应该只删除.tmp文件
        assert mock_remove.call_count >= 2
    
    @patch('app.tasks.cleanup.db')
    @patch('app.tasks.cleanup.os.path.getsize')
    @patch('app.tasks.cleanup.os.remove')
    def test_cleanup_disk_space_task(self, mock_remove, mock_getsize, mock_db):
        """
        测试清理磁盘空间任务
        """
        # 模拟过期的文件记录
        mock_expired_files = [
            Mock(file_path='/uploads/old1.xlsx'),
            Mock(file_path='/uploads/old2.xlsx')
        ]
        mock_db.session.query.return_value.filter.return_value.all.return_value = mock_expired_files
        mock_getsize.return_value = 1024 * 1024  # 1MB per file
        
        result = cleanup_disk_space_task()
        
        assert result['success'] is True
        assert result['space_freed'] >= 0
        assert mock_remove.call_count >= 2


class TestMonitoringTasks:
    """
    监控任务测试
    """
    
    @patch('app.tasks.monitoring.psutil')
    @patch('app.tasks.monitoring.db')
    def test_system_monitoring_task(self, mock_db, mock_psutil):
        """
        测试系统监控任务
        """
        # 模拟系统指标
        mock_psutil.cpu_percent.return_value = 45.5
        mock_psutil.virtual_memory.return_value.percent = 60.2
        mock_psutil.disk_usage.return_value.percent = 75.8
        
        result = system_monitoring_task()
        
        assert result['success'] is True
        assert 'metrics' in result
        assert result['metrics']['cpu_usage'] == 45.5
        assert result['metrics']['memory_usage'] == 60.2
        assert result['metrics']['disk_usage'] == 75.8
        
        # 验证指标被保存到数据库
        mock_db.session.add.assert_called()
        mock_db.session.commit.assert_called()
    
    @patch('app.tasks.monitoring.db')
    @patch('app.tasks.monitoring.redis_client')
    def test_health_check_task(self, mock_redis, mock_db):
        """
        测试健康检查任务
        """
        # 模拟数据库连接正常
        mock_db.session.execute.return_value = None
        
        # 模拟Redis连接正常
        mock_redis.ping.return_value = True
        
        result = health_check_task()
        
        assert result['success'] is True
        assert result['database_status'] == 'healthy'
        assert result['redis_status'] == 'healthy'
        assert result['overall_status'] == 'healthy'
    
    @patch('app.tasks.monitoring.db')
    def test_performance_monitoring_task(self, mock_db):
        """
        测试性能监控任务
        """
        # 模拟历史指标数据
        mock_metrics = [
            Mock(cpu_usage=40.0, memory_usage=50.0, created_at=datetime.now() - timedelta(hours=1)),
            Mock(cpu_usage=45.0, memory_usage=55.0, created_at=datetime.now() - timedelta(hours=2)),
            Mock(cpu_usage=50.0, memory_usage=60.0, created_at=datetime.now() - timedelta(hours=3))
        ]
        mock_db.session.query.return_value.filter.return_value.order_by.return_value.all.return_value = mock_metrics
        
        result = performance_monitoring_task()
        
        assert result['success'] is True
        assert 'performance_trends' in result
        assert 'recommendations' in result
    
    @patch('app.tasks.monitoring.db')
    def test_database_monitoring_task(self, mock_db):
        """
        测试数据库监控任务
        """
        # 模拟数据库统计信息
        mock_db.session.execute.return_value.fetchall.return_value = [
            ('design_steels', 1000),
            ('module_steels', 500),
            ('optimization_tasks', 200)
        ]
        
        result = database_monitoring_task()
        
        assert result['success'] is True
        assert 'table_statistics' in result
        assert 'connection_status' in result
        assert 'recommendations' in result


class TestReportingTasks:
    """
    报告任务测试
    """
    
    @patch('app.tasks.reporting.ReportService')
    @patch('app.tasks.reporting.send_email_notification_task.delay')
    def test_daily_report_task(self, mock_send_email, mock_service):
        """
        测试日报任务
        """
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.generate_daily_report.return_value = {
            'report_date': '2024-01-15',
            'total_optimizations': 10,
            'total_efficiency': 0.85,
            'system_alerts': 2
        }
        
        mock_send_email.return_value.id = 'email_task_123'
        
        result = daily_report_task()
        
        assert result['success'] is True
        assert 'report_data' in result
        assert result['report_data']['total_optimizations'] == 10
        mock_service_instance.generate_daily_report.assert_called_once()
        mock_send_email.assert_called_once()
    
    @patch('app.tasks.reporting.ReportService')
    def test_weekly_report_task(self, mock_service):
        """
        测试周报任务
        """
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.generate_weekly_report.return_value = {
            'week_start': '2024-01-08',
            'week_end': '2024-01-14',
            'weekly_trends': {
                'optimization_count': [2, 3, 1, 4, 2, 1, 0],
                'efficiency_trend': [0.8, 0.82, 0.85, 0.83, 0.87, 0.84, 0.0]
            }
        }
        
        result = weekly_report_task()
        
        assert result['success'] is True
        assert 'report_data' in result
        assert 'weekly_trends' in result['report_data']
        mock_service_instance.generate_weekly_report.assert_called_once()
    
    @patch('app.tasks.reporting.ReportService')
    def test_monthly_report_task(self, mock_service):
        """
        测试月报任务
        """
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.generate_monthly_report.return_value = {
            'month': '2024-01',
            'total_optimizations': 150,
            'average_efficiency': 0.84,
            'cost_savings': 50000.0,
            'top_materials': ['Q235', 'Q345', 'Q420']
        }
        
        result = monthly_report_task()
        
        assert result['success'] is True
        assert 'report_data' in result
        assert result['report_data']['total_optimizations'] == 150
        assert result['report_data']['cost_savings'] == 50000.0
        mock_service_instance.generate_monthly_report.assert_called_once()
    
    @patch('app.tasks.reporting.ReportService')
    def test_generate_performance_report_task(self, mock_service):
        """
        测试生成性能报告任务
        """
        report_params = {
            'start_date': '2024-01-01',
            'end_date': '2024-01-31',
            'include_charts': True,
            'format': 'pdf'
        }
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.generate_performance_report.return_value = {
            'success': True,
            'file_path': '/reports/performance_2024_01.pdf',
            'file_size': 2 * 1024 * 1024,
            'charts_included': True
        }
        
        result = generate_performance_report_task(report_params)
        
        assert result['success'] is True
        assert result['file_path'].endswith('.pdf')
        assert result['charts_included'] is True
        mock_service_instance.generate_performance_report.assert_called_once()


class TestTaskRetry:
    """
    任务重试测试
    """
    
    @patch('app.tasks.optimization.OptimizationService')
    @patch('app.tasks.optimization.db')
    def test_optimize_steel_task_retry_on_temporary_failure(self, mock_db, mock_service):
        """
        测试优化任务在临时失败时重试
        """
        mock_task = Mock()
        mock_task.id = 1
        mock_task.status = 'pending'
        mock_task.parameters = {'algorithm': 'genetic'}
        mock_db.session.query.return_value.get.return_value = mock_task
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        
        # 第一次调用失败，第二次成功
        mock_service_instance.optimize.side_effect = [
            Exception('临时网络错误'),
            {
                'cutting_plans': [{'design_steel_id': 1, 'efficiency': 0.8}],
                'total_efficiency': 0.8,
                'total_waste': 1000.0
            }
        ]
        
        # 模拟Celery重试机制
        with patch('app.tasks.optimization.optimize_steel_task.retry') as mock_retry:
            mock_retry.side_effect = Retry('重试中')
            
            with pytest.raises(Retry):
                optimize_steel_task(task_id=1)
            
            mock_retry.assert_called_once()
    
    @patch('app.tasks.file.FileService')
    @patch('app.tasks.file.db')
    def test_process_file_upload_task_max_retries(self, mock_db, mock_service):
        """
        测试文件处理任务达到最大重试次数
        """
        mock_file = Mock()
        mock_file.id = 1
        mock_file.file_path = '/uploads/test.xlsx'
        mock_file.status = 'pending'
        mock_db.session.query.return_value.get.return_value = mock_file
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.process_file.side_effect = Exception('持续失败')
        
        # 模拟达到最大重试次数
        with patch('app.tasks.file.process_file_upload_task.retry') as mock_retry:
            mock_retry.side_effect = Exception('达到最大重试次数')
            
            with pytest.raises(Exception) as exc_info:
                process_file_upload_task(file_id=1)
            
            assert '达到最大重试次数' in str(exc_info.value)


class TestTaskChaining:
    """
    任务链测试
    """
    
    @patch('app.tasks.optimization.optimize_steel_task.delay')
    @patch('app.tasks.notification.send_optimization_completion_notification_task.delay')
    @patch('app.tasks.export.export_optimization_report_task.delay')
    def test_optimization_workflow_chain(self, mock_export, mock_notification, mock_optimize):
        """
        测试优化工作流链
        """
        # 模拟任务链：优化 -> 通知 -> 导出
        mock_optimize.return_value.id = 'optimize_task_123'
        mock_notification.return_value.id = 'notification_task_123'
        mock_export.return_value.id = 'export_task_123'
        
        # 模拟优化完成后的回调
        def optimization_completed_callback(task_id, results):
            # 发送完成通知
            notification_data = {
                'task_id': task_id,
                'user_id': 1,
                'results': results
            }
            send_optimization_completion_notification_task.delay(notification_data)
            
            # 导出报告
            export_data = {
                'task_id': task_id,
                'format': 'excel',
                'user_id': 1
            }
            export_optimization_report_task.delay(export_data)
        
        # 启动优化任务
        optimize_task_id = optimize_steel_task.delay(task_id=1)
        
        # 模拟优化完成
        optimization_results = {
            'cutting_plans': [{'design_steel_id': 1, 'efficiency': 0.8}],
            'total_efficiency': 0.8,
            'total_waste': 1000.0
        }
        optimization_completed_callback(1, optimization_results)
        
        # 验证任务链执行
        mock_optimize.assert_called_once()
        mock_notification.assert_called_once()
        mock_export.assert_called_once()


class TestTaskPerformance:
    """
    任务性能测试
    """
    
    @pytest.mark.performance
    @patch('app.tasks.optimization.OptimizationService')
    @patch('app.tasks.optimization.db')
    def test_optimize_steel_task_performance(self, mock_db, mock_service):
        """
        测试优化任务性能
        """
        import time
        
        mock_task = Mock()
        mock_task.id = 1
        mock_task.status = 'pending'
        mock_task.parameters = {'algorithm': 'genetic'}
        mock_db.session.query.return_value.get.return_value = mock_task
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.optimize.return_value = {
            'cutting_plans': [{'design_steel_id': 1, 'efficiency': 0.8}],
            'total_efficiency': 0.8,
            'total_waste': 1000.0
        }
        
        start_time = time.time()
        result = optimize_steel_task(task_id=1)
        end_time = time.time()
        
        execution_time = end_time - start_time
        
        assert result['success'] is True
        assert execution_time < 5.0  # 任务应该在5秒内完成
    
    @pytest.mark.performance
    @patch('app.tasks.file.FileService')
    @patch('app.tasks.file.db')
    def test_process_file_upload_task_performance(self, mock_db, mock_service):
        """
        测试文件处理任务性能
        """
        import time
        
        mock_file = Mock()
        mock_file.id = 1
        mock_file.file_path = '/uploads/large_file.xlsx'
        mock_file.status = 'pending'
        mock_db.session.query.return_value.get.return_value = mock_file
        
        mock_service_instance = Mock()
        mock_service.return_value = mock_service_instance
        mock_service_instance.process_file.return_value = {
            'success': True,
            'records_processed': 10000,
            'errors': []
        }
        
        start_time = time.time()
        result = process_file_upload_task(file_id=1)
        end_time = time.time()
        
        execution_time = end_time - start_time
        
        assert result['success'] is True
        assert execution_time < 10.0  # 大文件处理应该在10秒内完成
    
    @pytest.mark.performance
    def test_concurrent_task_execution(self):
        """
        测试并发任务执行
        """
        import threading
        import time
        
        results = []
        
        def execute_task(task_id):
            with patch('app.tasks.optimization.OptimizationService') as mock_service:
                with patch('app.tasks.optimization.db') as mock_db:
                    mock_task = Mock()
                    mock_task.id = task_id
                    mock_task.status = 'pending'
                    mock_task.parameters = {'algorithm': 'genetic'}
                    mock_db.session.query.return_value.get.return_value = mock_task
                    
                    mock_service_instance = Mock()
                    mock_service.return_value = mock_service_instance
                    mock_service_instance.optimize.return_value = {
                        'cutting_plans': [{'design_steel_id': task_id, 'efficiency': 0.8}],
                        'total_efficiency': 0.8,
                        'total_waste': 1000.0
                    }
                    
                    start_time = time.time()
                    result = optimize_steel_task(task_id=task_id)
                    end_time = time.time()
                    
                    results.append({
                        'task_id': task_id,
                        'success': result['success'],
                        'execution_time': end_time - start_time
                    })
        
        # 创建5个并发任务
        threads = []
        for i in range(1, 6):
            thread = threading.Thread(target=execute_task, args=(i,))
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
        assert len(results) == 5
        for result in results:
            assert result['success'] is True
            assert result['execution_time'] < 5.0
        
        assert total_time < 15.0  # 5个并发任务应该在15秒内完成