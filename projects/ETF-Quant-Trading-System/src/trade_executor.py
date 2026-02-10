#!/usr/bin/env python3
"""
交易执行模块 - 负责执行交易信号（模拟盘/实盘）
"""

import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
from loguru import logger
import yaml


class OrderStatus(Enum):
    """订单状态"""
    PENDING = "pending"           # 待提交
    SUBMITTED = "submitted"       # 已提交
    PARTIAL_FILLED = "partial_filled"  # 部分成交
    FILLED = "filled"            # 全部成交
    CANCELLED = "cancelled"       # 已撤单
    REJECTED = "rejected"        # 被拒绝
    EXPIRED = "expired"          # 已过期


@dataclass
class Order:
    """订单数据结构"""
    order_id: str
    signal_id: str
    stock_code: str
    stock_name: str
    
    # 订单参数
    order_type: str           # buy/sell
    order_price_type: str      # limit/market
    price: float
    quantity: int
    amount: float
    
    # 时间戳
    created_at: datetime
    submitted_at: Optional[datetime] = None
    filled_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    
    # 成交信息
    status: str = "pending"
    filled_quantity: int = 0
    filled_amount: float = 0.0
    avg_fill_price: float = 0.0
    
    # 错误信息
    error_msg: Optional[str] = None
    
    # 额外信息
    notes: str = ""
    
    def __post_init__(self):
        if not self.order_id:
            self.order_id = f"ORD_{datetime.now().strftime('%Y%m%d%H%M%S')}_{id(self)}"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        result = asdict(self)
        # 转换datetime
        for key in ['created_at', 'submitted_at', 'filled_at', 'cancelled_at']:
            if result[key]:
                result[key] = result[key].isoformat()
        return result
    
    def fill(self, quantity: int, price: float):
        """部分或全部成交"""
        self.filled_quantity += quantity
        self.filled_amount += quantity * price
        
        if self.filled_quantity >= self.quantity:
            self.status = OrderStatus.FILLED.value
            self.filled_at = datetime.now()
        else:
            self.status = OrderStatus.PARTIAL_FILLED.value
        
        # 计算平均成交价
        if self.filled_quantity > 0:
            self.avg_fill_price = self.filled_amount / self.filled_quantity
    
    def cancel(self, reason: str = ""):
        """撤单"""
        if self.status in [OrderStatus.PENDING.value, OrderStatus.SUBMITTED.value, 
                          OrderStatus.PARTIAL_FILLED.value]:
            self.status = OrderStatus.CANCELLED.value
            self.cancelled_at = datetime.now()
            self.notes = reason
            logger.info(f"订单 {self.order_id} 已撤单: {reason}")


class PaperTradingAccount:
    """模拟盘账户"""
    
    def __init__(self, initial_capital: float = 100000):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.positions: Dict[str, Dict] = {}  # {stock_code: {quantity, avg_cost, current_value}}
        self.orders: List[Order] = []
        self.trades_history: List[Dict] = []
        
    def get_total_value(self) -> float:
        """获取总资产"""
        positions_value = sum(
            pos['current_value'] for pos in self.positions.values()
        )
        return self.cash + positions_value
    
    def get_return_pct(self) -> float:
        """获取收益率"""
        return (self.get_total_value() - self.initial_capital) / self.initial_capital * 100


