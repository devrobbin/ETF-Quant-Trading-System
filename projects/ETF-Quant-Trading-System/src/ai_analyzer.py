#!/usr/bin/env python3
"""
AI分析模块 - 负责调用OpenClaw进行数据分析和决策
"""

import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from loguru import logger


@dataclass
class AnalysisResult:
    """AI分析结果"""
    stock_code: str
    stock_name: str
    analysis_time: datetime
    
    # 分析维度
    technical_score: float      # 技术面评分 (0-100)
    fundamental_score: float    # 基本面评分 (0-100)
    sentiment_score: float       # 情绪面评分 (0-100)
    overall_score: float        # 综合评分 (0-100)
    
    # AI决策
    decision: str               # buy, sell, hold
    confidence: float           # 置信度 (0-1)
    reasoning: str               # 决策理由
    
    # 风险信号
    risk_signals: List[str]     # 风险提示列表
    
    # 新闻摘要
    news_summary: str            # 相关新闻摘要
    news_sentiment: str          # 新闻情绪 (positive, negative, neutral)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'stock_code': self.stock_code,
            'stock_name': self.stock_name,
            'analysis_time': self.analysis_time.isoformat(),
            'technical_score': self.technical_score,
            'fundamental_score': self.fundamental_score,
            'sentiment_score': self.sentiment_score,
            'overall_score': self.overall_score,
            'decision': self.decision,
            'confidence': self.confidence,
            'reasoning': self.reasoning,
            'risk_signals': self.risk_signals,
            'news_summary': self.news_summary,
            'news_sentiment': self.news_sentiment
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AnalysisResult':
        """从字典创建对象"""
        return cls(
            stock_code=data['stock_code'],
            stock_name=data['stock_name'],
            analysis_time=datetime.fromisoformat(data['analysis_time']),
            technical_score=data['technical_score'],
            fundamental_score=data['fundamental_score'],
            sentiment_score=data['sentiment_score'],
            overall_score=data['overall_score'],
            decision=data['decision'],
            confidence=data['confidence'],
            reasoning=data['reasoning'],
            risk_signals=data['risk_signals'],
            news_summary=data['news_summary'],
            news_sentiment=data['news_sentiment']
        )


