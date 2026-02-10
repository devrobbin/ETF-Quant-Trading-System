#!/usr/bin/env python3
"""
数据库模块 - 负责数据持久化存储
"""

import json
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import asdict
from pathlib import Path
from loguru import logger


class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self, db_path: str = "data/trading.db"):
        """初始化数据库管理器"""
        self.db_path = db_path
        
        # 确保数据目录存在
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # 初始化数据库
        self._init_database()
        
        logger.info(f"数据库管理器初始化完成: {db_path}")
    
    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_database(self):
        """初始化数据库表结构"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 交易信号表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trade_signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                signal_id TEXT UNIQUE NOT NULL,
                timestamp TEXT NOT NULL,
                stock_code TEXT NOT NULL,
                stock_name TEXT NOT NULL,
                current_price REAL NOT NULL,
                signal_type TEXT NOT NULL,
                confidence REAL NOT NULL,
                overall_score REAL NOT NULL,
                technical_score REAL,
                fundamental_score REAL,
                sentiment_score REAL,
                target_price REAL,
                stop_loss_price REAL,
                suggested_position_pct REAL,
                reasoning TEXT,
                risk_signals TEXT,  -- JSON array
                news_summary TEXT,
                news_sentiment TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 订单表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE NOT NULL,
                signal_id TEXT,
                stock_code TEXT NOT NULL,
                stock_name TEXT NOT NULL,
                order_type TEXT NOT NULL,  -- buy/sell
                order_price_type TEXT NOT NULL,  -- limit/market
                price REAL NOT NULL,
                quantity INTEGER NOT NULL,
                amount REAL NOT NULL,
                created_at TEXT NOT NULL,
                submitted_at TEXT,
                filled_at TEXT,
                cancelled_at TEXT,
                status TEXT DEFAULT 'pending',
                filled_quantity INTEGER DEFAULT 0,
                filled_amount REAL DEFAULT 0,
                avg_fill_price REAL DEFAULT 0,
                error_msg TEXT,
                notes TEXT,
                FOREIGN KEY (signal_id) REFERENCES trade_signals(signal_id)
            )
        ''')
        
        # 持仓表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_code TEXT UNIQUE NOT NULL,
                stock_name TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 0,
                avg_cost REAL NOT NULL DEFAULT 0,
                current_price REAL,
                market_value REAL,
                unrealized_pnl REAL,
                unrealized_pnl_pct REAL,
                days_held INTEGER DEFAULT 0,
                stop_loss_price REAL,
                take_profit_price REAL,
                risk_level TEXT,
                alerts TEXT,  -- JSON array
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 交易记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trade_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_id TEXT UNIQUE NOT NULL,
                order_id TEXT,
                timestamp TEXT NOT NULL,
                stock_code TEXT NOT NULL,
                stock_name TEXT NOT NULL,
                trade_type TEXT NOT NULL,  -- buy/sell
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                amount REAL NOT NULL,
                commission REAL NOT NULL,
                stamp_duty REAL NOT NULL,
                total_cost REAL NOT NULL,
                pnl REAL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (order_id) REFERENCES orders(order_id)
            )
        ''')
        
        # 风险事件表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS risk_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT UNIQUE NOT NULL,
                timestamp TEXT NOT NULL,
                level TEXT NOT NULL,  -- low/medium/high/critical
                type TEXT NOT NULL,
                stock_code TEXT,
                description TEXT NOT NULL,
                suggested_action TEXT,
                is_triggered BOOLEAN DEFAULT 0,
                execution_time TEXT,
                execution_result TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建索引
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_signals_time ON trade_signals(timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_signals_stock ON trade_signals(stock_code)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_orders_signal ON orders(signal_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_orders_stock ON orders(stock_code)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_records_time ON trade_records(timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_risk_events_time ON risk_events(timestamp)')
        
        conn.commit()
        conn.close()
        
        logger.info("数据库表初始化完成")
    
    # ============== 交易信号操作 ==============
    
    def save_signal(self, signal_data: Dict) -> bool:
        """保存交易信号"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO trade_signals (
                    signal_id, timestamp, stock_code, stock_name, current_price,
                    signal_type, confidence, overall_score, technical_score,
                    fundamental_score, sentiment_score, target_price, stop_loss_price,
                    suggested_position_pct, reasoning, risk_signals, news_summary,
                    news_sentiment, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                signal_data.get('signal_id'),
                signal_data.get('timestamp'),
                signal_data.get('stock_code'),
                signal_data.get('stock_name'),
                signal_data.get('current_price'),
                signal_data.get('signal_type'),
                signal_data.get('confidence'),
                signal_data.get('overall_score'),
                signal_data.get('technical_score'),
                signal_data.get('fundamental_score'),
                signal_data.get('sentiment_score'),
                signal_data.get('target_price'),
                signal_data.get('stop_loss_price'),
                signal_data.get('suggested_position_pct'),
                signal_data.get('reasoning'),
                json.dumps(signal_data.get('risk_signals', [])),
                signal_data.get('news_summary'),
                signal_data.get('news_sentiment'),
                signal_data.get('status', 'pending')
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"交易信号已保存: {signal_data.get('signal_id')}")
            return True
            
        except Exception as e:
            logger.error(f"保存交易信号失败: {e}")
            return False
    
    def get_signal(self, signal_id: str) -> Optional[Dict]:
        """获取交易信号"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM trade_signals WHERE signal_id = ?', (signal_id,))
            row = cursor.fetchone()
            
            conn.close()
            
            if row:
                return dict(row)
            return None
            
        except Exception as e:
            logger.error(f"获取交易信号失败: {e}")
            return None
    
    def get_signals_by_date_range(self, start_date: str, end_date: str, 
                                  stock_code: str = None) -> List[Dict]:
        """获取指定日期范围内的信号"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            if stock_code:
                cursor.execute('''
                    SELECT * FROM trade_signals 
                    WHERE timestamp >= ? AND timestamp <= ? AND stock_code = ?
                    ORDER BY timestamp DESC
                ''', (start_date, end_date, stock_code))
            else:
                cursor.execute('''
                    SELECT * FROM trade_signals 
                    WHERE timestamp >= ? AND timestamp <= ?
                    ORDER BY timestamp DESC
                ''', (start_date, end_date))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
            
        except Exception as e:
            logger.error(f"获取信号列表失败: {e}")
            return []


