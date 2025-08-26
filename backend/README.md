# 钢材采购优化系统 v3.0

基于Flask的智能钢材采购优化系统，提供高效的钢材匹配算法和数据分析功能。

## 🚀 功能特性

### 核心功能
- **智能优化算法**: 基于遗传算法和线性规划的钢材采购优化
- **实时数据处理**: 支持大批量钢材数据的实时处理和分析
- **多格式导入导出**: 支持Excel、CSV等多种数据格式
- **RESTful API**: 完整的API接口，支持前端集成
- **异步任务处理**: 基于Celery的后台任务队列
- **缓存优化**: Redis缓存提升系统性能

### 技术特性
- **模块化架构**: 清晰的分层架构，易于维护和扩展
- **数据验证**: 完整的数据验证和错误处理机制
- **性能监控**: 内置性能监控和健康检查
- **容器化部署**: 支持Docker容器化部署
- **多平台部署**: 支持Netlify、Heroku、Docker等多种部署方式

## 📋 系统要求

- Python 3.11+
- PostgreSQL 12+ (生产环境) 或 SQLite (开发环境)
- Redis 6+ (缓存和任务队列)
- Node.js 16+ (前端构建，可选)

## 🛠️ 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/your-org/steel-optimizer.git
cd steel-optimizer
```

### 2. 环境配置

```bash
# 复制环境变量配置文件
cp .env.example .env

# 编辑环境变量
nano .env
```

### 3. 安装依赖

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 4. 数据库初始化

```bash
# 初始化数据库
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

### 5. 启动服务

```bash
# 启动Flask应用
flask run

# 启动Celery Worker (新终端)
celery -A app.celery worker --loglevel=info

# 启动Celery Beat (新终端)
celery -A app.celery beat --loglevel=info
```

## 🐳 Docker部署

### 开发环境

```bash
# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 生产环境

```bash
# 构建镜像
docker build -t steel-optimizer:latest .

# 运行容器
docker run -d \
  --name steel-optimizer \
  -p 5000:5000 \
  -e FLASK_ENV=production \
  steel-optimizer:latest
```

## ☁️ 云平台部署

### Netlify部署

```bash
# 安装Netlify CLI
npm install -g netlify-cli

# 登录Netlify
netlify login

# 部署
netlify deploy --prod
```

### Heroku部署

```bash
# 安装Heroku CLI
# 参考: https://devcenter.heroku.com/articles/heroku-cli

# 登录Heroku
heroku login

# 创建应用
heroku create your-app-name

# 添加插件
heroku addons:create heroku-postgresql:mini
heroku addons:create heroku-redis:mini

# 部署
git push heroku main
```

### 自动化部署

```bash
# 使用部署脚本
python deploy.py --platform netlify
python deploy.py --platform heroku
python deploy.py --platform docker
```

## 📁 项目结构

```
steel-optimizer/
├── app/                    # 应用主目录
│   ├── __init__.py        # 应用工厂
│   ├── api/               # API控制器
│   │   ├── controllers/   # 控制器模块
│   │   └── steel_controller.py
│   ├── core/              # 核心配置
│   │   ├── config.py      # 配置管理
│   │   ├── database.py    # 数据库配置
│   │   └── cache.py       # 缓存配置
│   ├── models/            # 数据模型
│   │   ├── steel.py       # 钢材模型
│   │   └── optimization.py # 优化模型
│   ├── services/          # 业务服务
│   │   ├── steel/         # 钢材服务
│   │   ├── optimization/  # 优化服务
│   │   └── export/        # 导出服务
│   └── tasks/             # 异步任务
│       ├── optimization.py # 优化任务
│       └── monitoring.py   # 监控任务
├── tests/                 # 测试文件
├── netlify/               # Netlify配置
│   └── functions/         # Serverless函数
├── requirements.txt       # Python依赖
├── runtime.txt           # Python版本
├── wsgi.py               # WSGI入口
├── Dockerfile            # Docker配置
├── docker-compose.yml    # Docker Compose
├── netlify.toml          # Netlify配置
├── Procfile              # Heroku配置
├── deploy.py             # 部署脚本
└── README.md             # 项目说明
```

## 🔧 API文档

### 健康检查

```http
GET /api/health
```

### 设计钢材管理

```http
# 创建设计钢材
POST /api/v1/design-steels

# 获取设计钢材列表
GET /api/v1/design-steels

# 获取单个设计钢材
GET /api/v1/design-steels/{id}

# 更新设计钢材
PUT /api/v1/design-steels/{id}

# 删除设计钢材
DELETE /api/v1/design-steels/{id}
```

### 模块钢材管理

```http
# 创建模块钢材
POST /api/v1/module-steels

# 获取模块钢材列表
GET /api/v1/module-steels

# 预留钢材
POST /api/v1/module-steels/{id}/reserve

# 释放钢材
POST /api/v1/module-steels/{id}/release
```

### 优化算法

```http
# 钢材匹配
POST /api/v1/optimization/match

# 获取优化建议
POST /api/v1/optimization/recommendations

# 批量操作
POST /api/v1/optimization/batch
```

## 🧪 测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_steel_service.py

# 生成覆盖率报告
pytest --cov=app --cov-report=html
```

## 📊 性能监控

### 健康检查端点

- `/api/health` - 基础健康检查
- `/api/health/detailed` - 详细健康状态
- `/api/metrics` - 性能指标

### Celery监控

```bash
# 启动Flower监控界面
celery -A app.celery flower

# 访问 http://localhost:5555
```

## 🔒 安全配置

### 环境变量

```bash
# 必需的安全配置
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-key
DATABASE_URL=postgresql://user:pass@host:port/dbname
```

### CORS配置

```python
# 在.env文件中配置允许的源
CORS_ORIGINS=https://your-frontend.com,http://localhost:3000
```

## 🚀 生产环境优化

### 性能优化

1. **数据库优化**
   - 使用连接池
   - 添加适当的索引
   - 定期清理过期数据

2. **缓存策略**
   - Redis缓存热点数据
   - 设置合理的过期时间
   - 使用缓存预热

3. **异步处理**
   - 耗时操作使用Celery异步处理
   - 合理设置Worker数量
   - 监控任务队列状态

### 监控和日志

1. **应用监控**
   - 集成Sentry错误监控
   - 使用New Relic性能监控
   - 配置健康检查

2. **日志管理**
   - 结构化日志输出
   - 日志轮转和归档
   - 集中化日志收集

## 🤝 贡献指南

1. Fork项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建Pull Request

## 📄 许可证

本项目采用MIT许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 支持

如有问题或建议，请通过以下方式联系：

- 创建 [Issue](https://github.com/your-org/steel-optimizer/issues)
- 发送邮件至 support@your-org.com
- 查看 [Wiki](https://github.com/your-org/steel-optimizer/wiki) 文档

## 🔄 更新日志

### v3.0.0 (2024-01-XX)
- 🎉 完全重构为Flask架构
- ✨ 新增模块化设计
- 🚀 优化性能和稳定性
- 📦 支持容器化部署
- 🔧 改进API设计

### v2.x.x
- 基于Node.js的原始版本

---

**钢材采购优化系统** - 让钢材采购更智能、更高效！