class AIAnalyzer:
    """AI分析器 - 生成分析指导语供 OpenClaw 使用"""
    
    def __init__(self, config_path: str = "config/trading_config.yaml"):
        """初始化AI分析器"""
        self.config = self._load_config(config_path)
        self.ai_config = self.config.get('ai_analysis', {})
        self.thresholds = self.ai_config.get('thresholds', {
            'buy_confidence': 0.7,
            'sell_confidence': 0.7,
            'hold_confidence': 0.5
        })
        
        logger.info("AI分析器初始化完成")
    
    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        import yaml
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return {}
    
    def generate_analysis_instruction(self, stock_data: Dict, market_data: Dict, 
                                     news_data: List[Dict]) -> str:
        """
        生成AI分析指导语
        
        这个指导语将被发送给 OpenClaw 进行AI分析和决策
        """
        instruction = f"""
【A股量化交易AI分析任务】

请对以下股票进行全面的投资分析，并给出明确的交易决策。

=== 股票基本信息 ===
股票代码: {stock_data.get('code', 'N/A')}
股票名称: {stock_data.get('name', 'N/A')}
当前价格: ¥{stock_data.get('current_price', 0):.2f}
今日开盘: ¥{stock_data.get('open_price', 0):.2f}
今日最高: ¥{stock_data.get('high_price', 0):.2f}
今日最低: ¥{stock_data.get('low_price', 0):.2f}
涨跌幅: {stock_data.get('change_pct', 0):.2f}%
成交量: {stock_data.get('volume', 0):,}
成交额: ¥{stock_data.get('turnover', 0):,.0f}
市盈率(动态): {stock_data.get('pe_ratio', 'N/A')}
市净率: {stock_data.get('pb_ratio', 'N/A')}
总市值: ¥{stock_data.get('market_cap', 0):,.0f}

=== 市场环境 ===
上证指数: {market_data.get('sh_index', 'N/A')}
深证成指: {market_data.get('sz_index', 'N/A')}
创业板指: {market_data.get('cy_index', 'N/A')}
市场情绪: {market_data.get('sentiment', 'N/A')}

=== 相关新闻摘要 ===
"""
        
        # 添加新闻数据
        if news_data:
            for i, news in enumerate(news_data[:5], 1):  # 最多5条新闻
                instruction += f"\n{i}. [{news.get('source', 'N/A')}] {news.get('title', 'N/A')[:50]}..."
                instruction += f"\n   发布时间: {news.get('publish_time', 'N/A')}"
                instruction += f"\n   摘要: {news.get('content', 'N/A')[:100]}..."
                if news.get('sentiment'):
                    instruction += f"\n   情绪: {news.get('sentiment')}"
        else:
            instruction += "\n暂无相关新闻数据"
        
        instruction += f"""

=== 分析要求 ===

请从以下维度进行详细分析，并给出0-100的评分：

1. **技术面分析** (0-100分)
   - 趋势分析（均线、MACD、KDJ等）
   - 支撑压力位
   - 量价关系
   - 技术评分: ___

2. **基本面分析** (0-100分)
   - 估值水平（PE、PB分位）
   - 盈利能力（ROE、毛利率）
   - 成长性（营收、利润增速）
   - 基本面评分: ___

3. **情绪面分析** (0-100分)
   - 市场热点关联度
   - 新闻情绪（利好/利空）
   - 资金流向
   - 情绪评分: ___

4. **综合评分** (0-100分)
   - 加权计算：技术面40% + 基本面35% + 情绪面25%
   - 综合评分: ___

=== 决策要求 ===

基于以上分析，请给出明确的交易决策：

**决策**: [买入/卖出/持有]

**置信度**: [0-1之间的数值，如0.85]

**决策理由**: [详细说明决策依据，至少50字]

**目标价位**: [预期目标价]

**止损价位**: [建议止损价]

**风险提示**: [列出2-3个主要风险点]

=== 输出格式 ===
请以JSON格式输出完整分析结果，便于程序解析：

```json
{{
  "stock_code": "{stock_data.get('code', '')}",
  "stock_name": "{stock_data.get('name', '')}",
  "analysis_time": "{datetime.now().isoformat()}",
  "technical_score": <0-100>,
  "fundamental_score": <0-100>,
  "sentiment_score": <0-100>,
  "overall_score": <0-100>,
  "decision": "buy/sell/hold",
  "confidence": <0-1>,
  "reasoning": "...",
  "target_price": <float>,
  "stop_loss_price": <float>,
  "risk_signals": ["...", "..."],
  "news_summary": "...",
  "news_sentiment": "positive/negative/neutral"
}}
```

请现在开始对上述股票进行完整分析并输出结果。
"""
        
        return instruction
    
    def parse_analysis_result(self, ai_response: str) -> Optional[AnalysisResult]:
        """
        解析AI返回的分析结果
        
        Args:
            ai_response: AI返回的JSON字符串
            
        Returns:
            AnalysisResult对象，解析失败返回None
        """
        try:
            # 提取JSON部分
            import re
            json_match = re.search(r'```json\s*(\{.*?)\s*```', ai_response, re.DOTALL)
            
            if json_match:
                json_str = json_match.group(1)
            else:
                # 尝试直接解析
                json_str = ai_response
            
            data = json.loads(json_str)
            
            return AnalysisResult.from_dict(data)
            
        except Exception as e:
            logger.error(f"解析AI分析结果失败: {e}")
            return None


# 测试代码
if __name__ == "__main__":
    # 配置日志
    logger.add("logs/ai_analyzer.log", rotation="10 MB")
    
    # 创建分析器
    analyzer = AIAnalyzer()
    
    # 测试数据
    test_stock_data = {
        'code': '600519',
        'name': '贵州茅台',
        'current_price': 1650.00,
        'open_price': 1640.00,
        'high_price': 1660.00,
        'low_price': 1635.00,
        'change_pct': 0.61,
        'volume': 25000,
        'turnover': 41250000,
        'pe_ratio': 28.5,
        'pb_ratio': 8.2,
        'market_cap': 2075000000000
    }
    
    test_market_data = {
        'sh_index': '3050.25',
        'sz_index': '9850.30',
        'cy_index': '1980.50',
        'sentiment': 'neutral'
    }
    
    test_news_data = [
        {
            'title': '白酒板块今日表现活跃，茅台股价创近期新高',
            'source': '东方财富',
            'publish_time': '2026-02-07 10:30:00',
            'content': '今日白酒板块整体表现活跃，贵州茅台股价一度突破1660元...',
            'sentiment': 'positive'
        }
    ]
    
    # 生成分析指导语
    instruction = analyzer.generate_analysis_instruction(
        test_stock_data,
        test_market_data,
        test_news_data
    )
    
    print("=" * 80)
    print("AI分析指导语生成成功")
    print("=" * 80)
    print(instruction[:1000] + "...\n")
    print("指导语总长度:", len(instruction), "字符")
