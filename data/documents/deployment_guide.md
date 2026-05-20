# 部署指南

## 环境要求
- Python 3.10+
- 8GB+ RAM
- 50GB+ 磁盘空间

## 安装步骤

### 1. 克隆仓库
```bash
git clone https://github.com/example/wiki-guardian.git
cd wiki-guardian
```

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

### 3. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 填入配置
```

### 4. 初始化知识库
```bash
python src/main.py --init
```

### 5. 启动服务
```bash
python src/main.py --dashboard
```

## 生产部署建议
- 使用 systemd 或 supervisor 管理进程
- 配置日志轮转
- 定期备份 SQLite 数据库
- 建议使用反向代理（如 Nginx）暴露 Web 服务

## 常见问题
Q: 端口被占用怎么办？
A: 修改 .env 中的 DASHBOARD_PORT 配置。
