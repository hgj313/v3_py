# -*- coding: utf-8 -*-
"""
导出任务模块
实现数据导出、报告生成等异步任务处理
"""

import logging
import os
import json
import csv
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from celery import current_task

from app.celery_app import celery_app, task_with_retry
from app.models import db, ExportRecord, OptimizationTask, DesignSteel, ModuleSteel, Remainder
from app.services import ExportService, ReportService
from app.utils.exceptions import ExportError
from app.utils.file_utils import ensure_directory, get_file_info

logger = logging.getLogger(__name__)


# ========== 优化报告导出任务 ==========

@task_with_retry(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 3, 'countdown': 30},
    queue='export'
)
def export_optimization_report_task(self, export_id: int, task_ids: List[int],
                                   export_format: str, options: Dict = None) -> Dict[str, Any]:
    """
    导出优化报告任务
    
    Args:
        export_id: 导出记录ID
        task_ids: 优化任务ID列表
        export_format: 导出格式 (pdf, excel, csv, json)
        options: 导出选项
        
    Returns:
        Dict: 导出结果
    """
    try:
        logger.info(f"开始导出优化报告，导出ID: {export_id}")
        
        # 更新导出状态
        _update_export_status(export_id, 'exporting', progress=0)
        
        # 获取优化任务数据
        tasks_data = _get_optimization_tasks_data(task_ids)
        _update_export_progress(export_id, 20, "优化任务数据获取完成")
        
        # 生成报告数据
        report_service = ReportService()
        report_data = report_service.generate_optimization_report(tasks_data, options)
        _update_export_progress(export_id, 50, "报告数据生成完成")
        
        # 导出文件
        export_service = ExportService()
        export_result = export_service.export_optimization_report(
            report_data, export_format, export_id, options
        )
        _update_export_progress(export_id, 80, "文件导出完成")
        
        # 生成文件信息
        file_info = get_file_info(export_result['file_path'])
        
        result = {
            'export_id': export_id,
            'task_ids': task_ids,
            'export_format': export_format,
            'file_path': export_result['file_path'],
            'file_info': file_info,
            'report_summary': report_data.get('summary', {}),
            'exported_at': datetime.now().isoformat()
        }
        
        _update_export_status(export_id, 'completed', progress=100, result=result)
        
        logger.info(f"优化报告导出完成: {export_result['file_path']}")
        return result
        
    except Exception as e:
        error_msg = f"优化报告导出失败: {str(e)}"
        logger.error(f"导出任务 {export_id} 失败: {error_msg}")
        logger.error(f"错误堆栈: {traceback.format_exc()}")
        
        _update_export_status(export_id, 'failed', error=error_msg)
        raise


# ========== 库存报告导出任务 ==========

@task_with_retry(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 3, 'countdown': 30},
    queue='export'
)
def export_inventory_report_task(self, export_id: int, report_type: str,
                                export_format: str, filters: Dict = None,
                                options: Dict = None) -> Dict[str, Any]:
    """
    导出库存报告任务
    
    Args:
        export_id: 导出记录ID
        report_type: 报告类型 (steel, remainder, summary)
        export_format: 导出格式
        filters: 过滤条件
        options: 导出选项
        
    Returns:
        Dict: 导出结果
    """
    try:
        logger.info(f"开始导出库存报告，类型: {report_type}")
        
        # 更新导出状态
        _update_export_status(export_id, 'exporting', progress=0)
        
        # 获取库存数据
        inventory_data = _get_inventory_data(report_type, filters)
        _update_export_progress(export_id, 30, "库存数据获取完成")
        
        # 生成报告数据
        report_service = ReportService()
        report_data = report_service.generate_inventory_report(
            inventory_data, report_type, options
        )
        _update_export_progress(export_id, 60, "报告数据生成完成")
        
        # 导出文件
        export_service = ExportService()
        export_result = export_service.export_inventory_report(
            report_data, export_format, export_id, options
        )
        _update_export_progress(export_id, 90, "文件导出完成")
        
        # 生成文件信息
        file_info = get_file_info(export_result['file_path'])
        
        result = {
            'export_id': export_id,
            'report_type': report_type,
            'export_format': export_format,
            'file_path': export_result['file_path'],
            'file_info': file_info,
            'data_summary': {
                'total_records': len(inventory_data),
                'report_generated_at': datetime.now().isoformat()
            },
            'exported_at': datetime.now().isoformat()
        }
        
        _update_export_status(export_id, 'completed', progress=100, result=result)
        
        logger.info(f"库存报告导出完成: {export_result['file_path']}")
        return result
        
    except Exception as e:
        error_msg = f"库存报告导出失败: {str(e)}"
        logger.error(f"导出任务 {export_id} 失败: {error_msg}")
        logger.error(f"错误堆栈: {traceback.format_exc()}")
        
        _update_export_status(export_id, 'failed', error=error_msg)
        raise


