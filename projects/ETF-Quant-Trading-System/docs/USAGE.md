# XuAnSong A股量化交易系统 - 使用手册

## 快速开始

### 1. 启动系统

```bash
# 进入项目目录
cd xu-qa-trading-system

# 激活虚拟环境
source venv/bin/activate

# 启动主程序
python src/main.py
```

### 2. 查看系统状态

```bash
# 查看账户状态
python src/trade_executor.py --status

# 输出示例：
# ========================================
# 账户状态 (模拟盘)
# ========================================
# 初始资金: ¥100,000.00
# 当前现金: ¥85,230.50
# 持仓市值: ¥16,850.00
# 总资产: ¥102,080.50
# 收益率: +2.08%
# 持仓数量: 2
# ========================================
```

### 3. 查看持仓

```bash
python src/trade_executor.py --positions

# 输出示例：
# ========================================
# 当前持仓
# ========================================
# 1. 贵州茅台 (600519)
#    数量: 10股
#    成本: ¥1,600.00
#    现价: ¥1,685.00
#    市值: ¥16,850.00
#    盈亏: +¥850.00 (+5.31%)
# ========================================
```

### 4. 查看交易历史

```bash
python src/trade_executor.py --history --limit 10

# 输出示例：
# ========================================
# 最近10笔交易
# ========================================
# 1. 2026-02-07 10:30:15  买入  贵州茅台(600519)  10股  ¥1,600.00  ¥16,000.00
# 2. 2026-02-07 09:45:22  买入  五粮液(000858)    20股  ¥145.50   ¥2,910.00
# ========================================
```

## 日常操作

### 手动添加股票到监控列表

编辑 `config/stocks_pool.json`：

```json
{
  "categories": {
    "my_watchlist": {
      "name": "我的自选股",
      "stocks": [
        {"code": "600519", "name": "贵州茅台", "weight": 10},
        {"code": "000858", "name": "五粮液", "weight": 8}
      ]
    }
  }
}
```

### 查看实时行情

```bash
# 查看指定股票实时行情
python src/data_collector.py --quote 600519,000858

# 输出示例：
# ========================================
# 实时行情 - 2026-02-07 14:30:25
# ========================================
# 贵州茅台 (600519)
#   最新价: ¥1,685.00
#   涨跌额: +¥15.00
#   涨跌幅: +0.90%
#   成交量: 25,000手
#   成交额: ¥4,125万
# ========================================
```

### 手动执行回测

```bash
# 执行回测
python src/backtest_engine.py --start 2024-01-01 --end 2024-12-31 --capital 100000

# 查看回测报告
python src/backtest_engine.py --report
```

## 系统配置

### 修改交易参数

编辑 `config/trading_config.yaml`：

```yaml
# 切换为实盘模式（谨慎！）
mode: live_trading  # 从 paper_trading 改为 live_trading

# 修改初始资金
account:
  initial_capital: 500000  # 改为50万

# 调整风控参数
risk_management:
  stop_loss:
    enable: true
    value: 3  # 止损线改为3%
```

### 配置企业微信通知

```bash
# 设置环境变量
export WECOM_WEBHOOK_URL="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_KEY"

# 测试通知
python src/notifications.py --test-wecom
```

## 故障排查

### 常见问题

**Q: 启动时报错 "ModuleNotFoundError: No module named 'akshare'"**

A: 依赖未安装，执行：
```bash
source venv/bin/activate
pip install -r requirements.txt
```

**Q: 数据采集失败，提示API限流**

A: 增加请求间隔，修改配置：
```yaml
data_sources:
  akshare:
    delay_ms: 500  # 增加到500ms
```

**Q: 数据库锁定错误**

A: 删除锁定文件后重启：
```bash
rm data/trading.db-journal
python src/main.py
```

**Q: 企业微信通知收不到**

A: 检查Webhook URL：
```bash
curl -X POST -H "Content-Type: application/json" \
  -d '{"msgtype": "text", "text": {"content": "测试消息"}}' \
  $WECOM_WEBHOOK_URL
```

### 日志查看

```bash
# 查看实时日志
tail -f logs/trading.log

# 查看错误日志
grep ERROR logs/trading.log

# 查看特定日期日志
tail -f logs/trading_2026-02-07.log
```

## 安全提醒

⚠️ **实盘交易前务必注意**：

1. **充分测试**：先在模拟盘运行至少2个月
2. **小资金试水**：实盘初期投入不超过总资金的10%
3. **设置止损**：严格遵守止损纪律，不要扛单
4. **监控运行**：定期检查系统状态和交易记录
5. **备份数据**：每天备份交易数据和配置文件

---

**文档版本**: v1.0  
**最后更新**: 2026-02-07  
**维护者**: 小松子 🌲
