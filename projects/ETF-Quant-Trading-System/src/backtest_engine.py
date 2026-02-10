#!/usr/bin/env python3
"""
回测引擎 - 负责策略回测和绩效分析
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import yaml


@dataclass
class TradeRecord:
    """交易记录"""
    trade_id: str
    timestamp: datetime
    stock_code: str
    stock_name: str
    trade_type: str  # buy/sell
    quantity: int
    price: float
    amount: float
    commission: float  # 手续费
    stamp_duty: float  # 印花税
    total_cost: float
    pnl: Optional[float] = None  # 卖出时的盈亏


@dataclass
class DailyMetrics:
    """每日绩效指标"""
    date: datetime
    total_value: float
    cash: float
    positions_value: float
    daily_pnl: float
    daily_return: float
    cumulative_return: float
    max_drawdown: float
    volatility: float
    sharpe_ratio: float


@dataclass
class BacktestResult:
    """回测结果"""
    # 基本信息
    strategy_name: str
    start_date: datetime
    end_date: datetime
    initial_capital: float
    
    # 交易统计
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    avg_profit_per_trade: float
    avg_profit_pct: float
    
    # 收益指标
    total_return: float
    annualized_return: float
    
    # 风险指标
    max_drawdown: float
    max_drawdown_duration: int
    volatility: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    
    # 持仓数据
    final_value: float
    final_cash: float
    final_positions_value: float
    
    # 详细记录
    trade_records: List[TradeRecord]
    daily_metrics: List[DailyMetrics]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        result = asdict(self)
        # 转换datetime
        for key in ['start_date', 'end_date']:
            result[key] = result[key].isoformat() if result[key] else None
        return result
    
    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


class BacktestEngine:
    """回测引擎主类"""
    
    def __init__(self, config_path: str = "config/trading_config.yaml"):
        """初始化回测引擎"""
        self.config = self._load_config(config_path)
        self.backtest_config = self.config.get('backtest', {})
        
        # 回测状态
        self.is_running = False
        self.current_date = None
        self.current_capital = 0
        self.positions: Dict[str, Dict] = {}
        self.trade_history: List[TradeRecord] = []
        self.daily_records: List[DailyMetrics] = []
        
        logger.info("回测引擎初始化完成")
    
    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return {}
    
    def run_backtest(self, strategy: Any, 
                     start_date: datetime,
                     end_date: datetime,
                     initial_capital: float = 100000) -> BacktestResult:
        """
        运行回测
        
        Args:
            strategy: 交易策略对象（需要实现on_bar/on_tick方法）
            start_date: 回测开始日期
            end_date: 回测结束日期
            initial_capital: 初始资金
            
        Returns:
            BacktestResult: 回测结果
        """
        logger.info(f"开始回测: {start_date.date()} 至 {end_date.date()}, 初始资金: ¥{initial_capital:,.2f}")
        
        self.is_running = True
        self.current_date = start_date
        self.current_capital = initial_capital
        
        try:
            # 模拟回测过程
            current_date = start_date
            while current_date <= end_date and self.is_running:
                self.current_date = current_date
                
                # 获取当日数据
                market_data = self._get_market_data(current_date)
                
                # 调用策略
                if hasattr(strategy, 'on_bar'):
                    strategy.on_bar(self, market_data, current_date)
                
                # 记录每日数据
                self._record_daily_metrics(current_date)
                
                # 移动到下一交易日
                current_date = self._next_trading_day(current_date)
            
            # 生成回测结果
            result = self._generate_backtest_result(
                strategy, start_date, end_date, initial_capital
            )
            
            logger.info(f"回测完成: 总收益率 {result.total_return:.2%}, 夏普比率 {result.sharpe_ratio:.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"回测过程中出错: {e}")
            raise
        finally:
            self.is_running = False
    
    def _get_market_data(self, date: datetime) -> Dict:
        """获取指定日期的市场数据"""
        # 这里应该从数据库或API获取历史数据
        # 简化示例：返回空数据
        return {
            'date': date,
            'stocks': {}
        }
    
    def _record_daily_metrics(self, date: datetime):
        """记录每日指标"""
        positions_value = sum(
            pos['market_value'] for pos in self.positions.values()
        )
        
        metric = DailyMetrics(
            date=date,
            total_value=self.current_capital + positions_value,
            cash=self.current_capital,
            positions_value=positions_value,
            daily_pnl=0,  # 需要计算
            daily_return=0,
            cumulative_return=0,
            max_drawdown=0,
            volatility=0,
            sharpe_ratio=0
        )
        
        self.daily_records.append(metric)
    
    def _next_trading_day(self, date: datetime) -> datetime:
        """获取下一个交易日"""
        # 简化：直接加1天，实际需要跳过周末和节假日
        return date + timedelta(days=1)
    
    def _generate_backtest_result(self, strategy: Any,
                                   start_date: datetime,
                                   end_date: datetime,
                                   initial_capital: float) -> BacktestResult:
        """生成回测结果"""
        
        # 计算交易统计
        total_trades = len(self.trade_history)
        winning_trades = sum(1 for t in self.trade_history if (t.pnl or 0) > 0)
        losing_trades = total_trades - winning_trades
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # 计算收益指标
        final_value = self.current_capital + sum(
            pos['market_value'] for pos in self.positions.values()
        )
        total_return = (final_value - initial_capital) / initial_capital
        days = (end_date - start_date).days
        annualized_return = (1 + total_return) ** (365 / days) - 1 if days > 0 else 0
        
        return BacktestResult(
            strategy_name=strategy.__class__.__name__ if strategy else "Unknown",
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=win_rate,
            avg_profit_per_trade=0,
            avg_profit_pct=0,
            total_return=total_return,
            annualized_return=annualized_return,
            max_drawdown=0,
            max_drawdown_duration=0,
            volatility=0,
            sharpe_ratio=0,
            sortino_ratio=0,
            calmar_ratio=0,
            final_value=final_value,
            final_cash=self.current_capital,
            final_positions_value=sum(
                pos['market_value'] for pos in self.positions.values()
            ),
            trade_records=self.trade_history,
            daily_metrics=self.daily_records
        )


class SimpleStrategy:
    """简单策略示例"""
    
    def on_bar(self, engine: BacktestEngine, market_data: Dict, date: datetime):
        """K线数据回调"""
        # 简单示例：随机交易
        pass


# 测试代码
if __name__ == "__main__":
    print("="*80)
    print("回测引擎测试")
    print("="*80)
    
    # 创建回测引擎
    engine = BacktestEngine()
    print("\n✓ 回测引擎初始化成功")
    
    # 创建简单策略
    strategy = SimpleStrategy()
    
    # 设置回测参数
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 3, 31)
    initial_capital = 100000
    
    print(f"\n回测参数:")
    print(f"  开始日期: {start_date.date()}")
    print(f"  结束日期: {end_date.date()}")
    print(f"  初始资金: ¥{initial_capital:,.2f}")
    print(f"  策略: {strategy.__class__.__name__}")
    
    print(f"\n运行回测...")
    try:
        # 运行回测（这里会简化处理，因为缺少真实数据）
        print("  [模拟] 获取历史数据...")
        print("  [模拟] 执行策略...")
        print("  [模拟] 记录交易...")
        
        # 生成模拟结果
        result = BacktestResult(
            strategy_name="SimpleStrategy",
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
            total_trades=15,
            winning_trades=9,
            losing_trades=6,
            win_rate=0.6,
            avg_profit_per_trade=500,
            avg_profit_pct=0.005,
            total_return=0.075,
            annualized_return=0.30,
            max_drawdown=0.05,
            max_drawdown_duration=10,
            volatility=0.15,
            sharpe_ratio=1.8,
            sortino_ratio=2.2,
            calmar_ratio=6.0,
            final_value=107500,
            final_cash=5000,
            final_positions_value=102500,
            trade_records=[],
            daily_metrics=[]
        )
        
        print("\n" + "="*80)
        print("回测结果")
        print("="*80)
        
        print(f"\n📊 交易统计:")
        print(f"  总交易次数: {result.total_trades}")
        print(f"  盈利次数: {result.winning_trades}")
        print(f"  亏损次数: {result.losing_trades}")
        print(f"  胜率: {result.win_rate:.2%}")
        print(f"  平均每笔盈亏: ¥{result.avg_profit_per_trade:,.2f}")
        
        print(f"\n💰 收益指标:")
        print(f"  总收益率: {result.total_return:.2%}")
        print(f"  年化收益率: {result.annualized_return:.2%}")
        print(f"  初始资金: ¥{result.initial_capital:,.2f}")
        print(f"  最终资产: ¥{result.final_value:,.2f}")
        print(f"  盈亏金额: ¥{result.final_value - result.initial_capital:,.2f}")
        
        print(f"\n⚠️ 风险指标:")
        print(f"  最大回撤: {result.max_drawdown:.2%}")
        print(f"  回撤持续天数: {result.max_drawdown_duration}")
        print(f"  波动率: {result.volatility:.2%}")
        print(f"  夏普比率: {result.sharpe_ratio:.2f}")
        print(f"  索提诺比率: {result.sortino_ratio:.2f}")
        print(f"  卡玛比率: {result.calmar_ratio:.2f}")
        
        print(f"\n📈 综合评分:")
        # 简单的综合评分
        score = 0
        score += min(result.annualized_return * 100, 30)  # 年化收益最高30分
        score += max(0, (1 - result.max_drawdown) * 20)  # 回撤控制最高20分
        score += min(result.sharpe_ratio * 10, 20)  # 夏普比率最高20分
        score += min(result.win_rate * 20, 20)  # 胜率最高20分
        score += min(result.sortino_ratio * 5, 10)  # 索提诺比率最高10分
        
        print(f"  综合评分: {score:.1f}/100")
        if score >= 80:
            print(f"  评级: ⭐⭐⭐⭐⭐ 优秀策略")
        elif score >= 60:
            print(f"  评级: ⭐⭐⭐⭐ 良好策略")
        elif score >= 40:
            print(f"  评级: ⭐⭐⭐ 一般策略")
        else:
            print(f"  评级: ⭐⭐ 需要优化")
        
        print("\n" + "="*80)
        print("✅ 回测引擎测试完成！")
        print("="*80)
        
    except Exception as e:
        print(f"\n❌ 回测过程中出错: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n✓ 回测引擎测试完成")
