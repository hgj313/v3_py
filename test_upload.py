import requests
import os

# 测试文件上传API
url = 'http://localhost:5000/api/upload-design-steels'
file_path = 'test_upload.csv'

if os.path.exists(file_path):
    with open(file_path, 'rb') as f:
        files = {'file': (file_path, f, 'text/csv')}
        try:
            response = requests.post(url, files=files)
            print(f'状态码: {response.status_code}')
            print(f'响应头: {response.headers}')
            print(f'响应内容: {response.text}')
        except Exception as e:
            print(f'请求失败: {e}')
else:
    print(f'文件 {file_path} 不存在')