class TradeExecutor:
    """交易执行器主类"""
    
    def __init__(self, config_path: str = "config/trading_config.yaml"):
        """初始化交易执行器"""
        self.config = self._load_config(config_path)
        self.mode = self.config.get('mode', 'paper_trading')
        
        # 模拟盘账户
        initial_capital = self.config.get('account', {}).get('initial_capital', 100000)
        self.paper_account = PaperTradingAccount(initial_capital)
        
        # 订单管理
        self.pending_orders: Dict[str, Order] = {}
        self.executed_orders: List[Order] = []
        
        # 交易执行配置
        self.execution_config = self.config.get('execution', {})
        
        logger.info(f"交易执行器初始化完成，模式: {self.mode}")
    
    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return {}
    
    def execute_signal(self, signal: Any) -> Optional[Order]:
        """
        执行交易信号
        
        Args:
            signal: 交易信号对象
            
        Returns:
            Order: 创建的订单对象
        """
        try:
            # 检查信号类型
            if signal.signal_type not in ['buy', 'sell', 'strong_buy', 'strong_sell']:
                logger.info(f"信号类型为 {signal.signal_type}，无需执行交易")
                return None
            
            # 确定买卖方向
            is_buy = signal.signal_type in ['buy', 'strong_buy']
            
            # 计算交易数量
            if is_buy:
                # 买入：根据建议仓位计算
                position_pct = signal.suggested_position_pct / 100
                available_cash = self.paper_account.cash * position_pct
                # 考虑预留现金
                reserve_pct = self.config.get('account', {}).get('reserve_cash_pct', 10) / 100
                available_cash = available_cash * (1 - reserve_pct)
                
                quantity = int(available_cash / signal.current_price / 100) * 100  # 100股为单位
                
                if quantity < 100:
                    logger.warning(f"可用资金不足，无法买入 {signal.stock_code}")
                    return None
            else:
                # 卖出：检查持仓
                position = self.paper_account.positions.get(signal.stock_code)
                if not position or position['quantity'] < 100:
                    logger.warning(f"没有 {signal.stock_code} 的持仓或持仓不足，无法卖出")
                    return None
                quantity = position['quantity']
            
            # 计算交易金额
            amount = quantity * signal.current_price
            
            # 确定订单类型和价格
            order_price_type = signal.order_type if signal.order_type in ['limit', 'market'] else 'limit'
            
            if order_price_type == 'limit' and signal.target_price:
                price = signal.target_price
            else:
                # 限价单使用当前价加减偏移
                offset_pct = self.execution_config.get('limit_price_offset', 0.1) / 100
                if is_buy:
                    price = signal.current_price * (1 + offset_pct)  # 买入加价
                else:
                    price = signal.current_price * (1 - offset_pct)  # 卖出减价
            
            # 创建订单
            order = Order(
                order_id="",
                signal_id=signal.signal_id,
                stock_code=signal.stock_code,
                stock_name=signal.stock_name,
                order_type='buy' if is_buy else 'sell',
                order_price_type=order_price_type,
                price=price,
                quantity=quantity,
                amount=amount,
                created_at=datetime.now(),
                notes=f"AI置信度: {signal.confidence:.2%}, 综合评分: {signal.overall_score}"
            )
            
            # 保存到待处理订单
            self.pending_orders[order.order_id] = order
            
            logger.info(f"创建订单成功: {order.order_id} - {order.stock_code} {order.order_type} {order.quantity}股 @ ¥{order.price:.2f}")
            
            # 如果是模拟盘，立即模拟成交
            if self.mode == 'paper_trading':
                self._simulate_execution(order, signal.current_price)
            
            return order
            
        except Exception as e:
            logger.error(f"执行交易信号失败: {e}")
            return None
    
    def _simulate_execution(self, order: Order, market_price: float):
        """模拟执行订单"""
        try:
            # 模拟延迟（100ms-500ms）
            import random
            time.sleep(random.uniform(0.1, 0.5))
            
            # 模拟成交（假设全部成交）
            order.fill(order.quantity, market_price)
            order.status = OrderStatus.FILLED.value
            order.filled_at = datetime.now()
            
            # 更新模拟账户
            if order.order_type == 'buy':
                # 买入：减少现金，增加持仓
                self.paper_account.cash -= order.filled_amount
                
                if order.stock_code not in self.paper_account.positions:
                    self.paper_account.positions[order.stock_code] = {
                        'quantity': 0,
                        'avg_cost': 0,
                        'current_value': 0
                    }
                
                position = self.paper_account.positions[order.stock_code]
                # 更新平均成本
                total_cost = position['quantity'] * position['avg_cost'] + order.filled_amount
                position['quantity'] += order.quantity
                position['avg_cost'] = total_cost / position['quantity']
                position['current_value'] = position['quantity'] * market_price
                
            else:
                # 卖出：增加现金，减少持仓
                self.paper_account.cash += order.filled_amount
                
                position = self.paper_account.positions.get(order.stock_code)
                if position:
                    position['quantity'] -= order.quantity
                    position['current_value'] = position['quantity'] * market_price
                    
                    if position['quantity'] <= 0:
                        del self.paper_account.positions[order.stock_code]
            
            # 记录交易历史
            self.paper_account.trades_history.append({
                'order_id': order.order_id,
                'timestamp': order.filled_at.isoformat(),
                'stock_code': order.stock_code,
                'stock_name': order.stock_name,
                'order_type': order.order_type,
                'quantity': order.quantity,
                'price': order.avg_fill_price,
                'amount': order.filled_amount
            })
            
            # 从待处理订单移到已执行订单
            if order.order_id in self.pending_orders:
                del self.pending_orders[order.order_id]
            self.executed_orders.append(order)
            
            logger.info(f"模拟成交完成: {order.order_id} - {order.stock_code} {order.order_type} {order.quantity}股 @ ¥{order.avg_fill_price:.2f}, 金额: ¥{order.filled_amount:,.2f}")
            logger.info(f"模拟账户状态: 现金=¥{self.paper_account.cash:,.2f}, 总资产=¥{self.paper_account.get_total_value():,.2f}, 收益率={self.paper_account.get_return_pct():.2f}%")
            
        except Exception as e:
            logger.error(f"模拟执行订单失败: {e}")
    
    def get_account_summary(self) -> Dict:
        """获取账户摘要"""
        return {
            'mode': self.mode,
            'initial_capital': self.paper_account.initial_capital,
            'cash': self.paper_account.cash,
            'positions_value': sum(pos['current_value'] for pos in self.paper_account.positions.values()),
            'total_value': self.paper_account.get_total_value(),
            'return_pct': self.paper_account.get_return_pct(),
            'positions_count': len(self.paper_account.positions),
            'pending_orders': len(self.pending_orders),
            'executed_orders': len(self.executed_orders)
        }


