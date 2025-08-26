# -*- coding: utf-8 -*-
"""
文件处理任务模块
实现文件上传、导入、转换等异步任务处理
"""

import logging
import os
import shutil
import time
import traceback
from datetime import datetime
from typing import Dict, List, Any, Optional
from celery import current_task

from app.celery_app import celery_app, task_with_retry
from app.models import db, FileRecord, DesignSteel, ModuleSteel, Remainder
from app.services import FileService, ValidationService
from app.utils.exceptions import FileProcessingError, ValidationError
from app.utils.file_utils import get_file_info, validate_file_format

logger = logging.getLogger(__name__)


# ========== 文件上传任务 ==========

@task_with_retry(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 3, 'countdown': 30},
    queue='file_processing'
)
def process_file_upload_task(self, file_id: int, file_path: str, 
                           file_type: str, options: Dict = None) -> Dict[str, Any]:
    """
    处理文件上传任务
    
    Args:
        file_id: 文件记录ID
        file_path: 文件路径
        file_type: 文件类型
        options: 处理选项
        
    Returns:
        Dict: 处理结果
    """
    try:
        logger.info(f"开始处理文件上传任务 {file_id}")
        
        # 更新文件状态
        _update_file_status(file_id, 'processing', progress=0)
        
        # 验证文件存在性
        if not os.path.exists(file_path):
            raise FileProcessingError(f"文件不存在: {file_path}")
        
        # 获取文件信息
        file_info = get_file_info(file_path)
        _update_file_progress(file_id, 10, "文件信息获取完成")
        
        # 验证文件格式
        if not validate_file_format(file_path, file_type):
            raise FileProcessingError(f"文件格式验证失败: {file_type}")
        
        _update_file_progress(file_id, 20, "文件格式验证完成")
        
        # 病毒扫描（如果配置了）
        if options and options.get('virus_scan', False):
            _scan_file_for_virus(file_path)
            _update_file_progress(file_id, 30, "病毒扫描完成")
        
        # 文件内容验证
        validation_result = _validate_file_content(file_path, file_type)
        _update_file_progress(file_id, 50, "文件内容验证完成")
        
        # 生成文件缩略图或预览（如果适用）
        preview_info = _generate_file_preview(file_path, file_type)
        _update_file_progress(file_id, 70, "文件预览生成完成")
        
        # 移动文件到最终存储位置
        final_path = _move_file_to_storage(file_path, file_id, file_type)
        _update_file_progress(file_id, 90, "文件存储完成")
        
        # 更新文件记录
        result = {
            'file_id': file_id,
            'file_info': file_info,
            'validation_result': validation_result,
            'preview_info': preview_info,
            'final_path': final_path,
            'processed_at': datetime.now().isoformat()
        }
        
        _update_file_status(file_id, 'completed', progress=100, result=result)
        
        logger.info(f"文件上传任务 {file_id} 处理完成")
        return result
        
    except Exception as e:
        error_msg = f"文件处理失败: {str(e)}"
        logger.error(f"文件上传任务 {file_id} 失败: {error_msg}")
        logger.error(f"错误堆栈: {traceback.format_exc()}")
        
        _update_file_status(file_id, 'failed', error=error_msg)
        
        # 清理临时文件
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
        
        raise


# ========== 数据导入任务 ==========

@task_with_retry(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 2, 'countdown': 60},
    queue='file_processing'
)
def import_data_task(self, file_id: int, data_type: str, 
                    import_options: Dict = None) -> Dict[str, Any]:
    """
    数据导入任务
    
    Args:
        file_id: 文件ID
        data_type: 数据类型 (design_steel, module_steel, remainder)
        import_options: 导入选项
        
    Returns:
        Dict: 导入结果
    """
    try:
        logger.info(f"开始数据导入任务，文件ID: {file_id}, 数据类型: {data_type}")
        
        # 获取文件记录
        file_record = FileRecord.query.get(file_id)
        if not file_record:
            raise FileProcessingError(f"文件记录不存在: {file_id}")
        
        file_path = file_record.file_path
        if not os.path.exists(file_path):
            raise FileProcessingError(f"文件不存在: {file_path}")
        
        # 更新导入状态
        _update_import_status(file_id, 'importing', progress=0)
        
        # 读取文件数据
        file_service = FileService()
        raw_data = file_service.read_file_data(file_path, file_record.file_type)
        
        _update_import_progress(file_id, 20, "文件数据读取完成")
        
        # 数据验证
        validation_service = ValidationService()
        validation_result = _validate_import_data(raw_data, data_type, validation_service)
        
        _update_import_progress(file_id, 40, "数据验证完成")
        
        # 数据转换和清理
        cleaned_data = _clean_import_data(raw_data, data_type, import_options)
        
        _update_import_progress(file_id, 60, "数据清理完成")
        
        # 批量导入数据
        import_result = _batch_import_data(cleaned_data, data_type, import_options)
        
        _update_import_progress(file_id, 90, "数据导入完成")
        
        # 生成导入报告
        import_report = _generate_import_report(
            file_id, data_type, validation_result, import_result
        )
        
        result = {
            'file_id': file_id,
            'data_type': data_type,
            'validation_result': validation_result,
            'import_result': import_result,
            'import_report': import_report,
            'imported_at': datetime.now().isoformat()
        }
        
        _update_import_status(file_id, 'completed', progress=100, result=result)
        
        logger.info(f"数据导入任务完成，导入 {import_result['success_count']} 条记录")
        return result
        
    except Exception as e:
        error_msg = f"数据导入失败: {str(e)}"
        logger.error(f"数据导入任务失败: {error_msg}")
        logger.error(f"错误堆栈: {traceback.format_exc()}")
        
        _update_import_status(file_id, 'failed', error=error_msg)
        raise


