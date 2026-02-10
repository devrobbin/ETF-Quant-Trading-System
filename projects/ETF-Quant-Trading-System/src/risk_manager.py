#!/usr/bin/env python3
"""
风控管理模块 - 负责风险管理、止损止盈监控、仓位控制等
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from loguru import logger
import yaml


class RiskLevel(Enum):
    """风险等级"""
    LOW = "low"           # 低风险
    MEDIUM = "medium"      # 中风险
    HIGH = "high"         # 高风险
    CRITICAL = "critical"  # 极高风险


@dataclass
class RiskEvent:
    """风险事件"""
    event_id: str
    timestamp: datetime
    level: str              # low/medium/high/critical
    type: str               # stop_loss/take_profit/volatility/blacklist/etc
    stock_code: Optional[str]
    description: str
    suggested_action: str
    is_triggered: bool = False
    execution_time: Optional[datetime] = None
    execution_result: Optional[str] = None


@dataclass
class PositionRisk:
    """持仓风险数据"""
    stock_code: str
    stock_name: str
    quantity: int
    avg_cost: float
    current_price: float
    market_value: float
    
    # 盈亏
    unrealized_pnl: float          # 未实现盈亏
    unrealized_pnl_pct: float      # 未实现盈亏比例
    
    # 风险指标
    days_held: int                 # 持仓天数
    max_drawdown: float            # 最大回撤
    volatility: float              # 波动率
    
    # 风控状态
    stop_loss_price: Optional[float]
    take_profit_price: Optional[float]
    risk_level: str                # low/medium/high
    alerts: List[str]              # 风险预警列表


class RiskManager:
    """风控管理器主类"""
    
    def __init__(self, config_path: str = "config/trading_config.yaml"):
        """初始化风控管理器"""
        self.config = self._load_config(config_path)
        self.risk_config = self.config.get('risk_management', {})
        self.account_config = self.config.get('account', {})
        
        # 风控规则
        self.stop_loss_config = self.risk_config.get('stop_loss', {})
        self.take_profit_config = self.risk_config.get('take_profit', {})
        self.trailing_stop_config = self.risk_config.get('trailing_stop', {})
        self.volatility_config = self.risk_config.get('volatility_filter', {})
        self.blacklist_config = self.risk_config.get('blacklist', {})
        
        # 风险事件记录
        self.risk_events: List[RiskEvent] = []
        self.active_alerts: Dict[str, RiskEvent] = {}  # stock_code -> RiskEvent
        
        logger.info("风控管理器初始化完成")
    
    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return {}
    
    def check_position_risk(self, position: Dict, market_data: Dict) -> PositionRisk:
        """
        检查持仓风险
        
        Args:
            position: 持仓数据
            market_data: 市场数据
            
        Returns:
            PositionRisk: 持仓风险分析结果
        """
        try:
            stock_code = position['stock_code']
            stock_name = position.get('stock_name', stock_code)
            quantity = position['quantity']
            avg_cost = position['avg_cost']
            current_price = market_data.get('current_price', avg_cost)
            
            market_value = quantity * current_price
            unrealized_pnl = (current_price - avg_cost) * quantity
            unrealized_pnl_pct = (current_price - avg_cost) / avg_cost * 100 if avg_cost > 0 else 0
            
            # 计算风险等级
            risk_level = RiskLevel.LOW.value
            alerts = []
            
            # 检查止损
            if self.stop_loss_config.get('enable', False):
                stop_loss_pct = self.stop_loss_config.get('value', 5)
                if unrealized_pnl_pct <= -stop_loss_pct:
                    risk_level = RiskLevel.CRITICAL.value
                    alerts.append(f"亏损达到{abs(unrealized_pnl_pct):.2f}%，触发{stop_loss_pct}%止损线")
            
            # 检查止盈
            if self.take_profit_config.get('enable', False):
                take_profit_pct = self.take_profit_config.get('value', 10)
                if unrealized_pnl_pct >= take_profit_pct:
                    risk_level = RiskLevel.HIGH.value
                    alerts.append(f"盈利达到{unrealized_pnl_pct:.2f}%，建议考虑止盈")
            
            # 检查波动率
            if self.volatility_config.get('enable', False):
                daily_change = market_data.get('change_pct', 0)
                max_change = self.volatility_config.get('max_daily_change', 10)
                if abs(daily_change) >= max_change:
                    risk_level = RiskLevel.HIGH.value
                    alerts.append(f"今日涨跌幅{abs(daily_change):.2f}%超过{max_change}%，波动较大")
            
            # 计算止损止盈价格
            stop_loss_price = None
            take_profit_price = None
            
            if self.stop_loss_config.get('enable', False):
                stop_loss_pct = self.stop_loss_config.get('value', 5)
                stop_loss_price = avg_cost * (1 - stop_loss_pct / 100)
            
            if self.take_profit_config.get('enable', False):
                take_profit_pct = self.take_profit_config.get('value', 10)
                take_profit_price = avg_cost * (1 + take_profit_pct / 100)
            
            # 创建风险分析结果
            risk = PositionRisk(
                stock_code=stock_code,
                stock_name=stock_name,
                quantity=quantity,
                avg_cost=avg_cost,
                current_price=current_price,
                market_value=market_value,
                unrealized_pnl=unrealized_pnl,
                unrealized_pnl_pct=unrealized_pnl_pct,
                days_held=position.get('days_held', 0),
                max_drawdown=position.get('max_drawdown', 0),
                volatility=market_data.get('volatility', 0),
                stop_loss_price=stop_loss_price,
                take_profit_price=take_profit_price,
                risk_level=risk_level,
                alerts=alerts
            )
            
            logger.info(f"持仓风险检查完成: {stock_code}, 风险等级: {risk_level}, 预警: {len(alerts)}条")
            return risk
            
        except Exception as e:
            logger.error(f"检查持仓风险失败: {e}")
            return None
    
    def create_risk_event(self, level: str, event_type: str, 
                         stock_code: Optional[str], 
                         description: str,
                         suggested_action: str) -> RiskEvent:
        """创建风险事件"""
        event = RiskEvent(
            event_id=f"RISK_{datetime.now().strftime('%Y%m%d%H%M%S')}_{id(self)}",
            timestamp=datetime.now(),
            level=level,
            type=event_type,
            stock_code=stock_code,
            description=description,
            suggested_action=suggested_action
        )
        
        self.risk_events.append(event)
        
        if stock_code:
            self.active_alerts[stock_code] = event
        
        logger.warning(f"风险事件: [{level}] {description}")
        return event
    
    def check_blacklist(self, stock_code: str) -> Tuple[bool, Optional[str]]:
        """检查股票是否在黑名单中"""
        if not self.blacklist_config.get('enable', False):
            return True, None
        
        # 检查股票代码
        blacklisted_stocks = self.blacklist_config.get('stocks', [])
        if stock_code in blacklisted_stocks:
            return False, f"股票 {stock_code} 在黑名单中"
        
        # 这里可以扩展检查行业黑名单等
        
        return True, None
    
    def get_risk_report(self) -> Dict:
        """获取风险报告"""
        return {
            'timestamp': datetime.now().isoformat(),
            'total_events': len(self.risk_events),
            'critical_events': len([e for e in self.risk_events if e.level == 'critical']),
            'high_events': len([e for e in self.risk_events if e.level == 'high']),
            'active_alerts': len(self.active_alerts),
            'recent_events': [
                {
                    'id': e.event_id,
                    'timestamp': e.timestamp.isoformat(),
                    'level': e.level,
                    'type': e.type,
                    'description': e.description[:100]
                }
                for e in self.risk_events[-10:]  # 最近10条
            ]
        }


# 测试代码
if __name__ == "__main__":
    # 配置日志
    logger.add("logs/risk_manager.log", rotation="10 MB")
    
    # 创建风控管理器
    risk_manager = RiskManager()
    
    print("=" * 80)
    print("风控管理器测试")
    print("=" * 80)
    
    # 测试1：检查持仓风险
    print("\n1. 测试持仓风险检查")
    test_position = {
        'stock_code': '600519',
        'stock_name': '贵州茅台',
        'quantity': 100,
        'avg_cost': 1600.00,
        'days_held': 30
    }
    
    test_market_data = {
        'current_price': 1650.00,
        'change_pct': 3.12,
        'volatility': 0.25
    }
    
    risk = risk_manager.check_position_risk(test_position, test_market_data)
    
    if risk:
        print(f"   ✓ 风险检查完成")
        print(f"   - 风险等级: {risk.risk_level}")
        print(f"   - 盈亏: ¥{risk.unrealized_pnl:,.2f} ({risk.unrealized_pnl_pct:.2f}%)")
        print(f"   - 市值: ¥{risk.market_value:,.2f}")
        print(f"   - 预警: {len(risk.alerts)}条")
        for alert in risk.alerts:
            print(f"     • {alert}")
    
    # 测试2：黑名单检查
    print("\n2. 测试黑名单检查")
    is_allowed, reason = risk_manager.check_blacklist('600519')
    if is_allowed:
        print(f"   ✓ 股票600519 可以交易")
    else:
        print(f"   ✗ 股票600519 禁止交易: {reason}")
    
    # 测试3：创建风险事件
    print("\n3. 测试创建风险事件")
    event = risk_manager.create_risk_event(
        level='high',
        event_type='stop_loss',
        stock_code='600519',
        description='贵州茅台跌幅超过5%，触发止损线',
        suggested_action='建议立即卖出止损'
    )
    print(f"   ✓ 风险事件创建成功: {event.event_id}")
    print(f"   - 等级: {event.level}")
    print(f"   - 类型: {event.type}")
    print(f"   - 建议操作: {event.suggested_action}")
    
    # 测试4：获取风险报告
    print("\n4. 测试获取风险报告")
    report = risk_manager.get_risk_report()
    print(f"   ✓ 风险报告生成成功")
    print(f"   - 总事件数: {report['total_events']}")
    print(f"   - 严重事件: {report['critical_events']}")
    print(f"   - 高风险事件: {report['high_events']}")
    print(f"   - 活跃预警: {report['active_alerts']}")
    
    print("\n" + "=" * 80)
    print("风控管理器测试完成！")
    print("=" * 80)