# 测试代码
if __name__ == "__main__":
    # 配置日志
    logger.add("logs/trade_executor.log", rotation="10 MB")
    
    # 创建交易执行器
    executor = TradeExecutor()
    
    # 模拟交易信号
    from dataclasses import dataclass
    
    @dataclass
    class MockSignal:
        signal_id: str = "SIG_20260207120000_12345"
        stock_code: str = "600519"
        stock_name: str = "贵州茅台"
        current_price: float = 1650.00
        signal_type: str = "buy"
        confidence: float = 0.82
        overall_score: float = 78
        suggested_position_pct: float = 15.0
        order_type: str = "limit"
        target_price: float = 1680.00
        stop_loss_price: float = 1550.00
        reasoning: "AI分析认为该股票基本面稳健，技术面处于上升趋势，建议买入"
        risk_signals: ["大盘波动较大"]
    
    mock_signal = MockSignal()
    
    print("=" * 80)
    print("测试交易执行器 - 模拟盘模式")
    print("=" * 80)
    
    # 执行买入信号
    print(f"\n1. 执行买入信号: {mock_signal.stock_code} {mock_signal.stock_name}")
    order = executor.execute_signal(mock_signal)
    
    if order:
        print(f"   ✓ 订单创建成功: {order.order_id}")
        print(f"   - 类型: {order.order_type}")
        print(f"   - 数量: {order.quantity}股")
        print(f"   - 价格: ¥{order.price:.2f}")
        print(f"   - 金额: ¥{order.amount:,.2f}")
        print(f"   - 状态: {order.status}")
    
    # 查看账户状态
    print("\n2. 模拟盘账户状态:")
    summary = executor.get_account_summary()
    print(f"   - 初始资金: ¥{summary['initial_capital']:,.2f}")
    print(f"   - 现金余额: ¥{summary['cash']:,.2f}")
    print(f"   - 持仓市值: ¥{summary['positions_value']:,.2f}")
    print(f"   - 总资产: ¥{summary['total_value']:,.2f}")
    print(f"   - 收益率: {summary['return_pct']:.2f}%")
    print(f"   - 持仓数量: {summary['positions_count']}")
    print(f"   - 待处理订单: {summary['pending_orders']}")
    print(f"   - 已完成订单: {summary['executed_orders']}")
    
    # 查看持仓详情
    if executor.paper_account.positions:
        print("\n3. 持仓详情:")
        for code, pos in executor.paper_account.positions.items():
            print(f"   - {code}: {pos['quantity']}股, 均价¥{pos['avg_cost']:.2f}, 市值¥{pos['current_value']:,.2f}")
    
    print("\n" + "=" * 80)
    print("测试完成！")
    print("=" * 80)