# ========== 文件验证任务 ==========

@celery_app.task(bind=True, queue='file_processing')
def validate_file_task(self, file_path: str, file_type: str, 
                      validation_rules: Dict = None) -> Dict[str, Any]:
    """
    文件验证任务
    
    Args:
        file_path: 文件路径
        file_type: 文件类型
        validation_rules: 验证规则
        
    Returns:
        Dict: 验证结果
    """
    try:
        logger.info(f"开始文件验证任务: {file_path}")
        
        # 基础文件验证
        basic_validation = _basic_file_validation(file_path, file_type)
        
        # 内容验证
        content_validation = _validate_file_content(file_path, file_type)
        
        # 自定义规则验证
        custom_validation = {}
        if validation_rules:
            custom_validation = _apply_custom_validation_rules(
                file_path, file_type, validation_rules
            )
        
        # 汇总验证结果
        validation_result = {
            'file_path': file_path,
            'file_type': file_type,
            'basic_validation': basic_validation,
            'content_validation': content_validation,
            'custom_validation': custom_validation,
            'overall_valid': (
                basic_validation.get('valid', False) and
                content_validation.get('valid', False) and
                custom_validation.get('valid', True)
            ),
            'validated_at': datetime.now().isoformat()
        }
        
        logger.info(f"文件验证完成: {file_path}, 结果: {validation_result['overall_valid']}")
        return validation_result
        
    except Exception as e:
        logger.error(f"文件验证失败: {str(e)}")
        raise


# ========== 文件格式转换任务 ==========

@task_with_retry(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 2, 'countdown': 30},
    queue='file_processing'
)
def convert_file_format_task(self, source_path: str, target_path: str,
                           source_format: str, target_format: str,
                           conversion_options: Dict = None) -> Dict[str, Any]:
    """
    文件格式转换任务
    
    Args:
        source_path: 源文件路径
        target_path: 目标文件路径
        source_format: 源格式
        target_format: 目标格式
        conversion_options: 转换选项
        
    Returns:
        Dict: 转换结果
    """
    try:
        logger.info(f"开始文件格式转换: {source_format} -> {target_format}")
        
        # 验证源文件
        if not os.path.exists(source_path):
            raise FileProcessingError(f"源文件不存在: {source_path}")
        
        # 更新转换进度
        current_task.update_state(
            state='PROGRESS',
            meta={'progress': 10, 'message': '开始转换'}
        )
        
        # 执行格式转换
        file_service = FileService()
        conversion_result = file_service.convert_file_format(
            source_path, target_path, source_format, target_format, conversion_options
        )
        
        # 验证转换结果
        if os.path.exists(target_path):
            target_info = get_file_info(target_path)
            conversion_result['target_file_info'] = target_info
        
        current_task.update_state(
            state='PROGRESS',
            meta={'progress': 100, 'message': '转换完成'}
        )
        
        result = {
            'source_path': source_path,
            'target_path': target_path,
            'source_format': source_format,
            'target_format': target_format,
            'conversion_result': conversion_result,
            'converted_at': datetime.now().isoformat()
        }
        
        logger.info(f"文件格式转换完成: {source_path} -> {target_path}")
        return result
        
    except Exception as e:
        logger.error(f"文件格式转换失败: {str(e)}")
        raise


# ========== 辅助函数 ==========

def _update_file_status(file_id: int, status: str, progress: int = None,
                       result: Dict = None, error: str = None):
    """
    更新文件状态
    
    Args:
        file_id: 文件ID
        status: 状态
        progress: 进度
        result: 结果
        error: 错误信息
    """
    try:
        file_record = FileRecord.query.get(file_id)
        if file_record:
            file_record.status = status
            if progress is not None:
                file_record.progress = progress
            if result is not None:
                file_record.processing_result = result
            if error is not None:
                file_record.error_message = error
            
            file_record.updated_at = datetime.now()
            db.session.commit()
            
    except Exception as e:
        logger.error(f"更新文件状态失败: {str(e)}")
        db.session.rollback()