# ========== 统计报告导出任务 ==========

@task_with_retry(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 3, 'countdown': 30},
    queue='export'
)
def export_statistical_report_task(self, export_id: int, report_type: str,
                                  date_range: Dict, export_format: str,
                                  options: Dict = None) -> Dict[str, Any]:
    """
    导出统计报告任务
    
    Args:
        export_id: 导出记录ID
        report_type: 报告类型 (usage, efficiency, trend)
        date_range: 日期范围
        export_format: 导出格式
        options: 导出选项
        
    Returns:
        Dict: 导出结果
    """
    try:
        logger.info(f"开始导出统计报告，类型: {report_type}")
        
        # 更新导出状态
        _update_export_status(export_id, 'exporting', progress=0)
        
        # 获取统计数据
        statistical_data = _get_statistical_data(report_type, date_range)
        _update_export_progress(export_id, 40, "统计数据获取完成")
        
        # 生成报告数据
        report_service = ReportService()
        report_data = report_service.generate_statistical_report(
            statistical_data, report_type, date_range, options
        )
        _update_export_progress(export_id, 70, "报告数据生成完成")
        
        # 导出文件
        export_service = ExportService()
        export_result = export_service.export_statistical_report(
            report_data, export_format, export_id, options
        )
        _update_export_progress(export_id, 95, "文件导出完成")
        
        # 生成文件信息
        file_info = get_file_info(export_result['file_path'])
        
        result = {
            'export_id': export_id,
            'report_type': report_type,
            'date_range': date_range,
            'export_format': export_format,
            'file_path': export_result['file_path'],
            'file_info': file_info,
            'statistics_summary': report_data.get('summary', {}),
            'exported_at': datetime.now().isoformat()
        }
        
        _update_export_status(export_id, 'completed', progress=100, result=result)
        
        logger.info(f"统计报告导出完成: {export_result['file_path']}")
        return result
        
    except Exception as e:
        error_msg = f"统计报告导出失败: {str(e)}"
        logger.error(f"导出任务 {export_id} 失败: {error_msg}")
        logger.error(f"错误堆栈: {traceback.format_exc()}")
        
        _update_export_status(export_id, 'failed', error=error_msg)
        raise


# ========== 批量导出任务 ==========

@task_with_retry(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 2, 'countdown': 60},
    queue='export'
)
def batch_export_task(self, export_requests: List[Dict]) -> Dict[str, Any]:
    """
    批量导出任务
    
    Args:
        export_requests: 导出请求列表
        
    Returns:
        Dict: 批量导出结果
    """
    try:
        logger.info(f"开始批量导出，共 {len(export_requests)} 个任务")
        
        results = []
        success_count = 0
        failed_count = 0
        
        for i, request in enumerate(export_requests):
            try:
                # 更新批量导出进度
                progress = int((i / len(export_requests)) * 100)
                current_task.update_state(
                    state='PROGRESS',
                    meta={
                        'progress': progress,
                        'message': f"处理第 {i+1}/{len(export_requests)} 个导出任务"
                    }
                )
                
                # 执行单个导出任务
                export_result = _execute_single_export(request)
                results.append({
                    'request': request,
                    'result': export_result,
                    'status': 'success'
                })
                success_count += 1
                
            except Exception as e:
                logger.error(f"批量导出中的单个任务失败: {str(e)}")
                results.append({
                    'request': request,
                    'error': str(e),
                    'status': 'failed'
                })
                failed_count += 1
        
        # 生成批量导出报告
        batch_result = {
            'total_count': len(export_requests),
            'success_count': success_count,
            'failed_count': failed_count,
            'results': results,
            'completed_at': datetime.now().isoformat()
        }
        
        logger.info(f"批量导出完成，成功: {success_count}, 失败: {failed_count}")
        return batch_result
        
    except Exception as e:
        logger.error(f"批量导出任务失败: {str(e)}")
        raise


# ========== 数据导出任务 ==========

