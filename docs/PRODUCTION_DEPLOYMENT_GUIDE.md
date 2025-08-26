# 🚀 生产环境部署指南

钢材采购优化系统 v3.0 生产环境部署完整指南

## 📋 部署前准备

### 1. 系统要求

- **操作系统**: Linux (推荐 Ubuntu 20.04+ 或 CentOS 8+)
- **Docker**: 20.10+
- **Docker Compose**: 2.0+
- **内存**: 最少 4GB，推荐 8GB+
- **存储**: 最少 20GB 可用空间
- **网络**: 稳定的互联网连接

### 2. 安装 Docker 和 Docker Compose

```bash
# Ubuntu/Debian
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# 安装 Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# 验证安装
docker --version
docker-compose --version
```

## 🔧 配置环境

### 1. 克隆项目

```bash
git clone https://github.com/your-org/steel-optimizer.git
cd steel-optimizer
```

### 2. 配置环境变量

```bash
# 复制生产环境配置模板
cp config/.env.prod config/.env

# 编辑环境变量
nano config/.env
```

**重要**: 请务必修改以下关键配置：

```bash
# 生成强密码
SECRET_KEY=$(openssl rand -hex 32)
JWT_SECRET_KEY=$(openssl rand -hex 32)
POSTGRES_PASSWORD=$(openssl rand -base64 32)
REDIS_PASSWORD=$(openssl rand -base64 32)
FLOWER_PASSWORD=$(openssl rand -base64 16)
```

### 3. 创建必要目录

```bash
# 创建日志和数据目录
mkdir -p logs data/uploads ssl

# 设置权限
chmod 755 logs data/uploads
```

## 🚀 部署步骤

### 1. 构建和启动服务

```bash
# 使用生产环境配置启动
docker-compose -f config/docker-compose.prod.yml --env-file config/.env up -d

# 查看服务状态
docker-compose -f config/docker-compose.prod.yml ps
```

### 2. 初始化数据库

```bash
# 等待数据库启动
sleep 30

# 运行数据库迁移
docker-compose -f config/docker-compose.prod.yml exec web flask db upgrade

# 创建初始数据（可选）
docker-compose -f config/docker-compose.prod.yml exec web python -c "from app import create_app; from app.core.database import init_db; app = create_app('production'); init_db(app)"
```

### 3. 验证部署

```bash
# 检查所有服务健康状态
docker-compose -f config/docker-compose.prod.yml exec web curl -f http://localhost:5000/api/health

# 检查数据库连接
docker-compose -f config/docker-compose.prod.yml exec db pg_isready -U postgres

# 检查Redis连接
docker-compose -f config/docker-compose.prod.yml exec redis redis-cli ping
```

## 🔒 SSL/HTTPS 配置（推荐）

### 1. 获取 SSL 证书

使用 Let's Encrypt 免费证书：

```bash
# 安装 Certbot
sudo apt-get update
sudo apt-get install certbot

# 获取证书
sudo certbot certonly --standalone -d your-domain.com

# 复制证书到项目目录
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem ssl/cert.pem
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem ssl/key.pem
sudo chown $USER:$USER ssl/*.pem
```

### 2. 启用 HTTPS

编辑 `config/nginx.prod.conf`，取消注释 HTTPS 服务器配置部分，并更新域名。

```bash
# 重启 Nginx
docker-compose -f config/docker-compose.prod.yml restart nginx
```

## 📊 监控和维护

### 1. 访问监控界面

- **应用主页**: http://your-domain.com
- **API健康检查**: http://your-domain.com/api/health
- **Flower监控**: http://your-domain.com/flower (需要认证)

### 2. 查看日志

```bash
# 查看所有服务日志
docker-compose -f config/docker-compose.prod.yml logs -f

# 查看特定服务日志
docker-compose -f config/docker-compose.prod.yml logs -f web
docker-compose -f config/docker-compose.prod.yml logs -f celery-worker
```

### 3. 备份数据

```bash
# 创建数据库备份
docker-compose -f config/docker-compose.prod.yml exec db pg_dump -U postgres steel_optimizer > backup_$(date +%Y%m%d_%H%M%S).sql

# 备份上传文件
tar -czf uploads_backup_$(date +%Y%m%d_%H%M%S).tar.gz data/uploads/
```

### 4. 更新应用

```bash
# 拉取最新代码
git pull origin main

# 重新构建和部署
docker-compose -f config/docker-compose.prod.yml build
docker-compose -f config/docker-compose.prod.yml up -d

# 运行数据库迁移（如果有）
docker-compose -f config/docker-compose.prod.yml exec web flask db upgrade
```

## 🛠️ 故障排除

### 常见问题

1. **服务无法启动**
   ```bash
   # 检查端口占用
   sudo netstat -tlnp | grep :80
   sudo netstat -tlnp | grep :5432
   
   # 检查磁盘空间
   df -h
   ```

2. **数据库连接失败**
   ```bash
   # 检查数据库状态
   docker-compose -f config/docker-compose.prod.yml exec db pg_isready
   
   # 查看数据库日志
   docker-compose -f config/docker-compose.prod.yml logs db
   ```

3. **内存不足**
   ```bash
   # 检查内存使用
   free -h
   docker stats
   
   # 调整 worker 数量
   # 编辑 .env 文件，减少 WORKER_PROCESSES 和 CELERY_WORKER_CONCURRENCY
   ```

### 性能优化

1. **数据库优化**
   ```sql
   -- 连接到数据库执行
   ANALYZE;
   VACUUM;
   ```

2. **Redis 内存优化**
   ```bash
   # 设置 Redis 最大内存
   docker-compose -f config/docker-compose.prod.yml exec redis redis-cli CONFIG SET maxmemory 512mb
   docker-compose -f config/docker-compose.prod.yml exec redis redis-cli CONFIG SET maxmemory-policy allkeys-lru
   ```

## 🔐 安全建议

1. **定期更新密码**
2. **启用防火墙**
3. **定期备份数据**
4. **监控系统日志**
5. **使用 HTTPS**
6. **限制数据库访问**
7. **定期更新系统和依赖**

## 📞 技术支持

如遇到部署问题，请：

1. 查看日志文件
2. 检查系统资源
3. 参考故障排除部分
4. 联系技术支持团队

---

**注意**: 生产环境部署涉及安全和稳定性，建议在测试环境充分验证后再部署到生产环境。