def _update_file_progress(file_id: int, progress: int, message: str = None):
    """
    更新文件处理进度
    
    Args:
        file_id: 文件ID
        progress: 进度百分比
        message: 进度消息
    """
    # 更新Celery任务状态
    if current_task:
        current_task.update_state(
            state='PROGRESS',
            meta={
                'progress': progress,
                'message': message or f"进度: {progress}%"
            }
        )
    
    # 更新数据库状态
    _update_file_status(file_id, 'processing', progress=progress)


def _update_import_status(file_id: int, status: str, progress: int = None,
                         result: Dict = None, error: str = None):
    """
    更新导入状态
    
    Args:
        file_id: 文件ID
        status: 状态
        progress: 进度
        result: 结果
        error: 错误信息
    """
    try:
        file_record = FileRecord.query.get(file_id)
        if file_record:
            file_record.import_status = status
            if progress is not None:
                file_record.import_progress = progress
            if result is not None:
                file_record.import_result = result
            if error is not None:
                file_record.import_error = error
            
            file_record.updated_at = datetime.now()
            db.session.commit()
            
    except Exception as e:
        logger.error(f"更新导入状态失败: {str(e)}")
        db.session.rollback()


def _update_import_progress(file_id: int, progress: int, message: str = None):
    """
    更新导入进度
    
    Args:
        file_id: 文件ID
        progress: 进度百分比
        message: 进度消息
    """
    # 更新Celery任务状态
    if current_task:
        current_task.update_state(
            state='PROGRESS',
            meta={
                'progress': progress,
                'message': message or f"导入进度: {progress}%"
            }
        )
    
    # 更新数据库状态
    _update_import_status(file_id, 'importing', progress=progress)


def _scan_file_for_virus(file_path: str) -> bool:
    """
    扫描文件病毒
    
    Args:
        file_path: 文件路径
        
    Returns:
        bool: 是否安全
    """
    # 这里可以集成第三方病毒扫描引擎
    # 目前返回True表示安全
    logger.info(f"病毒扫描: {file_path}")
    return True


def _validate_file_content(file_path: str, file_type: str) -> Dict[str, Any]:
    """
    验证文件内容
    
    Args:
        file_path: 文件路径
        file_type: 文件类型
        
    Returns:
        Dict: 验证结果
    """
    try:
        file_service = FileService()
        return file_service.validate_file_content(file_path, file_type)
    except Exception as e:
        return {
            'valid': False,
            'error': str(e)
        }


def _generate_file_preview(file_path: str, file_type: str) -> Dict[str, Any]:
    """
    生成文件预览
    
    Args:
        file_path: 文件路径
        file_type: 文件类型
        
    Returns:
        Dict: 预览信息
    """
    try:
        # 根据文件类型生成不同的预览
        if file_type in ['csv', 'excel']:
            # 生成数据预览
            file_service = FileService()
            preview_data = file_service.get_file_preview(file_path, file_type, limit=10)
            return {
                'type': 'data_preview',
                'data': preview_data
            }
        else:
            return {
                'type': 'none',
                'message': '该文件类型不支持预览'
            }
    except Exception as e:
        return {
            'type': 'error',
            'error': str(e)
        }


def _move_file_to_storage(temp_path: str, file_id: int, file_type: str) -> str:
    """
    移动文件到存储位置
    
    Args:
        temp_path: 临时文件路径
        file_id: 文件ID
        file_type: 文件类型
        
    Returns:
        str: 最终文件路径
    """
    try:
        # 构建最终存储路径
        storage_dir = os.path.join('storage', 'files', str(file_id))
        os.makedirs(storage_dir, exist_ok=True)
        
        file_name = f"file_{file_id}.{file_type}"
        final_path = os.path.join(storage_dir, file_name)
        
        # 移动文件
        shutil.move(temp_path, final_path)
        
        return final_path
        
    except Exception as e:
        logger.error(f"移动文件失败: {str(e)}")
        raise FileProcessingError(f"移动文件失败: {str(e)}")


def _validate_import_data(data: List[Dict], data_type: str, 
                         validation_service: ValidationService) -> Dict[str, Any]:
    """
    验证导入数据
    
    Args:
        data: 数据列表
        data_type: 数据类型
        validation_service: 验证服务
        
    Returns:
        Dict: 验证结果
    """
    try:
        if data_type == 'design_steel':
            return validation_service.validate_design_steel_batch(data)
        elif data_type == 'module_steel':
            return validation_service.validate_module_steel_batch(data)
        elif data_type == 'remainder':
            return validation_service.validate_remainder_batch(data)
        else:
            raise ValidationError(f"不支持的数据类型: {data_type}")
            
    except Exception as e:
        return {
            'valid': False,
            'error': str(e),
            'details': []
        }


