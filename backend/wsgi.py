#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WSGI入口文件
用于生产环境部署Flask应用
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from app import create_app

# 创建应用实例
application = create_app()

if __name__ == "__main__":
    # 开发环境运行
    application.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    )