#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
部署脚本 - Flask钢材采购优化系统
自动化部署到各种平台
"""

import os
import sys
import subprocess
import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional


class DeploymentManager:
    """部署管理器"""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.config = self._load_config()
    
    def _load_config(self) -> Dict:
        """加载部署配置"""
        config_file = self.project_root / 'deploy.json'
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            'app_name': '钢材采购优化系统',
            'version': '3.0.0',
            'python_version': '3.11',
            'platforms': {
                'netlify': {
                    'enabled': True,
                    'site_id': None,
                    'build_command': 'pip install -r requirements.txt',
                    'functions_dir': 'netlify/functions'
                },
                'heroku': {
                    'enabled': False,
                    'app_name': None,
                    'region': 'us'
                },
                'docker': {
                    'enabled': True,
                    'image_name': 'steel-optimizer',
                    'tag': 'latest'
                }
            }
        }
    
    def run_command(self, command: List[str], cwd: Optional[Path] = None) -> bool:
        """执行命令"""
        try:
            print(f"执行命令: {' '.join(command)}")
            result = subprocess.run(
                command,
                cwd=cwd or self.project_root,
                check=True,
                capture_output=True,
                text=True
            )
            print(result.stdout)
            return True
        except subprocess.CalledProcessError as e:
            print(f"命令执行失败: {e}")
            print(f"错误输出: {e.stderr}")
            return False
    
    def check_dependencies(self) -> bool:
        """检查部署依赖"""
        print("检查部署依赖...")
        
        # 检查Python版本
        python_version = sys.version_info
        if python_version.major != 3 or python_version.minor < 11:
            print(f"警告: 推荐使用Python 3.11+，当前版本: {python_version.major}.{python_version.minor}")
        
        # 检查必要文件
        required_files = [
            'requirements.txt',
            'wsgi.py',
            'app/__init__.py'
        ]
        
        for file_path in required_files:
            if not (self.project_root / file_path).exists():
                print(f"错误: 缺少必要文件 {file_path}")
                return False
        
        print("依赖检查通过")
        return True
    
    def install_dependencies(self) -> bool:
        """安装依赖"""
        print("安装Python依赖...")
        return self.run_command([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])
    
    def run_tests(self) -> bool:
        """运行测试"""
        print("运行测试...")
        if (self.project_root / 'pytest.ini').exists():
            return self.run_command([sys.executable, '-m', 'pytest', '-v'])
        else:
            print("跳过测试 (未找到pytest.ini)")
            return True
    
    def build_docker_image(self) -> bool:
        """构建Docker镜像"""
        print("构建Docker镜像...")
        docker_config = self.config['platforms']['docker']
        image_name = docker_config['image_name']
        tag = docker_config['tag']
        
        return self.run_command([
            'docker', 'build',
            '-t', f"{image_name}:{tag}",
            '.'
        ])
    
    def deploy_to_netlify(self) -> bool:
        """部署到Netlify"""
        print("部署到Netlify...")
        
        # 检查Netlify CLI
        try:
            subprocess.run(['netlify', '--version'], check=True, capture_output=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("错误: 未安装Netlify CLI")
            print("请运行: npm install -g netlify-cli")
            return False
        
        # 部署
        netlify_config = self.config['platforms']['netlify']
        if netlify_config.get('site_id'):
            return self.run_command([
                'netlify', 'deploy',
                '--prod',
                '--site', netlify_config['site_id']
            ])
        else:
            return self.run_command(['netlify', 'deploy', '--prod'])
    
    def deploy_to_heroku(self) -> bool:
        """部署到Heroku"""
        print("部署到Heroku...")
        
        # 检查Heroku CLI
        try:
            subprocess.run(['heroku', '--version'], check=True, capture_output=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("错误: 未安装Heroku CLI")
            return False
        
        heroku_config = self.config['platforms']['heroku']
        app_name = heroku_config.get('app_name')
        
        if not app_name:
            print("错误: 未配置Heroku应用名称")
            return False
        
        # 部署
        commands = [
            ['git', 'add', '.'],
            ['git', 'commit', '-m', f"Deploy {self.config['version']}"],
            ['git', 'push', 'heroku', 'main']
        ]
        
        for command in commands:
            if not self.run_command(command):
                return False
        
        return True
    
    def deploy(self, platform: str = 'all', skip_tests: bool = False) -> bool:
        """执行部署"""
        print(f"开始部署 {self.config['app_name']} v{self.config['version']}")
        
        # 检查依赖
        if not self.check_dependencies():
            return False
        
        # 安装依赖
        if not self.install_dependencies():
            return False
        
        # 运行测试
        if not skip_tests and not self.run_tests():
            print("测试失败，部署中止")
            return False
        
        # 部署到指定平台
        platforms = self.config['platforms']
        success = True
        
        if platform == 'all':
            # 部署到所有启用的平台
            if platforms['netlify']['enabled']:
                success &= self.deploy_to_netlify()
            
            if platforms['heroku']['enabled']:
                success &= self.deploy_to_heroku()
            
            if platforms['docker']['enabled']:
                success &= self.build_docker_image()
        
        elif platform == 'netlify':
            success = self.deploy_to_netlify()
        
        elif platform == 'heroku':
            success = self.deploy_to_heroku()
        
        elif platform == 'docker':
            success = self.build_docker_image()
        
        else:
            print(f"错误: 不支持的平台 {platform}")
            return False
        
        if success:
            print("部署成功！")
        else:
            print("部署失败！")
        
        return success


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Flask钢材采购优化系统部署脚本')
    parser.add_argument(
        '--platform',
        choices=['all', 'netlify', 'heroku', 'docker'],
        default='all',
        help='部署平台'
    )
    parser.add_argument(
        '--skip-tests',
        action='store_true',
        help='跳过测试'
    )
    
    args = parser.parse_args()
    
    # 获取项目根目录
    project_root = Path(__file__).parent
    
    # 创建部署管理器
    deployer = DeploymentManager(project_root)
    
    # 执行部署
    success = deployer.deploy(args.platform, args.skip_tests)
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()