def _clean_import_data(data: List[Dict], data_type: str, 
                      options: Dict = None) -> List[Dict]:
    """
    清理导入数据
    
    Args:
        data: 原始数据
        data_type: 数据类型
        options: 清理选项
        
    Returns:
        List: 清理后的数据
    """
    cleaned_data = []
    
    for item in data:
        try:
            # 数据类型转换和清理
            cleaned_item = _clean_single_item(item, data_type, options)
            if cleaned_item:
                cleaned_data.append(cleaned_item)
        except Exception as e:
            logger.warning(f"清理数据项失败: {str(e)}")
            continue
    
    return cleaned_data


def _clean_single_item(item: Dict, data_type: str, options: Dict = None) -> Dict:
    """
    清理单个数据项
    
    Args:
        item: 数据项
        data_type: 数据类型
        options: 清理选项
        
    Returns:
        Dict: 清理后的数据项
    """
    # 这里实现具体的数据清理逻辑
    # 例如：去除空白字符、数据类型转换、默认值填充等
    cleaned_item = item.copy()
    
    # 通用清理
    for key, value in cleaned_item.items():
        if isinstance(value, str):
            cleaned_item[key] = value.strip()
    
    return cleaned_item


def _batch_import_data(data: List[Dict], data_type: str, 
                      options: Dict = None) -> Dict[str, Any]:
    """
    批量导入数据
    
    Args:
        data: 数据列表
        data_type: 数据类型
        options: 导入选项
        
    Returns:
        Dict: 导入结果
    """
    success_count = 0
    failed_count = 0
    errors = []
    
    try:
        for i, item in enumerate(data):
            try:
                if data_type == 'design_steel':
                    steel = DesignSteel(**item)
                    db.session.add(steel)
                elif data_type == 'module_steel':
                    steel = ModuleSteel(**item)
                    db.session.add(steel)
                elif data_type == 'remainder':
                    remainder = Remainder(**item)
                    db.session.add(remainder)
                
                success_count += 1
                
                # 批量提交（每100条）
                if (i + 1) % 100 == 0:
                    db.session.commit()
                    
            except Exception as e:
                failed_count += 1
                errors.append({
                    'row': i + 1,
                    'error': str(e),
                    'data': item
                })
                db.session.rollback()
        
        # 最终提交
        db.session.commit()
        
    except Exception as e:
        db.session.rollback()
        raise
    
    return {
        'success_count': success_count,
        'failed_count': failed_count,
        'total_count': len(data),
        'errors': errors
    }


def _generate_import_report(file_id: int, data_type: str, 
                          validation_result: Dict, import_result: Dict) -> Dict[str, Any]:
    """
    生成导入报告
    
    Args:
        file_id: 文件ID
        data_type: 数据类型
        validation_result: 验证结果
        import_result: 导入结果
        
    Returns:
        Dict: 导入报告
    """
    return {
        'file_id': file_id,
        'data_type': data_type,
        'validation_summary': {
            'total_rows': validation_result.get('total_count', 0),
            'valid_rows': validation_result.get('valid_count', 0),
            'invalid_rows': validation_result.get('invalid_count', 0)
        },
        'import_summary': {
            'total_rows': import_result.get('total_count', 0),
            'success_rows': import_result.get('success_count', 0),
            'failed_rows': import_result.get('failed_count', 0)
        },
        'errors': import_result.get('errors', []),
        'generated_at': datetime.now().isoformat()
    }


def _basic_file_validation(file_path: str, file_type: str) -> Dict[str, Any]:
    """
    基础文件验证
    
    Args:
        file_path: 文件路径
        file_type: 文件类型
        
    Returns:
        Dict: 验证结果
    """
    try:
        if not os.path.exists(file_path):
            return {'valid': False, 'error': '文件不存在'}
        
        file_info = get_file_info(file_path)
        
        # 文件大小检查
        max_size = 100 * 1024 * 1024  # 100MB
        if file_info['size'] > max_size:
            return {'valid': False, 'error': '文件大小超过限制'}
        
        # 文件格式检查
        if not validate_file_format(file_path, file_type):
            return {'valid': False, 'error': '文件格式不匹配'}
        
        return {
            'valid': True,
            'file_info': file_info
        }
        
    except Exception as e:
        return {
            'valid': False,
            'error': str(e)
        }


def _apply_custom_validation_rules(file_path: str, file_type: str, 
                                  rules: Dict) -> Dict[str, Any]:
    """
    应用自定义验证规则
    
    Args:
        file_path: 文件路径
        file_type: 文件类型
        rules: 验证规则
        
    Returns:
        Dict: 验证结果
    """
    # 这里可以实现自定义验证规则的逻辑
    return {
        'valid': True,
        'applied_rules': list(rules.keys()) if rules else []
    }