@celery_app.task(bind=True, queue='export')
def export_data_task(self, data_type: str, filters: Dict = None,
                    export_format: str = 'csv', options: Dict = None) -> Dict[str, Any]:
    """
    数据导出任务
    
    Args:
        data_type: 数据类型 (design_steel, module_steel, remainder)
        filters: 过滤条件
        export_format: 导出格式
        options: 导出选项
        
    Returns:
        Dict: 导出结果
    """
    try:
        logger.info(f"开始导出数据，类型: {data_type}")
        
        # 获取数据
        data = _get_export_data(data_type, filters)
        
        # 更新进度
        current_task.update_state(
            state='PROGRESS',
            meta={'progress': 50, 'message': '数据获取完成'}
        )
        
        # 导出数据
        export_service = ExportService()
        export_result = export_service.export_data(
            data, data_type, export_format, options
        )
        
        # 更新进度
        current_task.update_state(
            state='PROGRESS',
            meta={'progress': 100, 'message': '导出完成'}
        )
        
        result = {
            'data_type': data_type,
            'export_format': export_format,
            'file_path': export_result['file_path'],
            'record_count': len(data),
            'exported_at': datetime.now().isoformat()
        }
        
        logger.info(f"数据导出完成: {export_result['file_path']}")
        return result
        
    except Exception as e:
        logger.error(f"数据导出失败: {str(e)}")
        raise


# ========== 辅助函数 ==========

def _update_export_status(export_id: int, status: str, progress: int = None,
                         result: Dict = None, error: str = None):
    """
    更新导出状态
    
    Args:
        export_id: 导出ID
        status: 状态
        progress: 进度
        result: 结果
        error: 错误信息
    """
    try:
        export_record = ExportRecord.query.get(export_id)
        if export_record:
            export_record.status = status
            if progress is not None:
                export_record.progress = progress
            if result is not None:
                export_record.export_result = result
            if error is not None:
                export_record.error_message = error
            
            export_record.updated_at = datetime.now()
            db.session.commit()
            
    except Exception as e:
        logger.error(f"更新导出状态失败: {str(e)}")
        db.session.rollback()


def _update_export_progress(export_id: int, progress: int, message: str = None):
    """
    更新导出进度
    
    Args:
        export_id: 导出ID
        progress: 进度百分比
        message: 进度消息
    """
    # 更新Celery任务状态
    if current_task:
        current_task.update_state(
            state='PROGRESS',
            meta={
                'progress': progress,
                'message': message or f"导出进度: {progress}%"
            }
        )
    
    # 更新数据库状态
    _update_export_status(export_id, 'exporting', progress=progress)


def _get_optimization_tasks_data(task_ids: List[int]) -> List[Dict]:
    """
    获取优化任务数据
    
    Args:
        task_ids: 任务ID列表
        
    Returns:
        List: 任务数据列表
    """
    try:
        tasks = OptimizationTask.query.filter(
            OptimizationTask.id.in_(task_ids)
        ).all()
        
        tasks_data = []
        for task in tasks:
            task_data = {
                'id': task.id,
                'name': task.name,
                'status': task.status,
                'algorithm': task.algorithm,
                'design_steels': [steel.to_dict() for steel in task.design_steels],
                'module_steels': [steel.to_dict() for steel in task.module_steels],
                'constraints': task.constraints,
                'result': task.result,
                'created_at': task.created_at.isoformat() if task.created_at else None,
                'completed_at': task.completed_at.isoformat() if task.completed_at else None
            }
            tasks_data.append(task_data)
        
        return tasks_data
        
    except Exception as e:
        logger.error(f"获取优化任务数据失败: {str(e)}")
        raise ExportError(f"获取优化任务数据失败: {str(e)}")


def _get_inventory_data(report_type: str, filters: Dict = None) -> List[Dict]:
    """
    获取库存数据
    
    Args:
        report_type: 报告类型
        filters: 过滤条件
        
    Returns:
        List: 库存数据列表
    """
    try:
        data = []
        
        if report_type in ['steel', 'summary']:
            # 获取钢材数据
            design_steels = DesignSteel.query
            module_steels = ModuleSteel.query
            
            if filters:
                # 应用过滤条件
                if 'status' in filters:
                    design_steels = design_steels.filter(
                        DesignSteel.status == filters['status']
                    )
                    module_steels = module_steels.filter(
                        ModuleSteel.status == filters['status']
                    )
            
            data.extend([steel.to_dict() for steel in design_steels.all()])
            data.extend([steel.to_dict() for steel in module_steels.all()])
        
        if report_type in ['remainder', 'summary']:
            # 获取余料数据
            remainders = Remainder.query
            
            if filters:
                # 应用过滤条件
                if 'status' in filters:
                    remainders = remainders.filter(
                        Remainder.status == filters['status']
                    )
            
            data.extend([remainder.to_dict() for remainder in remainders.all()])
        
        return data
        
    except Exception as e:
        logger.error(f"获取库存数据失败: {str(e)}")
        raise ExportError(f"获取库存数据失败: {str(e)}")


