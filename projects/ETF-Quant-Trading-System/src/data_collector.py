#!/usr/bin/env python3
"""
数据采集模块 - 负责从多个数据源获取A股数据
"""

import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from loguru import logger

import akshare as ak
import pandas as pd
import yaml


@dataclass
class StockData:
    """股票数据结构"""
    code: str
    name: str
    current_price: float
    open_price: float
    high_price: float
    low_price: float
    volume: int
    turnover: float
    amplitude: float
    change_pct: float
    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    market_cap: Optional[float] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


@dataclass
class NewsData:
    """新闻数据结构"""
    title: str
    content: str
    source: str
    publish_time: datetime
    sentiment: Optional[str] = None  # positive, negative, neutral
    related_stocks: List[str] = None
    
    def __post_init__(self):
        if self.related_stocks is None:
            self.related_stocks = []


class DataCollector:
    """数据采集器主类"""
    
    def __init__(self, config_path: str = "config/trading_config.yaml"):
        """初始化数据采集器"""
        self.config = self._load_config(config_path)
        self.data_sources = self.config.get('data_sources', {})
        self.akshare_config = self.data_sources.get('akshare', {})
        
        # 设置API延迟
        self.api_delay_ms = self.akshare_config.get('delay_ms', 100)
        
        logger.info("数据采集器初始化完成")
    
    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return {}
    
    def _sleep_between_requests(self):
        """请求间隔，避免API限流"""
        time.sleep(self.api_delay_ms / 1000)
    
    def get_real_time_quotes(self, stock_codes: List[str]) -> Dict[str, StockData]:
        """
        获取实时行情数据
        
        Args:
            stock_codes: 股票代码列表（如 ['600519', '000858']）
            
        Returns:
            Dict[str, StockData]: 股票代码到数据的映射
        """
        result = {}
        
        try:
            # 分批获取，避免API限流
            batch_size = 10
            for i in range(0, len(stock_codes), batch_size):
                batch = stock_codes[i:i + batch_size]
                
                for code in batch:
                    try:
                        # 获取实时行情
                        df = ak.stock_zh_a_spot_em()
                        stock_info = df[df['代码'] == code]
                        
                        if stock_info.empty:
                            logger.warning(f"未找到股票 {code} 的数据")
                            continue
                        
                        row = stock_info.iloc[0]
                        
                        stock_data = StockData(
                            code=code,
                            name=row.get('名称', ''),
                            current_price=float(row.get('最新价', 0)),
                            open_price=float(row.get('今开', 0)),
                            high_price=float(row.get('最高', 0)),
                            low_price=float(row.get('最低', 0)),
                            volume=int(row.get('成交量', 0)),
                            turnover=float(row.get('成交额', 0)),
                            amplitude=float(row.get('振幅', 0)),
                            change_pct=float(row.get('涨跌幅', 0)),
                            pe_ratio=float(row.get('市盈率-动态', 0)) if pd.notna(row.get('市盈率-动态')) else None,
                            pb_ratio=float(row.get('市净率', 0)) if pd.notna(row.get('市净率')) else None,
                            market_cap=float(row.get('总市值', 0)) if pd.notna(row.get('总市值')) else None,
                        )
                        
                        result[code] = stock_data
                        logger.debug(f"成功获取 {code} 数据")
                        
                    except Exception as e:
                        logger.error(f"获取股票 {code} 数据失败: {e}")
                    
                    self._sleep_between_requests()
                    
        except Exception as e:
            logger.error(f"获取实时行情失败: {e}")
        
        logger.info(f"成功获取 {len(result)} 只股票的实时数据")
        return result
    
    def get_historical_data(self, stock_code: str, period: str = "daily", 
                           start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """
        获取历史行情数据
        
        Args:
            stock_code: 股票代码
            period: 周期（daily/weekly/monthly）
            start_date: 开始日期（YYYYMMDD）
            end_date: 结束日期（YYYYMMDD）
            
        Returns:
            pd.DataFrame: 历史数据
        """
        try:
            if start_date is None:
                start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
            if end_date is None:
                end_date = datetime.now().strftime('%Y%m%d')
            
            df = ak.stock_zh_a_hist(
                symbol=stock_code,
                period=period,
                start_date=start_date,
                end_date=end_date,
                adjust="qfq"  # 前复权
            )
            
            logger.info(f"成功获取 {stock_code} 历史数据，共 {len(df)} 条")
            return df
            
        except Exception as e:
            logger.error(f"获取历史数据失败: {e}")
            return pd.DataFrame()
    
    def get_news_data(self, stock_code: str = None, limit: int = 20) -> List[NewsData]:
        """
        获取财经新闻数据
        
        Args:
            stock_code: 股票代码（可选，获取个股相关新闻）
            limit: 获取条数
            
        Returns:
            List[NewsData]: 新闻列表
        """
        news_list = []
        
        try:
            if stock_code:
                # 获取个股新闻
                df = ak.stock_news_em(symbol=stock_code)
            else:
                # 获取财经要闻
                df = ak.stock_news_main_cx()
            
            for _, row in df.head(limit).iterrows():
                news = NewsData(
                    title=row.get('title', ''),
                    content=row.get('content', row.get('title', '')),
                    source=row.get('source', '未知'),
                    publish_time=pd.to_datetime(row.get('datetime', datetime.now())),
                    related_stocks=[stock_code] if stock_code else []
                )
                news_list.append(news)
                
            logger.info(f"成功获取 {len(news_list)} 条新闻")
            
        except Exception as e:
            logger.error(f"获取新闻数据失败: {e}")
        
        return news_list
    
    def get_market_overview(self) -> Dict[str, Any]:
        """
        获取市场整体概况
        
        Returns:
            Dict: 市场概况数据
        """
        try:
            # 获取大盘指数
            indices = {
                "sh000001": "上证指数",
                "sz399001": "深证成指", 
                "sz399006": "创业板指",
                "sh000300": "沪深300",
                "sh000016": "上证50"
            }
            
            overview = {
                "timestamp": datetime.now().isoformat(),
                "indices": {},
                "market_sentiment": "neutral"
            }
            
            # 这里可以添加获取指数数据的逻辑
            # 由于需要避免过多API调用，实际使用时按需获取
            
            return overview
            
        except Exception as e:
            logger.error(f"获取市场概况失败: {e}")
            return {}


# 测试代码
if __name__ == "__main__":
    # 配置日志
    logger.add("logs/data_collector.log", rotation="10 MB", retention="30 days")
    
    # 创建数据采集器实例
    collector = DataCollector()
    
    # 测试获取实时行情
    test_stocks = ["600519", "000858", "601318"]
    quotes = collector.get_real_time_quotes(test_stocks)
    
    for code, data in quotes.items():
        print(f"\n股票: {data.name} ({code})")
        print(f"  当前价: {data.current_price}")
        print(f"  涨跌幅: {data.change_pct}%")
        print(f"  成交量: {data.volume}")
    
    # 测试获取历史数据
    hist_data = collector.get_historical_data("600519", days=5)
    print(f"\n历史数据条数: {len(hist_data)}")
    
    # 测试获取新闻
    news = collector.get_news_data("600519", limit=3)
    print(f"\n新闻条数: {len(news)}")
    for n in news:
        print(f"  - {n.title[:30]}... ({n.source})")
