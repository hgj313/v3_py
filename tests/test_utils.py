# -*- coding: utf-8 -*-
"""
工具函数测试
"""

import pytest
import os
import tempfile
from datetime import datetime, timedelta
from unittest.mock import patch, Mock, mock_open

from app.utils.validators import (
    validate_steel_data, validate_optimization_parameters,
    validate_file_upload, validate_constraint_data
)
from app.utils.formatters import (
    format_steel_data, format_optimization_result,
    format_file_info, format_datetime
)
from app.utils.calculators import (
    calculate_steel_weight, calculate_cutting_efficiency,
    calculate_material_utilization, calculate_waste_percentage
)
from app.utils.file_handlers import (
    save_uploaded_file, validate_file_type,
    get_file_extension, generate_unique_filename,
    scan_file_for_viruses, compress_file
)
from app.utils.security import (
    hash_password, verify_password,
    generate_token, verify_token,
    sanitize_input, validate_permissions
)
from app.utils.cache import (
    cache_key_generator, cache_result,
    invalidate_cache, get_cached_result
)
from app.utils.notifications import (
    send_email_notification, send_system_notification,
    format_notification_message, get_notification_template
)
from app.exceptions import ValidationError, FileError, SecurityError


class TestValidators:
    """
    验证器测试
    """
    
    def test_validate_steel_data_success(self):
        """
        测试钢材数据验证成功
        """
        steel_data = {
            'name': '测试钢材',
            'material': 'Q235',
            'length': 6000.0,
            'width': 200.0,
            'thickness': 10.0,
            'weight': 94.2,
            'quantity': 5
        }
        
        result = validate_steel_data(steel_data)
        assert result['is_valid'] is True
        assert len(result['errors']) == 0
    
    def test_validate_steel_data_missing_fields(self):
        """
        测试钢材数据验证 - 缺少字段
        """
        steel_data = {
            'name': '测试钢材',
            'material': 'Q235'
            # 缺少必填字段
        }
        
        result = validate_steel_data(steel_data)
        assert result['is_valid'] is False
        assert len(result['errors']) > 0
        assert any('length' in error for error in result['errors'])
    
    def test_validate_steel_data_invalid_values(self):
        """
        测试钢材数据验证 - 无效值
        """
        steel_data = {
            'name': '',  # 空名称
            'material': 'Q235',
            'length': -1000.0,  # 负长度
            'width': 0,  # 零宽度
            'thickness': 10.0,
            'weight': 94.2,
            'quantity': -1  # 负数量
        }
        
        result = validate_steel_data(steel_data)
        assert result['is_valid'] is False
        assert len(result['errors']) >= 3
    
    def test_validate_optimization_parameters_success(self):
        """
        测试优化参数验证成功
        """
        params = {
            'algorithm': 'genetic',
            'max_iterations': 1000,
            'population_size': 50,
            'mutation_rate': 0.1,
            'crossover_rate': 0.8
        }
        
        result = validate_optimization_parameters(params)
        assert result['is_valid'] is True
        assert len(result['errors']) == 0
    
    def test_validate_optimization_parameters_invalid(self):
        """
        测试优化参数验证失败
        """
        params = {
            'algorithm': 'invalid_algorithm',
            'max_iterations': -100,  # 负数
            'population_size': 0,  # 零值
            'mutation_rate': 1.5,  # 超出范围
            'crossover_rate': -0.1  # 负数
        }
        
        result = validate_optimization_parameters(params)
        assert result['is_valid'] is False
        assert len(result['errors']) >= 4
    
    def test_validate_file_upload_success(self):
        """
        测试文件上传验证成功
        """
        file_info = {
            'filename': 'test.xlsx',
            'size': 1024 * 1024,  # 1MB
            'content_type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        }
        
        result = validate_file_upload(file_info)
        assert result['is_valid'] is True
        assert len(result['errors']) == 0
    
    def test_validate_file_upload_invalid_type(self):
        """
        测试文件上传验证 - 无效类型
        """
        file_info = {
            'filename': 'test.exe',
            'size': 1024,
            'content_type': 'application/x-executable'
        }
        
        result = validate_file_upload(file_info)
        assert result['is_valid'] is False
        assert any('文件类型' in error for error in result['errors'])
    
    def test_validate_file_upload_too_large(self):
        """
        测试文件上传验证 - 文件过大
        """
        file_info = {
            'filename': 'test.xlsx',
            'size': 100 * 1024 * 1024,  # 100MB
            'content_type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        }
        
        result = validate_file_upload(file_info)
        assert result['is_valid'] is False
        assert any('文件大小' in error for error in result['errors'])
    
    def test_validate_constraint_data_success(self):
        """
        测试约束数据验证成功
        """
        constraint_data = {
            'name': '最小长度约束',
            'constraint_type': 'min_length',
            'target_type': 'design_steel',
            'parameters': {
                'min_value': 1000.0,
                'unit': 'mm'
            }
        }
        
        result = validate_constraint_data(constraint_data)
        assert result['is_valid'] is True
        assert len(result['errors']) == 0
    
    def test_validate_constraint_data_invalid(self):
        """
        测试约束数据验证失败
        """
        constraint_data = {
            'name': '',  # 空名称
            'constraint_type': 'invalid_type',
            'target_type': 'invalid_target',
            'parameters': {}  # 空参数
        }
        
        result = validate_constraint_data(constraint_data)
        assert result['is_valid'] is False
        assert len(result['errors']) >= 3


class TestFormatters:
    """
    格式化器测试
    """
    
    def test_format_steel_data(self):
        """
        测试钢材数据格式化
        """
        steel_data = {
            'id': 1,
            'name': '测试钢材',
            'material': 'Q235',
            'length': 6000.0,
            'width': 200.0,
            'thickness': 10.0,
            'weight': 94.2,
            'quantity': 5,
            'created_at': datetime(2024, 1, 1, 12, 0, 0)
        }
        
        formatted = format_steel_data(steel_data)
        
        assert formatted['id'] == 1
        assert formatted['name'] == '测试钢材'
        assert formatted['dimensions'] == '6000.0 × 200.0 × 10.0 mm'
        assert formatted['total_weight'] == 471.0  # 94.2 * 5
        assert 'created_at' in formatted
    
    def test_format_optimization_result(self):
        """
        测试优化结果格式化
        """
        result_data = {
            'task_id': 1,
            'status': 'completed',
            'total_efficiency': 0.85,
            'total_waste': 1500.0,
            'cutting_plans': [
                {
                    'design_steel_id': 1,
                    'module_steel_id': 1,
                    'cut_length': 6000.0,
                    'efficiency': 0.8
                }
            ],
            'execution_time': 120.5
        }
        
        formatted = format_optimization_result(result_data)
        
        assert formatted['task_id'] == 1
        assert formatted['efficiency_percentage'] == '85.0%'
        assert formatted['waste_kg'] == '1.5 kg'
        assert formatted['execution_time_formatted'] == '2分0秒'
        assert len(formatted['cutting_plans']) == 1
    
    def test_format_file_info(self):
        """
        测试文件信息格式化
        """
        file_data = {
            'id': 1,
            'filename': 'test_file.xlsx',
            'original_filename': '测试文件.xlsx',
            'file_size': 1048576,  # 1MB
            'status': 'completed',
            'uploaded_at': datetime(2024, 1, 1, 12, 0, 0)
        }
        
        formatted = format_file_info(file_data)
        
        assert formatted['id'] == 1
        assert formatted['display_name'] == '测试文件.xlsx'
        assert formatted['size_formatted'] == '1.0 MB'
        assert formatted['status_text'] == '处理完成'
        assert 'uploaded_at' in formatted
    
    def test_format_datetime(self):
        """
        测试日期时间格式化
        """
        dt = datetime(2024, 1, 15, 14, 30, 45)
        
        # 默认格式
        formatted_default = format_datetime(dt)
        assert formatted_default == '2024-01-15 14:30:45'
        
        # 自定义格式
        formatted_custom = format_datetime(dt, '%Y年%m月%d日 %H:%M')
        assert formatted_custom == '2024年01月15日 14:30'
        
        # 相对时间
        now = datetime.now()
        recent_time = now - timedelta(minutes=5)
        formatted_relative = format_datetime(recent_time, relative=True)
        assert '5分钟前' in formatted_relative


class TestCalculators:
    """
    计算器测试
    """
    
    def test_calculate_steel_weight(self):
        """
        测试钢材重量计算
        """
        # 测试矩形钢材重量计算
        weight = calculate_steel_weight(
            length=6000.0,  # mm
            width=200.0,    # mm
            thickness=10.0, # mm
            material='Q235'
        )
        
        # Q235钢材密度约为7.85 g/cm³
        expected_weight = (6000 * 200 * 10) / 1000000 * 7.85  # kg
        assert abs(weight - expected_weight) < 0.1
    
    def test_calculate_steel_weight_different_materials(self):
        """
        测试不同材料的钢材重量计算
        """
        dimensions = {
            'length': 6000.0,
            'width': 200.0,
            'thickness': 10.0
        }
        
        weight_q235 = calculate_steel_weight(**dimensions, material='Q235')
        weight_q345 = calculate_steel_weight(**dimensions, material='Q345')
        weight_stainless = calculate_steel_weight(**dimensions, material='304')
        
        # 不同材料密度不同，重量应该不同
        assert weight_q235 != weight_q345
        assert weight_q235 != weight_stainless
    
    def test_calculate_cutting_efficiency(self):
        """
        测试切割效率计算
        """
        cutting_plan = {
            'module_steel_length': 12000.0,
            'cuts': [
                {'length': 6000.0, 'quantity': 1},
                {'length': 5000.0, 'quantity': 1}
            ],
            'kerf_width': 3.0  # 切缝宽度
        }
        
        efficiency = calculate_cutting_efficiency(cutting_plan)
        
        # 有效长度 = 6000 + 5000 = 11000
        # 切缝损失 = 1 * 3 = 3 (一个切缝)
        # 效率 = 11000 / (12000 - 3) ≈ 0.917
        expected_efficiency = 11000.0 / (12000.0 - 3.0)
        assert abs(efficiency - expected_efficiency) < 0.001
    
    def test_calculate_material_utilization(self):
        """
        测试材料利用率计算
        """
        optimization_result = {
            'total_design_steel_volume': 1000.0,  # 设计钢材总体积
            'total_module_steel_used': 1200.0,    # 使用的模块钢材总体积
            'total_waste': 200.0                  # 总废料体积
        }
        
        utilization = calculate_material_utilization(optimization_result)
        
        # 利用率 = 有效使用体积 / 总使用体积
        # = 1000 / 1200 ≈ 0.833
        expected_utilization = 1000.0 / 1200.0
        assert abs(utilization - expected_utilization) < 0.001
    
    def test_calculate_waste_percentage(self):
        """
        测试废料百分比计算
        """
        cutting_data = {
            'total_material_used': 1200.0,
            'total_waste': 200.0
        }
        
        waste_percentage = calculate_waste_percentage(cutting_data)
        
        # 废料百分比 = 200 / 1200 * 100 ≈ 16.67%
        expected_percentage = (200.0 / 1200.0) * 100
        assert abs(waste_percentage - expected_percentage) < 0.01
    
    def test_calculate_zero_waste(self):
        """
        测试零废料情况
        """
        cutting_data = {
            'total_material_used': 1000.0,
            'total_waste': 0.0
        }
        
        waste_percentage = calculate_waste_percentage(cutting_data)
        assert waste_percentage == 0.0


class TestFileHandlers:
    """
    文件处理器测试
    """
    
    def test_validate_file_type_success(self):
        """
        测试文件类型验证成功
        """
        valid_files = [
            'test.xlsx',
            'data.csv',
            'report.pdf',
            'image.jpg',
            'document.docx'
        ]
        
        for filename in valid_files:
            assert validate_file_type(filename) is True
    
    def test_validate_file_type_failure(self):
        """
        测试文件类型验证失败
        """
        invalid_files = [
            'virus.exe',
            'script.bat',
            'malware.scr',
            'unknown.xyz'
        ]
        
        for filename in invalid_files:
            assert validate_file_type(filename) is False
    
    def test_get_file_extension(self):
        """
        测试获取文件扩展名
        """
        test_cases = [
            ('test.xlsx', 'xlsx'),
            ('data.CSV', 'csv'),  # 测试大小写
            ('file.tar.gz', 'gz'),
            ('noextension', ''),
            ('.hidden', ''),
            ('file.', '')
        ]
        
        for filename, expected_ext in test_cases:
            assert get_file_extension(filename) == expected_ext
    
    def test_generate_unique_filename(self):
        """
        测试生成唯一文件名
        """
        original_filename = 'test.xlsx'
        
        # 生成多个文件名，应该都不相同
        filenames = set()
        for _ in range(10):
            unique_name = generate_unique_filename(original_filename)
            filenames.add(unique_name)
            assert unique_name.endswith('.xlsx')
            assert 'test' in unique_name
        
        assert len(filenames) == 10  # 所有文件名都应该是唯一的
    
    def test_save_uploaded_file(self):
        """
        测试保存上传文件
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # 模拟文件对象
            mock_file = Mock()
            mock_file.filename = 'test.xlsx'
            mock_file.save = Mock()
            
            file_path = save_uploaded_file(mock_file, temp_dir)
            
            assert file_path.startswith(temp_dir)
            assert file_path.endswith('.xlsx')
            mock_file.save.assert_called_once()
    
    @patch('app.utils.file_handlers.subprocess.run')
    def test_scan_file_for_viruses_clean(self, mock_subprocess):
        """
        测试病毒扫描 - 文件干净
        """
        mock_subprocess.return_value.returncode = 0
        mock_subprocess.return_value.stdout = 'No threats found'
        
        result = scan_file_for_viruses('/path/to/clean_file.xlsx')
        
        assert result['is_clean'] is True
        assert result['threats'] == []
    
    @patch('app.utils.file_handlers.subprocess.run')
    def test_scan_file_for_viruses_infected(self, mock_subprocess):
        """
        测试病毒扫描 - 文件感染
        """
        mock_subprocess.return_value.returncode = 1
        mock_subprocess.return_value.stdout = 'Threat found: Trojan.Generic'
        
        result = scan_file_for_viruses('/path/to/infected_file.exe')
        
        assert result['is_clean'] is False
        assert len(result['threats']) > 0
    
    @patch('app.utils.file_handlers.zipfile.ZipFile')
    def test_compress_file(self, mock_zipfile):
        """
        测试文件压缩
        """
        mock_zip = Mock()
        mock_zipfile.return_value.__enter__.return_value = mock_zip
        
        with tempfile.NamedTemporaryFile() as temp_file:
            compressed_path = compress_file(temp_file.name)
            
            assert compressed_path.endswith('.zip')
            mock_zip.write.assert_called_once()


class TestSecurity:
    """
    安全工具测试
    """
    
    def test_hash_password(self):
        """
        测试密码哈希
        """
        password = 'test_password_123'
        hashed = hash_password(password)
        
        assert hashed != password
        assert len(hashed) > 50  # bcrypt哈希长度
        assert hashed.startswith('$2b$')  # bcrypt前缀
    
    def test_verify_password_success(self):
        """
        测试密码验证成功
        """
        password = 'test_password_123'
        hashed = hash_password(password)
        
        assert verify_password(password, hashed) is True
    
    def test_verify_password_failure(self):
        """
        测试密码验证失败
        """
        password = 'test_password_123'
        wrong_password = 'wrong_password'
        hashed = hash_password(password)
        
        assert verify_password(wrong_password, hashed) is False
    
    def test_generate_token(self):
        """
        测试生成令牌
        """
        payload = {'user_id': 1, 'username': 'testuser'}
        token = generate_token(payload)
        
        assert isinstance(token, str)
        assert len(token) > 100  # JWT令牌长度
        assert '.' in token  # JWT格式
    
    def test_verify_token_success(self):
        """
        测试令牌验证成功
        """
        payload = {'user_id': 1, 'username': 'testuser'}
        token = generate_token(payload)
        
        decoded = verify_token(token)
        
        assert decoded['user_id'] == 1
        assert decoded['username'] == 'testuser'
    
    def test_verify_token_failure(self):
        """
        测试令牌验证失败
        """
        invalid_token = 'invalid.token.here'
        
        with pytest.raises(SecurityError):
            verify_token(invalid_token)
    
    def test_sanitize_input(self):
        """
        测试输入清理
        """
        test_cases = [
            ('<script>alert("xss")</script>', 'alert("xss")'),
            ('SELECT * FROM users; DROP TABLE users;', 'SELECT * FROM users; DROP TABLE users;'),
            ('Normal text', 'Normal text'),
            ('<b>Bold text</b>', 'Bold text')
        ]
        
        for input_text, expected in test_cases:
            sanitized = sanitize_input(input_text)
            assert '<script>' not in sanitized
            assert '</script>' not in sanitized
    
    def test_validate_permissions(self):
        """
        测试权限验证
        """
        user_permissions = ['read', 'write', 'delete']
        
        # 测试单个权限
        assert validate_permissions(user_permissions, 'read') is True
        assert validate_permissions(user_permissions, 'admin') is False
        
        # 测试多个权限
        assert validate_permissions(user_permissions, ['read', 'write']) is True
        assert validate_permissions(user_permissions, ['read', 'admin']) is False


class TestCache:
    """
    缓存工具测试
    """
    
    def test_cache_key_generator(self):
        """
        测试缓存键生成
        """
        # 测试函数缓存键
        key1 = cache_key_generator('get_user', user_id=1)
        key2 = cache_key_generator('get_user', user_id=2)
        key3 = cache_key_generator('get_user', user_id=1)
        
        assert key1 != key2  # 不同参数应该生成不同键
        assert key1 == key3  # 相同参数应该生成相同键
        assert 'get_user' in key1
    
    @patch('app.utils.cache.redis_client')
    def test_cache_result(self, mock_redis):
        """
        测试缓存结果
        """
        mock_redis.setex.return_value = True
        
        data = {'user_id': 1, 'username': 'testuser'}
        cache_result('test_key', data, ttl=300)
        
        mock_redis.setex.assert_called_once()
        args = mock_redis.setex.call_args[0]
        assert args[0] == 'test_key'
        assert args[1] == 300  # TTL
    
    @patch('app.utils.cache.redis_client')
    def test_get_cached_result(self, mock_redis):
        """
        测试获取缓存结果
        """
        cached_data = '{"user_id": 1, "username": "testuser"}'
        mock_redis.get.return_value = cached_data
        
        result = get_cached_result('test_key')
        
        assert result['user_id'] == 1
        assert result['username'] == 'testuser'
        mock_redis.get.assert_called_once_with('test_key')
    
    @patch('app.utils.cache.redis_client')
    def test_get_cached_result_miss(self, mock_redis):
        """
        测试缓存未命中
        """
        mock_redis.get.return_value = None
        
        result = get_cached_result('nonexistent_key')
        
        assert result is None
        mock_redis.get.assert_called_once_with('nonexistent_key')
    
    @patch('app.utils.cache.redis_client')
    def test_invalidate_cache(self, mock_redis):
        """
        测试缓存失效
        """
        mock_redis.delete.return_value = 1
        
        result = invalidate_cache('test_key')
        
        assert result is True
        mock_redis.delete.assert_called_once_with('test_key')
    
    @patch('app.utils.cache.redis_client')
    def test_invalidate_cache_pattern(self, mock_redis):
        """
        测试模式缓存失效
        """
        mock_redis.keys.return_value = ['user:1', 'user:2', 'user:3']
        mock_redis.delete.return_value = 3
        
        result = invalidate_cache('user:*')
        
        assert result is True
        mock_redis.keys.assert_called_once_with('user:*')
        mock_redis.delete.assert_called_once_with('user:1', 'user:2', 'user:3')


class TestNotifications:
    """
    通知工具测试
    """
    
    @patch('app.utils.notifications.smtplib.SMTP')
    def test_send_email_notification_success(self, mock_smtp):
        """
        测试发送邮件通知成功
        """
        mock_server = Mock()
        mock_smtp.return_value.__enter__.return_value = mock_server
        
        notification_data = {
            'to': 'user@example.com',
            'subject': '测试邮件',
            'body': '这是一封测试邮件',
            'html': '<p>这是一封测试邮件</p>'
        }
        
        result = send_email_notification(notification_data)
        
        assert result['success'] is True
        mock_server.send_message.assert_called_once()
    
    @patch('app.utils.notifications.smtplib.SMTP')
    def test_send_email_notification_failure(self, mock_smtp):
        """
        测试发送邮件通知失败
        """
        mock_smtp.side_effect = Exception('SMTP连接失败')
        
        notification_data = {
            'to': 'user@example.com',
            'subject': '测试邮件',
            'body': '这是一封测试邮件'
        }
        
        result = send_email_notification(notification_data)
        
        assert result['success'] is False
        assert 'SMTP连接失败' in result['error']
    
    @patch('app.utils.notifications.socketio')
    def test_send_system_notification(self, mock_socketio):
        """
        测试发送系统通知
        """
        notification_data = {
            'user_id': 1,
            'type': 'optimization_completed',
            'title': '优化完成',
            'message': '您的优化任务已完成',
            'data': {'task_id': 123}
        }
        
        result = send_system_notification(notification_data)
        
        assert result['success'] is True
        mock_socketio.emit.assert_called_once()
    
    def test_format_notification_message(self):
        """
        测试格式化通知消息
        """
        template = '您好 {username}，您的{task_type}任务已{status}。'
        data = {
            'username': '张三',
            'task_type': '优化',
            'status': '完成'
        }
        
        formatted = format_notification_message(template, data)
        
        assert formatted == '您好 张三，您的优化任务已完成。'
    
    def test_get_notification_template(self):
        """
        测试获取通知模板
        """
        template = get_notification_template('optimization_completed')
        
        assert template is not None
        assert 'subject' in template
        assert 'body' in template
        assert '{task_name}' in template['body']  # 应该包含模板变量
    
    def test_get_notification_template_not_found(self):
        """
        测试获取不存在的通知模板
        """
        template = get_notification_template('nonexistent_template')
        
        assert template is None


class TestUtilsIntegration:
    """
    工具函数集成测试
    """
    
    def test_file_upload_workflow(self):
        """
        测试文件上传工作流
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # 1. 验证文件类型
            filename = 'test_data.xlsx'
            assert validate_file_type(filename) is True
            
            # 2. 生成唯一文件名
            unique_filename = generate_unique_filename(filename)
            assert unique_filename != filename
            assert unique_filename.endswith('.xlsx')
            
            # 3. 验证文件上传信息
            file_info = {
                'filename': unique_filename,
                'size': 1024,
                'content_type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            }
            validation_result = validate_file_upload(file_info)
            assert validation_result['is_valid'] is True
    
    def test_optimization_calculation_workflow(self):
        """
        测试优化计算工作流
        """
        # 1. 验证优化参数
        params = {
            'algorithm': 'genetic',
            'max_iterations': 1000,
            'population_size': 50,
            'mutation_rate': 0.1,
            'crossover_rate': 0.8
        }
        validation_result = validate_optimization_parameters(params)
        assert validation_result['is_valid'] is True
        
        # 2. 计算钢材重量
        steel_weight = calculate_steel_weight(
            length=6000.0,
            width=200.0,
            thickness=10.0,
            material='Q235'
        )
        assert steel_weight > 0
        
        # 3. 计算切割效率
        cutting_plan = {
            'module_steel_length': 12000.0,
            'cuts': [
                {'length': 6000.0, 'quantity': 1},
                {'length': 5000.0, 'quantity': 1}
            ],
            'kerf_width': 3.0
        }
        efficiency = calculate_cutting_efficiency(cutting_plan)
        assert 0 < efficiency <= 1
        
        # 4. 格式化结果
        result_data = {
            'task_id': 1,
            'status': 'completed',
            'total_efficiency': efficiency,
            'total_waste': 1000.0,
            'cutting_plans': [cutting_plan],
            'execution_time': 120.5
        }
        formatted_result = format_optimization_result(result_data)
        assert 'efficiency_percentage' in formatted_result
        assert 'execution_time_formatted' in formatted_result
    
    @patch('app.utils.cache.redis_client')
    @patch('app.utils.notifications.smtplib.SMTP')
    def test_notification_with_cache_workflow(self, mock_smtp, mock_redis):
        """
        测试带缓存的通知工作流
        """
        # 1. 检查缓存中的用户偏好
        mock_redis.get.return_value = None  # 缓存未命中
        
        user_preferences = get_cached_result('user_preferences:1')
        assert user_preferences is None
        
        # 2. 获取通知模板
        template = get_notification_template('optimization_completed')
        assert template is not None
        
        # 3. 格式化通知消息
        message = format_notification_message(
            template['body'],
            {'username': '张三', 'task_name': '钢材优化任务'}
        )
        assert '张三' in message
        assert '钢材优化任务' in message
        
        # 4. 发送邮件通知
        mock_server = Mock()
        mock_smtp.return_value.__enter__.return_value = mock_server
        
        notification_data = {
            'to': 'user@example.com',
            'subject': template['subject'],
            'body': message
        }
        result = send_email_notification(notification_data)
        assert result['success'] is True
        
        # 5. 缓存发送结果
        cache_result('notification_sent:1', {'sent_at': datetime.now().isoformat()}, ttl=3600)
        mock_redis.setex.assert_called()


class TestUtilsPerformance:
    """
    工具函数性能测试
    """
    
    @pytest.mark.performance
    def test_password_hashing_performance(self):
        """
        测试密码哈希性能
        """
        import time
        
        password = 'test_password_123'
        
        start_time = time.time()
        for _ in range(10):
            hash_password(password)
        end_time = time.time()
        
        avg_time = (end_time - start_time) / 10
        assert avg_time < 1.0  # 平均每次哈希应该小于1秒
    
    @pytest.mark.performance
    def test_steel_weight_calculation_performance(self):
        """
        测试钢材重量计算性能
        """
        import time
        
        start_time = time.time()
        for i in range(1000):
            calculate_steel_weight(
                length=6000.0 + i,
                width=200.0,
                thickness=10.0,
                material='Q235'
            )
        end_time = time.time()
        
        total_time = end_time - start_time
        assert total_time < 1.0  # 1000次计算应该在1秒内完成
    
    @pytest.mark.performance
    def test_file_validation_performance(self):
        """
        测试文件验证性能
        """
        import time
        
        test_files = [f'test_{i}.xlsx' for i in range(100)]
        
        start_time = time.time()
        for filename in test_files:
            validate_file_type(filename)
        end_time = time.time()
        
        total_time = end_time - start_time
        assert total_time < 0.1  # 100次验证应该在0.1秒内完成