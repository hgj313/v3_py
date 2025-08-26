#!/bin/bash

# 钢材采购优化系统 v3.0 - 生产环境部署脚本
# 使用方法: ./scripts/deploy-production.sh [选项]

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查依赖
check_dependencies() {
    log_info "检查系统依赖..."
    
    # 检查 Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker 未安装，请先安装 Docker"
        exit 1
    fi
    
    # 检查 Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose 未安装，请先安装 Docker Compose"
        exit 1
    fi
    
    # 检查 Git
    if ! command -v git &> /dev/null; then
        log_error "Git 未安装，请先安装 Git"
        exit 1
    fi
    
    log_success "系统依赖检查通过"
}

# 检查系统资源
check_system_resources() {
    log_info "检查系统资源..."
    
    # 检查内存
    MEMORY_GB=$(free -g | awk '/^Mem:/{print $2}')
    if [ "$MEMORY_GB" -lt 4 ]; then
        log_warning "系统内存少于 4GB，可能影响性能"
    fi
    
    # 检查磁盘空间
    DISK_SPACE=$(df -BG . | awk 'NR==2 {print $4}' | sed 's/G//')
    if [ "$DISK_SPACE" -lt 20 ]; then
        log_warning "可用磁盘空间少于 20GB，可能不足"
    fi
    
    log_success "系统资源检查完成"
}

# 生成安全密钥
generate_secrets() {
    log_info "生成安全密钥..."
    
    if [ ! -f "config/.env" ]; then
        cp config/.env.prod config/.env
        
        # 生成随机密钥
        SECRET_KEY=$(openssl rand -hex 32)
        JWT_SECRET_KEY=$(openssl rand -hex 32)
        POSTGRES_PASSWORD=$(openssl rand -base64 32 | tr -d "=+/" | cut -c1-25)
        REDIS_PASSWORD=$(openssl rand -base64 32 | tr -d "=+/" | cut -c1-25)
        FLOWER_PASSWORD=$(openssl rand -base64 16 | tr -d "=+/" | cut -c1-12)
        
        # 替换配置文件中的占位符
        sed -i "s/your-super-secret-key-here-change-this-in-production/$SECRET_KEY/g" config/.env
        sed -i "s/your-jwt-secret-key-here-change-this-in-production/$JWT_SECRET_KEY/g" config/.env
        sed -i "s/your-strong-postgres-password/$POSTGRES_PASSWORD/g" config/.env
        sed -i "s/your-redis-password/$REDIS_PASSWORD/g" config/.env
        sed -i "s/your-flower-password/$FLOWER_PASSWORD/g" config/.env
        
        log_success "环境配置文件已创建并配置安全密钥"
    else
        log_info "环境配置文件已存在，跳过密钥生成"
    fi
}

# 创建必要目录
create_directories() {
    log_info "创建必要目录..."
    
    mkdir -p logs
    mkdir -p data/uploads
    mkdir -p ssl
    
    # 设置权限
    chmod 755 logs data/uploads
    
    log_success "目录创建完成"
}

# 构建前端
build_frontend() {
    log_info "构建前端应用..."
    
    if [ -d "client" ]; then
        cd client
        
        # 检查 Node.js
        if ! command -v npm &> /dev/null; then
            log_error "npm 未安装，请先安装 Node.js"
            exit 1
        fi
        
        # 安装依赖
        npm install
        
        # 构建生产版本
        npm run build
        
        cd ..
        log_success "前端构建完成"
    else
        log_warning "未找到前端目录，跳过前端构建"
    fi
}

# 部署服务
deploy_services() {
    log_info "部署服务..."
    
    # 停止现有服务
    docker-compose -f config/docker-compose.prod.yml --env-file config/.env down || true
    
    # 构建镜像
    docker-compose -f config/docker-compose.prod.yml --env-file config/.env build
    
    # 启动服务
    docker-compose -f config/docker-compose.prod.yml --env-file config/.env up -d
    
    log_success "服务部署完成"
}

