#!/usr/bin/env python3
"""
信号生成器 - 将AI分析结果转换为交易信号
"""

import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
from loguru import logger


class SignalType(Enum):
    """信号类型"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"
    STRONG_BUY = "strong_buy"
    STRONG_SELL = "strong_sell"


class OrderType(Enum):
    """订单类型"""
    LIMIT = "limit"
    MARKET = "market"


@dataclass
class TradeSignal:
    """交易信号数据结构"""
    # 基本信息
    signal_id: str                # 信号唯一ID
    timestamp: datetime          # 信号生成时间
    
    # 股票信息
    stock_code: str
    stock_name: str
    current_price: float
    
    # 信号信息
    signal_type: str              # buy, sell, hold, strong_buy, strong_sell
    confidence: float             # 置信度 0-1
    
    # AI分析结果
    overall_score: float          # 综合评分 0-100
    technical_score: float       # 技术面评分
    fundamental_score: float      # 基本面评分
    sentiment_score: float       # 情绪面评分
    
    # 交易参数
    order_type: str               # limit/market
    target_price: Optional[float]  # 目标价格
    stop_loss_price: Optional[float]  # 止损价格
    suggested_position_pct: float   # 建议仓位百分比
    
    # 决策理由
    reasoning: str                # AI决策理由
    risk_signals: List[str]        # 风险信号
    
    # 新闻信息
    news_summary: str
    news_sentiment: str
    
    # 状态
    status: str = "pending"        # pending, sent, executed, cancelled, expired
    execution_time: Optional[datetime] = None
    execution_result: Optional[Dict] = None
    
    def __post_init__(self):
        if not self.signal_id:
            self.signal_id = f"SIG_{self.stock_code}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{id(self)}"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        result = asdict(self)
        result['timestamp'] = self.timestamp.isoformat()
        if self.execution_time:
            result['execution_time'] = self.execution_time.isoformat()
        return result
    
    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
    
    @classmethod
    def from_analysis_result(cls, analysis_result: Any, 
                            stock_code: str, 
                            stock_name: str,
                            current_price: float) -> 'TradeSignal':
        """
        从AI分析结果创建交易信号
        
        Args:
            analysis_result: AI分析结果对象
            stock_code: 股票代码
            stock_name: 股票名称
            current_price: 当前价格
            
        Returns:
            TradeSignal: 交易信号对象
        """
        try:
            # 映射AI决策到信号类型
            decision_mapping = {
                'buy': SignalType.BUY.value,
                'sell': SignalType.SELL.value,
                'hold': SignalType.HOLD.value,
                'strong_buy': SignalType.STRONG_BUY.value,
                'strong_sell': SignalType.STRONG_SELL.value
            }
            
            signal_type = decision_mapping.get(
                getattr(analysis_result, 'decision', 'hold'),
                SignalType.HOLD.value
            )
            
            # 计算建议仓位
            confidence = getattr(analysis_result, 'confidence', 0.5)
            overall_score = getattr(analysis_result, 'overall_score', 50)
            
            # 基础仓位10%，根据置信度和评分调整
            base_position = 10
            confidence_boost = confidence * 10  # 最高+10%
            score_boost = (overall_score - 50) / 10  # 根据评分调整
            
            suggested_position = min(20, max(5, base_position + confidence_boost + score_boost))
            
            # 创建信号
            signal = cls(
                signal_id="",
                timestamp=datetime.now(),
                stock_code=stock_code,
                stock_name=stock_name,
                current_price=current_price,
                signal_type=signal_type,
                confidence=confidence,
                overall_score=overall_score,
                technical_score=getattr(analysis_result, 'technical_score', 50),
                fundamental_score=getattr(analysis_result, 'fundamental_score', 50),
                sentiment_score=getattr(analysis_result, 'sentiment_score', 50),
                order_type=OrderType.LIMIT.value,
                target_price=getattr(analysis_result, 'target_price', None),
                stop_loss_price=getattr(analysis_result, 'stop_loss_price', None),
                suggested_position_pct=suggested_position,
                reasoning=getattr(analysis_result, 'reasoning', ''),
                risk_signals=getattr(analysis_result, 'risk_signals', []),
                news_summary=getattr(analysis_result, 'news_summary', ''),
                news_sentiment=getattr(analysis_result, 'news_sentiment', 'neutral')
            )
            
            logger.info(f"成功创建交易信号: {signal.signal_id} - {signal.signal_type}")
            return signal
            
        except Exception as e:
            logger.error(f"创建交易信号失败: {e}")
            return None


class SignalValidator:
    """信号验证器 - 验证交易信号是否满足风控要求"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.risk_config = config.get('risk_management', {})
    
    def validate_signal(self, signal: TradeSignal, 
                       portfolio: Dict,
                       market_data: Dict) -> Dict:
        """
        验证交易信号
        
        Returns:
            {
                'valid': bool,
                'reasons': List[str],
                'adjusted_signal': Optional[TradeSignal]
            }
        """
        reasons = []
        is_valid = True
        
        # 检查置信度
        min_confidence = 0.6
        if signal.confidence < min_confidence:
            is_valid = False
            reasons.append(f"置信度{signal.confidence:.2f}低于阈值{min_confidence}")
        
        # 检查评分
        if signal.overall_score < 50:
            is_valid = False
            reasons.append(f"综合评分{signal.overall_score}低于50")
        
        # 检查风险信号
        if len(signal.risk_signals) >= 2:
            is_valid = False
            reasons.append(f"存在{len(signal.risk_signals)}个风险信号")
        
        # 检查仓位限制（如果是买入信号）
        if signal.signal_type in ['buy', 'strong_buy']:
            max_positions = self.config.get('account', {}).get('max_positions', 10)
            if len(portfolio.get('positions', [])) >= max_positions:
                is_valid = False
                reasons.append(f"已达到最大持仓数{max_positions}")
        
        # 检查波动率
        volatility_config = self.risk_config.get('volatility_filter', {})
        if volatility_config.get('enable', False):
            max_change = volatility_config.get('max_daily_change', 10)
            # 这里可以从market_data获取实际涨跌幅
        
        return {
            'valid': is_valid,
            'reasons': reasons,
            'adjusted_signal': signal if is_valid else None
        }


