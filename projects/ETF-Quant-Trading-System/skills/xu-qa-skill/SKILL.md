# XuAnSong A股量化交易 Skill

## 简介

这是专为 XuAnSong 定制的 A股AI量化交易 OpenClaw Skill。

## 功能特性

- **AI驱动决策**: 使用 OpenClaw 进行多维度分析（技术/基本面/情绪）
- **多数据源**: AkShare + 东方财富 + 新浪财经
- **严格风控**: 模拟盘优先、止损止盈、波动率过滤
- **实时监控**: 企业微信通知、日志记录

## 安装

```bash
openclaw skills install skills/xu-qa-skill
```

## 使用

### 手动执行分析

```bash
openclaw skills run xu-qa-skill --action analyze --stock 600519
```

### 启动定时任务

```bash
openclaw skills run xu-qa-skill --action start-scheduler
```

## 配置

编辑 `config/trading_config.yaml` 调整参数：

- 模拟盘/实盘模式
- 股票池
- 风控参数
- 通知渠道

## 项目结构

```
xu-qa-trading-system/
├── README.md
├── requirements.txt
├── config/
│   ├── trading_config.yaml    # 交易配置
│   └── stocks_pool.json       # 股票池
├── src/
│   ├── data_collector.py      # 数据采集
│   ├── ai_analyzer.py         # AI分析
│   ├── signal_generator.py    # 信号生成
│   ├── trade_executor.py      # 交易执行
│   └── risk_manager.py        # 风控管理
├── skills/
│   └── xu-qa-skill/          # OpenClaw Skill
│       ├── SKILL.md
│       ├── instruction.md    # AI指导语
│       └── task.yaml         # 定时任务
└── tests/
    └── test_*.py
```

## 注意事项

⚠️ **风险提示**:
- 本系统仅供学习和研究使用
- 任何交易都有风险，过往表现不代表未来收益
- 建议先进行充分的回测和模拟盘验证
- 实盘交易前请咨询专业投资顾问

## License

MIT License