# 等待服务启动
wait_for_services() {
    log_info "等待服务启动..."
    
    # 等待数据库
    log_info "等待数据库启动..."
    for i in {1..30}; do
        if docker-compose -f config/docker-compose.prod.yml --env-file config/.env exec -T db pg_isready -U postgres &> /dev/null; then
            log_success "数据库已启动"
            break
        fi
        sleep 2
    done
    
    # 等待 Redis
    log_info "等待 Redis 启动..."
    for i in {1..30}; do
        if docker-compose -f config/docker-compose.prod.yml --env-file config/.env exec -T redis redis-cli ping &> /dev/null; then
            log_success "Redis 已启动"
            break
        fi
        sleep 2
    done
    
    # 等待 Web 服务
    log_info "等待 Web 服务启动..."
    for i in {1..60}; do
        if docker-compose -f config/docker-compose.prod.yml --env-file config/.env exec -T web curl -f http://localhost:5000/api/health &> /dev/null; then
            log_success "Web 服务已启动"
            break
        fi
        sleep 2
    done
}

# 初始化数据库
init_database() {
    log_info "初始化数据库..."
    
    # 运行数据库迁移
    docker-compose -f config/docker-compose.prod.yml --env-file config/.env exec -T web flask db upgrade
    
    log_success "数据库初始化完成"
}

# 验证部署
verify_deployment() {
    log_info "验证部署状态..."
    
    # 检查服务状态
    docker-compose -f config/docker-compose.prod.yml --env-file config/.env ps
    
    # 检查健康状态
    if docker-compose -f config/docker-compose.prod.yml --env-file config/.env exec -T web curl -f http://localhost:5000/api/health &> /dev/null; then
        log_success "API 健康检查通过"
    else
        log_error "API 健康检查失败"
        return 1
    fi
    
    # 检查数据库连接
    if docker-compose -f config/docker-compose.prod.yml --env-file config/.env exec -T db pg_isready -U postgres &> /dev/null; then
        log_success "数据库连接正常"
    else
        log_error "数据库连接失败"
        return 1
    fi
    
    # 检查 Redis 连接
    if docker-compose -f config/docker-compose.prod.yml --env-file config/.env exec -T redis redis-cli ping &> /dev/null; then
        log_success "Redis 连接正常"
    else
        log_error "Redis 连接失败"
        return 1
    fi
    
    log_success "部署验证通过"
}

# 显示部署信息
show_deployment_info() {
    echo
    log_success "=== 部署完成 ==="
    echo
    echo "访问地址:"
    echo "  - 应用主页: http://localhost"
    echo "  - API 接口: http://localhost/api"
    echo "  - 健康检查: http://localhost/api/health"
    echo "  - Flower 监控: http://localhost/flower"
    echo
    echo "管理命令:"
    echo "  - 查看日志: docker-compose -f config/docker-compose.prod.yml logs -f"
    echo "  - 停止服务: docker-compose -f config/docker-compose.prod.yml down"
    echo "  - 重启服务: docker-compose -f config/docker-compose.prod.yml restart"
    echo
    echo "配置文件:"
    echo "  - 环境变量: config/.env"
    echo "  - Docker Compose: config/docker-compose.prod.yml"
    echo "  - Nginx 配置: config/nginx.prod.conf"
    echo
}

# 主函数
main() {
    echo
    log_info "=== 钢材采购优化系统 v3.0 生产环境部署 ==="
    echo
    
    # 解析命令行参数
    SKIP_FRONTEND=false
    SKIP_VERIFICATION=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --skip-frontend)
                SKIP_FRONTEND=true
                shift
                ;;
            --skip-verification)
                SKIP_VERIFICATION=true
                shift
                ;;
            --help|-h)
                echo "使用方法: $0 [选项]"
                echo "选项:"
                echo "  --skip-frontend     跳过前端构建"
                echo "  --skip-verification 跳过部署验证"
                echo "  --help, -h          显示帮助信息"
                exit 0
                ;;
            *)
                log_error "未知选项: $1"
                exit 1
                ;;
        esac
    done
    
    # 执行部署步骤
    check_dependencies
    check_system_resources
    generate_secrets
    create_directories
    
    if [ "$SKIP_FRONTEND" = false ]; then
        build_frontend
    fi
    
    deploy_services
    wait_for_services
    init_database
    
    if [ "$SKIP_VERIFICATION" = false ]; then
        verify_deployment
    fi
    
    show_deployment_info
    
    log_success "部署完成！"
}

# 错误处理
trap 'log_error "部署过程中发生错误，请检查日志"' ERR

# 运行主函数
main "$@"