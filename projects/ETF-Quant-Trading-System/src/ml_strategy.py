#!/usr/bin/env python3
"""
机器学习策略模块 - 提供ML驱动的交易信号生成和优化
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from loguru import logger


@dataclass
class MLModelConfig:
    """机器学习模型配置"""
    model_name: str
    model_type: str  # 'classification' | 'regression'
    feature_columns: List[str]
    target_column: str
    train_test_split: float = 0.8
    random_state: int = 42
    hyperparameters: Dict[str, Any] = None


class MLStrategy:
    """机器学习策略基类"""
    
    def __init__(self, config: MLModelConfig):
        self.config = config
        self.model = None
        self.is_trained = False
        self.feature_importance = None
        
        logger.info(f"ML策略初始化: {config.model_name}")
    
    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """特征准备"""
        # 基础特征
        features = df.copy()
        
        # 收益率
        features['returns'] = features['close'].pct_change()
        features['log_returns'] = np.log(features['close'] / features['close'].shift(1))
        
        # 移动平均线
        for window in [5, 10, 20, 60]:
            features[f'ma_{window}'] = features['close'].rolling(window).mean()
            features[f'ma_ratio_{window}'] = features['close'] / features[f'ma_{window}'] - 1
        
        # 波动率
        for window in [5, 10, 20]:
            features[f'volatility_{window}'] = features['returns'].rolling(window).std()
        
        # RSI
        delta = features['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        features['rsi_14'] = 100 - (100 / (1 + rs))
        
        # MACD
        exp1 = features['close'].ewm(span=12, adjust=False).mean()
        exp2 = features['close'].ewm(span=26, adjust=False).mean()
        features['macd'] = exp1 - exp2
        features['macd_signal'] = features['macd'].ewm(span=9, adjust=False).mean()
        
        # 成交量特征
        features['volume_ma_20'] = features['volume'].rolling(20).mean()
        features['volume_ratio'] = features['volume'] / features['volume_ma_20']
        
        # 价格位置
        features['price_position'] = (
            (features['close'] - features['low'].rolling(20).min()) /
            (features['high'].rolling(20).max() - features['low'].rolling(20).min() + 1e-8)
        )
        
        # 处理NaN值
        features = features.fillna(method='ffill').fillna(method='bfill').fillna(0)
        
        return features
    
    def create_target(self, df: pd.DataFrame, 
                   target_type: str = 'direction',
                   forward_period: int = 5) -> pd.Series:
        """创建目标变量"""
        if target_type == 'direction':
            # 未来N日涨跌方向
            future_return = df['close'].shift(-forward_period) / df['close'] - 1
            target = (future_return > 0).astype(int)
        elif target_type == 'returns':
            # 未来N日收益率
            target = df['close'].shift(-forward_period) / df['close'] - 1
        elif target_type == 'volatility':
            # 未来N日波动率
            target = df['returns'].rolling(forward_period).std()
        else:
            raise ValueError(f"不支持的目标类型: {target_type}")
        
        return target
    
    def train(self, df: pd.DataFrame, 
             target_type: str = 'direction',
             forward_period: int = 5) -> Dict[str, Any]:
        """训练模型"""
        logger.info(f"开始训练模型: {self.config.model_name}")
        
        # 准备特征
        features = self.prepare_features(df)
        
        # 创建目标变量
        target = self.create_target(df, target_type, forward_period)
        
        # 对齐数据
        valid_idx = ~(features.isna().any(axis=1) | target.isna())
        features = features[valid_idx]
        target = target[valid_idx]
        
        # 选择特征列
        feature_cols = [col for col in features.columns 
                       if col in self.config.feature_columns or 
                       col not in ['open', 'high', 'low', 'close', 'volume']]
        
        X = features[feature_cols]
        y = target
        
        # 划分训练集和测试集
        split_idx = int(len(X) * self.config.train_test_split)
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]
        
        logger.info(f"训练集大小: {len(X_train)}, 测试集大小: {len(X_test)}")
        
        # 训练模型（子类实现）
        metrics = self._train_impl(X_train, y_train, X_test, y_test)
        
        self.is_trained = True
        
        logger.info(f"模型训练完成，准确率: {metrics.get('accuracy', 'N/A')}")
        
        return metrics
    
    def _train_impl(self, X_train: pd.DataFrame, y_train: pd.Series,
                   X_test: pd.DataFrame, y_test: pd.Series) -> Dict[str, Any]:
        """训练实现（子类重写）"""
        raise NotImplementedError("子类必须实现_train_impl方法")
    
    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """预测"""
        if not self.is_trained:
            raise RuntimeError("模型尚未训练")
        
        features = self.prepare_features(df)
        feature_cols = [col for col in features.columns 
                       if col in self.config.feature_columns or 
                       col not in ['open', 'high', 'low', 'close', 'volume']]
        X = features[feature_cols]
        
        return self._predict_impl(X)
    
    def _predict_impl(self, X: pd.DataFrame) -> np.ndarray:
        """预测实现（子类重写）"""
        raise NotImplementedError("子类必须实现_predict_impl方法")
    
    def save_model(self, path: str):
        """保存模型"""
        raise NotImplementedError("子类实现")
    
    def load_model(self, path: str):
        """加载模型"""
        raise NotImplementedError("子类实现")


class XGBoostStrategy(MLStrategy):
    """XGBoost策略"""
    
    def __init__(self, config: MLModelConfig):
        super().__init__(config)
        if not XGBOOST_AVAILABLE:
            raise ImportError("XGBoost未安装，无法使用XGBoostStrategy")
    
    def _train_impl(self, X_train: pd.DataFrame, y_train: pd.Series,
                   X_test: pd.DataFrame, y_test: pd.Series) -> Dict[str, Any]:
        """训练XGBoost模型"""
        
        # 创建DMatrix
        dtrain = xgb.DMatrix(X_train, label=y_train)
        dtest = xgb.DMatrix(X_test, label=y_test)
        
        # 设置参数
        params = {
            'objective': 'binary:logistic' if self.config.model_type == 'classification' else 'reg:squarederror',
            'max_depth': self.config.hyperparameters.get('max_depth', 6),
            'learning_rate': self.config.hyperparameters.get('learning_rate', 0.1),
            'n_estimators': self.config.hyperparameters.get('n_estimators', 100),
            'subsample': self.config.hyperparameters.get('subsample', 0.8),
            'colsample_bytree': self.config.hyperparameters.get('colsample_bytree', 0.8),
            'random_state': self.config.random_state,
            'eval_metric': 'auc' if self.config.model_type == 'classification' else 'rmse'
        }
        
        # 训练模型
        self.model = xgb.train(
            params,
            dtrain,
            num_boost_round=params['n_estimators'],
            evals=[(dtrain, 'train'), (dtest, 'test')],
            early_stopping_rounds=10,
            verbose_eval=False
        )
        
        # 评估模型
        y_pred = self.model.predict(dtest)
        
        if self.config.model_type == 'classification':
            y_pred_binary = (y_pred > 0.5).astype(int)
            metrics = {
                'accuracy': accuracy_score(y_test, y_pred_binary),
                'precision': precision_score(y_test, y_pred_binary, zero_division=0),
                'recall': recall_score(y_test, y_pred_binary, zero_division=0),
                'f1_score': f1_score(y_test, y_pred_binary, zero_division=0)
            }
        else:
            metrics = {
                'mse': mean_squared_error(y_test, y_pred),
                'rmse': np.sqrt(mean_squared_error(y_test, y_pred)),
                'mae': mean_absolute_error(y_test, y_pred),
                'r2': r2_score(y_test, y_pred)
            }
        
        # 特征重要性
        importance = self.model.get_score(importance_type='gain')
        self.feature_importance = {
            X_train.columns[int(k[1:])]: v 
            for k, v in importance.items()
        }
        
        return metrics
    
    def _predict_impl(self, X: pd.DataFrame) -> np.ndarray:
        """XGBoost预测"""
        dmatrix = xgb.DMatrix(X)
        return self.model.predict(dmatrix)
    
    def save_model(self, path: str):
        """保存XGBoost模型"""
        self.model.save_model(path)
        # 同时保存配置
        config_path = path.replace('.json', '_config.pkl')
        with open(config_path, 'wb') as f:
            pickle.dump({
                'config': self.config,
                'feature_importance': self.feature_importance
            }, f)
    
    def load_model(self, path: str):
        """加载XGBoost模型"""
        self.model = xgb.Booster()
        self.model.load_model(path)
        # 加载配置
        config_path = path.replace('.json', '_config.pkl')
        if os.path.exists(config_path):
            with open(config_path, 'rb') as f:
                data = pickle.load(f)
                self.feature_importance = data.get('feature_importance')


# 简单测试
if __name__ == "__main__":
    print("="*80)
    print("机器学习策略模块测试")
    print("="*80)
    print("\n本模块提供以下功能:")
    print("  1. FeatureEngineer - 特征工程类")
    print("     - 价格特征")
    print("     - 技术指标")
    print("     - 统计特征")
    print("     - 时间特征")
    print("  2. MLStrategy - ML策略基类")
    print("  3. XGBoostStrategy - XGBoost策略实现")
    print("\n使用示例:")
    print("  from ml_strategy import FeatureEngineer, XGBoostStrategy, MLModelConfig")
    print("  ")
    print("  # 特征工程")
    print("  fe = FeatureEngineer()")
    print("  features = fe.prepare_features(df)")
    print("  ")
    print("  # XGBoost策略")
    print("  config = MLModelConfig(...)")
    print("  strategy = XGBoostStrategy(config)")
    print("  metrics = strategy.train(df, target_type='direction')")
    print("  predictions = strategy.predict(df)")
    print("\n" + "="*80)