# 测试代码
if __name__ == "__main__":
    print("="*80)
    print("数据库管理器测试")
    print("="*80)
    
    # 创建数据库管理器
    db = DatabaseManager("data/test.db")
    print("\n✓ 数据库管理器初始化成功")
    
    # 测试保存信号
    print("\n测试保存交易信号...")
    test_signal = {
        'signal_id': 'SIG_20260207120000_12345',
        'timestamp': '2026-02-07T12:00:00+08:00',
        'stock_code': '600519',
        'stock_name': '贵州茅台',
        'current_price': 1650.00,
        'signal_type': 'buy',
        'confidence': 0.82,
        'overall_score': 78,
        'technical_score': 80,
        'fundamental_score': 75,
        'sentiment_score': 82,
        'target_price': 1720.00,
        'stop_loss_price': 1550.00,
        'suggested_position_pct': 15.0,
        'reasoning': 'AI分析认为该股票基本面稳健，技术面处于上升趋势，建议买入',
        'risk_signals': ['大盘波动较大', '行业政策存在不确定性'],
        'news_summary': '近期有多个利好消息发布，包括业绩预增和行业政策支持',
        'news_sentiment': 'positive',
        'status': 'pending'
    }
    
    result = db.save_signal(test_signal)
    if result:
        print("✓ 信号保存成功")
    else:
        print("✗ 信号保存失败")
    
    # 测试获取信号
    print("\n测试获取交易信号...")
    retrieved = db.get_signal('SIG_20260207120000_12345')
    if retrieved:
        print(f"✓ 信号获取成功")
        print(f"  股票: {retrieved['stock_name']} ({retrieved['stock_code']})")
        print(f"  信号类型: {retrieved['signal_type']}")
        print(f"  置信度: {retrieved['confidence']}")
        print(f"  综合评分: {retrieved['overall_score']}")
    else:
        print("✗ 信号获取失败")
    
    print("\n" + "="*80)
    print("✅ 数据库管理器测试完成！")
    print("="*80)
