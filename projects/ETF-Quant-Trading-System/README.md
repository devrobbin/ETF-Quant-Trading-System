# ETF-Quant-Trading-System

基于 OpenClaw + AI 的 ETF量化交易系统，采用模拟盘优先策略。

> 原名: XuAnSong A股AI量化交易系统
> 更名时间: 2026-02-10

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    OpenClaw (大脑端)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   数据采集    │→ │   AI 分析    │→ │  信号生成    │       │
│  │  (AkShare)   │  │ (OpenClaw)   │  │  (JSON)     │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
                              ↓ HTTP/WebSocket
┌─────────────────────────────────────────────────────────────┐
│                   交易执行端 (QMT/券商API)                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  信号接收    │→ │   风控检查    │→ │   交易执行   │       │
│  │  (监听频道)  │  │ (模拟盘优先) │  │  (下单)     │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

## 项目结构

```
xu-qa-trading-system/
├── README.md                  # 项目说明
├── requirements.txt           # Python依赖
├── config/
│   ├── trading_config.yaml   # 交易配置
│   ├── stocks_pool.json      # 股票池
│   └── risk_rules.yaml       # 风控规则
├── src/
│   ├── data_collector.py     # 数据采集
│   ├── ai_analyzer.py        # AI分析模块
│   ├── signal_generator.py   # 信号生成
│   ├── trade_executor.py     # 交易执行
│   └── risk_manager.py       # 风控管理
├── skills/
│   └── xu-qa-skill/          # OpenClaw Skill
│       ├── SKILL.md
│       ├── instruction.md    # AI指导语
│       └── task.yaml         # 定时任务
└── tests/
    └── test_*.py
```

## 核心特性

- **AI驱动**: 使用 OpenClaw 进行数据分析和决策
- **模拟盘优先**: 前1-2个月只跑模拟盘，验证后再切实盘
- **风控完善**: 止损、仓位控制、黑名单等多重风控
- **数据源多样**: AkShare + 东方财富等
- **扩展性强**: 插件化设计，易于添加新策略

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置交易参数

编辑 `config/trading_config.yaml`

### 3. 运行数据采集测试

```bash
python src/data_collector.py --test
```

### 4. 部署 OpenClaw Skill

```bash
openclaw skills install skills/xu-qa-skill
```

## 注意事项

⚠️ **风险提示**: 
- 本系统仅供学习和研究使用
- 任何交易都有风险，过往表现不代表未来收益
- 建议先进行充分的回测和模拟盘验证
- 实盘交易前请咨询专业投资顾问

## License

MIT License - 详见 LICENSE 文件