def _get_statistical_data(report_type: str, date_range: Dict) -> Dict[str, Any]:
    """
    获取统计数据
    
    Args:
        report_type: 报告类型
        date_range: 日期范围
        
    Returns:
        Dict: 统计数据
    """
    try:
        start_date = datetime.fromisoformat(date_range['start_date'])
        end_date = datetime.fromisoformat(date_range['end_date'])
        
        statistical_data = {
            'date_range': date_range,
            'report_type': report_type
        }
        
        if report_type == 'usage':
            # 使用率统计
            statistical_data['usage_stats'] = _calculate_usage_statistics(
                start_date, end_date
            )
        elif report_type == 'efficiency':
            # 效率统计
            statistical_data['efficiency_stats'] = _calculate_efficiency_statistics(
                start_date, end_date
            )
        elif report_type == 'trend':
            # 趋势统计
            statistical_data['trend_stats'] = _calculate_trend_statistics(
                start_date, end_date
            )
        
        return statistical_data
        
    except Exception as e:
        logger.error(f"获取统计数据失败: {str(e)}")
        raise ExportError(f"获取统计数据失败: {str(e)}")


def _calculate_usage_statistics(start_date: datetime, end_date: datetime) -> Dict:
    """
    计算使用率统计
    
    Args:
        start_date: 开始日期
        end_date: 结束日期
        
    Returns:
        Dict: 使用率统计数据
    """
    # 这里实现具体的使用率统计逻辑
    return {
        'total_steel_count': 0,
        'used_steel_count': 0,
        'usage_rate': 0.0,
        'period': f"{start_date.date()} - {end_date.date()}"
    }


def _calculate_efficiency_statistics(start_date: datetime, end_date: datetime) -> Dict:
    """
    计算效率统计
    
    Args:
        start_date: 开始日期
        end_date: 结束日期
        
    Returns:
        Dict: 效率统计数据
    """
    # 这里实现具体的效率统计逻辑
    return {
        'optimization_count': 0,
        'average_efficiency': 0.0,
        'best_efficiency': 0.0,
        'worst_efficiency': 0.0,
        'period': f"{start_date.date()} - {end_date.date()}"
    }


def _calculate_trend_statistics(start_date: datetime, end_date: datetime) -> Dict:
    """
    计算趋势统计
    
    Args:
        start_date: 开始日期
        end_date: 结束日期
        
    Returns:
        Dict: 趋势统计数据
    """
    # 这里实现具体的趋势统计逻辑
    return {
        'daily_usage': [],
        'weekly_trend': [],
        'monthly_summary': {},
        'period': f"{start_date.date()} - {end_date.date()}"
    }


def _execute_single_export(request: Dict) -> Dict[str, Any]:
    """
    执行单个导出任务
    
    Args:
        request: 导出请求
        
    Returns:
        Dict: 导出结果
    """
    export_type = request.get('type')
    
    if export_type == 'optimization':
        return export_optimization_report_task.apply(
            args=[
                request['export_id'],
                request['task_ids'],
                request['format'],
                request.get('options')
            ]
        ).get()
    elif export_type == 'inventory':
        return export_inventory_report_task.apply(
            args=[
                request['export_id'],
                request['report_type'],
                request['format'],
                request.get('filters'),
                request.get('options')
            ]
        ).get()
    elif export_type == 'statistical':
        return export_statistical_report_task.apply(
            args=[
                request['export_id'],
                request['report_type'],
                request['date_range'],
                request['format'],
                request.get('options')
            ]
        ).get()
    else:
        raise ExportError(f"不支持的导出类型: {export_type}")


def _get_export_data(data_type: str, filters: Dict = None) -> List[Dict]:
    """
    获取导出数据
    
    Args:
        data_type: 数据类型
        filters: 过滤条件
        
    Returns:
        List: 数据列表
    """
    try:
        if data_type == 'design_steel':
            query = DesignSteel.query
            if filters:
                # 应用过滤条件
                if 'status' in filters:
                    query = query.filter(DesignSteel.status == filters['status'])
            return [steel.to_dict() for steel in query.all()]
            
        elif data_type == 'module_steel':
            query = ModuleSteel.query
            if filters:
                # 应用过滤条件
                if 'status' in filters:
                    query = query.filter(ModuleSteel.status == filters['status'])
            return [steel.to_dict() for steel in query.all()]
            
        elif data_type == 'remainder':
            query = Remainder.query
            if filters:
                # 应用过滤条件
                if 'status' in filters:
                    query = query.filter(Remainder.status == filters['status'])
            return [remainder.to_dict() for remainder in query.all()]
            
        else:
            raise ExportError(f"不支持的数据类型: {data_type}")
            
    except Exception as e:
        logger.error(f"获取导出数据失败: {str(e)}")
        raise ExportError(f"获取导出数据失败: {str(e)}")