# 测试依赖管理指南

本项目采用分层的测试依赖管理策略，避免单个文件过长，提高维护性。

## 依赖文件结构

### 核心测试依赖
```bash
# 基础测试功能 - 必须安装
pip install -r requirements-test.txt
```

### 扩展测试依赖
```bash
# 高级测试功能 - 可选安装
pip install -r requirements-test-extended.txt
```

### 性能测试依赖
```bash
# 性能和负载测试 - 按需安装
pip install -r requirements-test-performance.txt
```

### 安全测试依赖
```bash
# 安全测试工具 - 按需安装
pip install -r requirements-test-security.txt
```

## 安装策略

### 开发环境（完整安装）
```bash
pip install -r requirements-test.txt
pip install -r requirements-test-extended.txt
pip install -r requirements-test-performance.txt
pip install -r requirements-test-security.txt
```

### CI/CD环境（基础安装）
```bash
pip install -r requirements-test.txt
```

### 性能测试环境
```bash
pip install -r requirements-test.txt
pip install -r requirements-test-performance.txt
```

### 安全测试环境
```bash
pip install -r requirements-test.txt
pip install -r requirements-test-security.txt
```

## 测试命令

### 基础测试
```bash
pytest
```

### 带覆盖率的测试
```bash
pytest --cov=app --cov-report=html
```

### 性能测试
```bash
pytest -m performance
```

### 安全测试
```bash
pytest -m security
bandit -r app/
safety check
```

### 并行测试
```bash
pytest -n auto
```

### 生成HTML报告
```bash
pytest --html=reports/report.html --self-contained-html
```

## 测试标记说明

- `unit`: 单元测试
- `integration`: 集成测试
- `performance`: 性能测试
- `security`: 安全测试
- `api`: API测试
- `database`: 数据库测试
- `slow`: 慢速测试
- `fast`: 快速测试

## 环境变量配置

测试环境变量在 `pytest.ini` 中已预配置：

- `TESTING=true`
- `FLASK_ENV=testing`
- `DATABASE_URL=sqlite:///:memory:`
- `REDIS_URL=redis://localhost:6379/1`
- `SECRET_KEY=test-secret-key`

## 注意事项

1. **依赖冲突**: 不同测试依赖文件可能存在版本冲突，建议使用虚拟环境
2. **资源消耗**: 性能测试和安全测试工具资源消耗较大，按需安装
3. **更新维护**: 定期更新依赖版本，确保安全性和兼容性
4. **文件大小**: 每个依赖文件控制在合理大小，避免过长

## 自定义安装脚本

可以创建自定义安装脚本来简化依赖管理：

```bash
# install-test-deps.sh
#!/bin/bash

case "$1" in
  "basic")
    pip install -r requirements-test.txt
    ;;
  "full")
    pip install -r requirements-test.txt
    pip install -r requirements-test-extended.txt
    pip install -r requirements-test-performance.txt
    pip install -r requirements-test-security.txt
    ;;
  "performance")
    pip install -r requirements-test.txt
    pip install -r requirements-test-performance.txt
    ;;
  "security")
    pip install -r requirements-test.txt
    pip install -r requirements-test-security.txt
    ;;
  *)
    echo "Usage: $0 {basic|full|performance|security}"
    exit 1
    ;;
esac
```

使用方法：
```bash
bash install-test-deps.sh basic     # 基础安装
bash install-test-deps.sh full      # 完整安装
bash install-test-deps.sh performance # 性能测试
bash install-test-deps.sh security  # 安全测试
```