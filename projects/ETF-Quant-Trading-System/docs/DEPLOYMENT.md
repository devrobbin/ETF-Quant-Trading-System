# XuAnSong A股量化交易系统 - 安装部署指南

## 系统要求

### 硬件要求
- **CPU**: 2核及以上
- **内存**: 4GB及以上
- **硬盘**: 20GB可用空间
- **网络**: 稳定的互联网连接

### 软件要求
- **操作系统**: Linux (Ubuntu 20.04+ / CentOS 7+) / macOS / Windows WSL2
- **Python**: 3.9+ (推荐3.11)
- **数据库**: SQLite3 (默认) / MySQL 8.0 (可选)

## 安装步骤

### 1. 环境准备

```bash
# 更新系统包
sudo apt update && sudo apt upgrade -y

# 安装基础依赖
sudo apt install -y git curl wget python3 python3-pip python3-venv python3-dev build-essential

# 安装其他依赖
sudo apt install -y sqlite3 libsqlite3-dev

# 验证Python版本
python3 --version  # 应显示3.9+
```

### 2. 克隆项目

```bash
# 创建工作目录
mkdir -p ~/projects
cd ~/projects

# 克隆项目（假设已上传到GitHub）
git clone https://github.com/xuansong/xu-qa-trading-system.git
cd xu-qa-trading-system

# 或者如果项目在本地
# cd /path/to/xu-qa-trading-system
```

### 3. 创建Python虚拟环境

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 验证虚拟环境
which python  # 应显示项目目录下的venv路径
```

### 4. 安装Python依赖

```bash
# 升级pip
pip install --upgrade pip

# 安装依赖
pip install -r requirements.txt

# 验证关键依赖
python -c "import pandas, akshare, loguru; print('所有依赖安装成功')"
```

### 5. 配置文件设置

```bash
# 创建数据目录
mkdir -p data logs

# 编辑配置文件
nano config/trading_config.yaml
```

**关键配置项说明**:

```yaml
# config/trading_config.yaml

# 系统模式
mode: paper_trading  # paper_trading=模拟盘, live_trading=实盘
simulation_days: 60   # 模拟盘运行天数

# 账户配置
account:
  initial_capital: 100000  # 初始资金
  max_positions: 10        # 最大持仓数
  max_single_position_pct: 20  # 单票最大仓位(%)

# 数据源配置
data_sources:
  primary: akshare        # 主要数据源
  akshare:
    enable: true
    delay_ms: 100       # API调用间隔
```

### 6. OpenClaw Skill部署

```bash
# 确保OpenClaw已安装并配置
openclaw --version

# 部署Skill
openclaw skills install skills/xu-qa-skill

# 验证Skill安装
openclaw skills list | grep xu-qa-skill
```

### 7. 企业微信通知配置（可选）

```bash
# 设置环境变量
export WECOM_WEBHOOK_URL="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_KEY"

# 添加到.bashrc以便永久生效
echo 'export WECOM_WEBHOOK_URL="YOUR_WEBHOOK_URL"' >> ~/.bashrc
```

## 启动系统

### 1. 手动运行测试

```bash
# 激活虚拟环境
source venv/bin/activate

# 测试数据采集
python src/data_collector.py --test

# 测试信号生成
python src/signal_generator.py --test

# 测试风控管理
python src/risk_manager.py --test
```

### 2. 启动定时任务

```bash
# 启动OpenClaw定时任务
openclaw skills run xu-qa-skill --action start-scheduler

# 查看任务状态
openclaw skills status xu-qa-skill
```

### 3. 后台运行

```bash
# 使用nohup后台运行
nohup python src/main.py > logs/trading.log 2>&1 &

# 查看日志
tail -f logs/trading.log
```

## 监控与维护

### 1. 查看系统状态

```bash
# 查看账户状态
python src/trade_executor.py --status

# 查看持仓
python src/trade_executor.py --positions

# 查看交易历史
python src/trade_executor.py --history
```

### 2. 日志管理

```bash
# 查看日志
ls -lh logs/

# 压缩旧日志
tar -czf logs/archive_$(date +%Y%m%d).tar.gz logs/*.log --remove-files

# 清理日志
find logs/ -name "*.log" -mtime +30 -delete
```

### 3. 数据备份

```bash
# 备份数据库
cp data/trading.db data/backup/trading_$(date +%Y%m%d_%H%M%S).db

# 备份配置文件
tar -czf config/backup_$(date +%Y%m%d).tar.gz config/*.yaml

# 自动备份脚本（添加到crontab）
# 0 2 * * * /path/to/backup.sh
```

## 故障排查

### 常见问题

1. **依赖安装失败**
   ```bash
   # 解决方案：使用conda环境
   conda create -n trading python=3.11
   conda activate trading
   pip install -r requirements.txt
   ```

2. **AkShare API限流**
   ```bash
   # 解决方案：增加延迟或切换备用数据源
   # 修改config/trading_config.yaml中的delay_ms参数
   ```

3. **数据库锁定**
   ```bash
   # 解决方案：删除锁定文件
   rm data/trading.db-journal
   # 或重启服务
   ```

4. **OpenClaw Skill未生效**
   ```bash
   # 解决方案：重新部署
   openclaw skills remove xu-qa-skill
   openclaw skills install skills/xu-qa-skill
   ```

### 获取帮助

- 查看详细日志：`tail -f logs/trading.log`
- 运行诊断工具：`python src/diagnostics.py`
- 联系支持：查看项目文档或提交Issue

## 安全注意事项

1. **API密钥保护**
   - 不要将API密钥硬编码在代码中
   - 使用环境变量或配置文件
   - 定期更换密钥

2. **资金安全**
   - 实盘交易前充分测试
   - 设置合理的止损线
   - 不要投入超过承受能力的资金

3. **数据安全**
   - 定期备份数据
   - 使用加密存储敏感信息
   - 限制数据库访问权限

## 更新与升级

```bash
# 备份当前版本
cp -r xu-qa-trading-system xu-qa-trading-system-backup-$(date +%Y%m%d)

# 拉取最新代码
git pull origin main

# 更新依赖
pip install -r requirements.txt --upgrade

# 迁移数据库
python src/database.py --migrate

# 重启服务
./restart.sh
```

---

## 附录

### A. 环境变量清单

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `WECOM_WEBHOOK_URL` | 企业微信Webhook | `https://qyapi.weixin.qq.com/...` |
| `TUSHARE_API_KEY` | Tushare API密钥 | `your_api_key_here` |
| `SMTP_SERVER` | 邮件服务器 | `smtp.gmail.com` |
| `SMTP_USERNAME` | 邮箱用户名 | `your_email@gmail.com` |
| `SMTP_PASSWORD` | 邮箱密码 | `your_password` |

### B. 配置文件模板

详见 `config/trading_config.yaml.example`

### C. API文档

详见 `docs/API.md`

---

**文档版本**: v1.0  
**最后更新**: 2026-02-07  
**维护者**: 小松子 🌲
