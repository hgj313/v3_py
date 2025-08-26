#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Netlify Functions入口 - Flask应用
将Flask应用包装为Netlify Functions
"""

import json
import os
import sys
from pathlib import Path
from urllib.parse import unquote

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
backend_root = project_root / 'backend'
sys.path.insert(0, str(backend_root))

try:
    from app import create_app
except ImportError as e:
    print(f"Import error: {e}")
    # 创建一个简单的错误响应应用
    def create_app():
        from flask import Flask, jsonify
        app = Flask(__name__)
        
        @app.route('/', defaults={'path': ''})
        @app.route('/<path:path>')
        def catch_all(path):
            return jsonify({
                'error': 'Flask应用初始化失败',
                'message': str(e),
                'path': path
            }), 500
        
        return app

# 创建Flask应用实例
app = create_app()


def handler(event, context):
    """
    Netlify Functions处理器
    
    Args:
        event: Netlify事件对象
        context: Netlify上下文对象
    
    Returns:
        dict: HTTP响应对象
    """
    try:
        # 解析请求信息
        http_method = event.get('httpMethod', 'GET')
        path = event.get('path', '/')
        query_string = event.get('queryStringParameters') or {}
        headers = event.get('headers', {})
        body = event.get('body', '')
        
        # 构建WSGI环境
        environ = {
            'REQUEST_METHOD': http_method,
            'PATH_INFO': unquote(path),
            'QUERY_STRING': '&'.join([f'{k}={v}' for k, v in query_string.items()]),
            'CONTENT_TYPE': headers.get('content-type', ''),
            'CONTENT_LENGTH': str(len(body)) if body else '0',
            'SERVER_NAME': headers.get('host', 'localhost'),
            'SERVER_PORT': '443',
            'wsgi.version': (1, 0),
            'wsgi.url_scheme': 'https',
            'wsgi.input': None,
            'wsgi.errors': sys.stderr,
            'wsgi.multithread': False,
            'wsgi.multiprocess': True,
            'wsgi.run_once': False,
        }
        
        # 添加HTTP头部到环境变量
        for key, value in headers.items():
            key = key.upper().replace('-', '_')
            if key not in ('CONTENT_TYPE', 'CONTENT_LENGTH'):
                environ[f'HTTP_{key}'] = value
        
        # 处理请求体
        if body:
            if event.get('isBase64Encoded', False):
                import base64
                body = base64.b64decode(body)
            environ['wsgi.input'] = body
        
        # 使用Flask的测试客户端处理请求
        with app.test_client() as client:
            if http_method == 'GET':
                response = client.get(path, query_string=query_string, headers=headers)
            elif http_method == 'POST':
                response = client.post(path, data=body, headers=headers, query_string=query_string)
            elif http_method == 'PUT':
                response = client.put(path, data=body, headers=headers, query_string=query_string)
            elif http_method == 'DELETE':
                response = client.delete(path, headers=headers, query_string=query_string)
            elif http_method == 'OPTIONS':
                response = client.options(path, headers=headers, query_string=query_string)
            else:
                return {
                    'statusCode': 405,
                    'headers': {'Content-Type': 'application/json'},
                    'body': json.dumps({'error': f'Method {http_method} not allowed'})
                }
            
            # 构建响应
            response_headers = dict(response.headers)
            
            # 确保CORS头部
            response_headers.update({
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type, Authorization',
            })
            
            return {
                'statusCode': response.status_code,
                'headers': response_headers,
                'body': response.get_data(as_text=True)
            }
            
    except Exception as e:
        print(f"Error in handler: {e}")
        import traceback
        traceback.print_exc()
        
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
            },
            'body': json.dumps({
                'error': 'Internal server error',
                'message': str(e),
                'type': type(e).__name__
            })
        }


# 健康检查端点
def health_check(event, context):
    """健康检查函数"""
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
        },
        'body': json.dumps({
            'status': 'ok',
            'message': 'Flask钢材采购优化系统运行正常',
            'version': '3.0.0',
            'python_version': sys.version,
            'environment': os.environ.get('FLASK_ENV', 'production')
        })
    }


if __name__ == '__main__':
    # 本地测试
    test_event = {
        'httpMethod': 'GET',
        'path': '/api/health',
        'queryStringParameters': {},
        'headers': {'host': 'localhost'},
        'body': ''
    }
    
    result = handler(test_event, {})
    print(json.dumps(result, indent=2))