# 测试代码
if __name__ == "__main__":
    # 配置日志
    logger.add("logs/signal_generator.log", rotation="10 MB")
    
    # 创建信号生成器
    generator = SignalGenerator()
    
    # 模拟AI分析结果
    from dataclasses import dataclass
    
    @dataclass
    class MockAnalysisResult:
        decision: str = "buy"
        confidence: float = 0.82
        overall_score: float = 78
        technical_score: float = 80
        fundamental_score: float = 75
        sentiment_score: float = 82
        target_price: float = 180.00
        stop_loss_price: float = 155.00
        reasoning: "技术分析显示股票处于上升趋势，成交量配合良好。基本面稳健，估值合理。市场情绪积极，主力资金持续流入。"
        risk_signals: ["大盘近期波动较大", "行业政策存在不确定性"]
        news_summary: "近期有多个利好消息发布，包括业绩预增和行业政策支持。机构评级普遍上调。"
        news_sentiment: "positive"
    
    mock_result = MockAnalysisResult()
    
    # 创建交易信号
    signal = TradeSignal.from_analysis_result(
        analysis_result=mock_result,
        stock_code="600519",
        stock_name="贵州茅台",
        current_price=1650.00
    )
    
    if signal:
        print("=" * 80)
        print("交易信号生成成功！")
        print("=" * 80)
        print(f"\n信号ID: {signal.signal_id}")
        print(f"股票: {signal.stock_name} ({signal.stock_code})")
        print(f"当前价: ¥{signal.current_price:.2f}")
        print(f"信号类型: {signal.signal_type}")
        print(f"置信度: {signal.confidence:.2%}")
        print(f"综合评分: {signal.overall_score}/100")
        print(f"建议仓位: {signal.suggested_position_pct:.1f}%")
        print(f"\n目标价: ¥{signal.target_price:.2f}" if signal.target_price else "")
        print(f"止损价: ¥{signal.stop_loss_price:.2f}" if signal.stop_loss_price else "")
        print(f"\n决策理由:\n{signal.reasoning}")
        print(f"\n风险信号:")
        for risk in signal.risk_signals:
            print(f"  - {risk}")
        
        # 输出JSON格式
        print("\n" + "=" * 80)
        print("JSON格式输出:")
        print("=" * 80)
        print(signal.to_json())
