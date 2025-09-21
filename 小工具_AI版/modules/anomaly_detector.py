#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
异常检测器模块
负责检测家用电器的能耗异常
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """异常检测器类"""
    
    def __init__(self, config):
        """
        初始化异常检测器
        
        Args:
            config (Config): 配置对象
        """
        self.config = config
        self.detection_method = config.get_detection_method()
        self.detection_params = config.get_detection_params()
        self.window_size = self.detection_params.get('window_size', 24)
        self.z_threshold = self.detection_params.get('z_threshold', 3.0)
        self.iqr_factor = self.detection_params.get('iqr_factor', 1.5)
        self.min_anomaly_duration = self.detection_params.get('min_anomaly_duration', 2)
        self.smooth_factor = self.detection_params.get('smooth_factor', 0.2)
        
        # 获取电器配置
        self.appliance_configs = config.get('appliance', 'models', {})
        
        # 验证检测方法
        self.valid_methods = ['zscore', 'iqr', 'threshold', 'moving_average', 'all']
        if self.detection_method not in self.valid_methods:
            logger.warning(f"不支持的检测方法: {self.detection_method}，将使用zscore方法")
            self.detection_method = 'zscore'
    
    def detect_anomalies(self, data):
        """
        检测数据中的异常
        
        Args:
            data (pandas.DataFrame): 要检测的数据
        
        Returns:
            pandas.DataFrame: 包含异常标记和类型的数据
        """
        if data.empty:
            logger.warning("没有数据可供检测")
            return pd.DataFrame()
        
        # 创建结果数据框
        results = data.copy()
        
        # 检查并处理重复索引
        if results.index.duplicated().any():
            duplicate_count = results.index.duplicated().sum()
            logger.warning(f"发现 {duplicate_count} 个重复索引，这可能导致reindex错误")
            # 重置索引以移除重复值
            results = results.reset_index(drop=True)
            logger.info("已重置索引以移除重复值")
            
        results['anomaly'] = False
        results['anomaly_type'] = 'normal'
        results['anomaly_score'] = 0.0
        
        # 根据检测方法执行异常检测
        if self.detection_method == 'all':
            # 使用所有方法进行检测，取并集
            zscore_anomalies = self._detect_with_zscore(data.copy())
            iqr_anomalies = self._detect_with_iqr(data.copy())
            threshold_anomalies = self._detect_with_threshold(data.copy())
            ma_anomalies = self._detect_with_moving_average(data.copy())
            
            # 合并所有异常检测结果
            results['anomaly'] = (zscore_anomalies['anomaly'] | 
                                 iqr_anomalies['anomaly'] | 
                                 threshold_anomalies['anomaly'] | 
                                 ma_anomalies['anomaly'])
            
            # 确定异常类型
            results.loc[results['anomaly'], 'anomaly_type'] = 'multi_method'
        else:
            # 使用单一方法检测
            if self.detection_method == 'zscore':
                results = self._detect_with_zscore(results)
            elif self.detection_method == 'iqr':
                results = self._detect_with_iqr(results)
            elif self.detection_method == 'threshold':
                results = self._detect_with_threshold(results)
            elif self.detection_method == 'moving_average':
                results = self._detect_with_moving_average(results)
        
        # 过滤持续时间过短的异常
        if self.min_anomaly_duration > 1:
            results = self._filter_short_anomalies(results)
        
        # 统计异常数量
        anomaly_count = results['anomaly'].sum()
        logger.info(f"异常检测完成，共发现 {anomaly_count} 个异常点")
        
        return results
    
    def _detect_with_zscore(self, data):
        """
        使用Z-Score方法检测异常
        
        Args:
            data (pandas.DataFrame): 数据
        
        Returns:
            pandas.DataFrame: 标记了异常的数据
        """
        logger.info(f"使用Z-Score方法检测异常，阈值: {self.z_threshold}")
        
        power_column = self.config.get('data', 'power_column', 'power')
        
        # 计算滑动窗口内的Z-Score
        data['rolling_mean'] = data[power_column].rolling(window=self.window_size).mean()
        data['rolling_std'] = data[power_column].rolling(window=self.window_size).std()
        
        # 避免除零错误
        data['rolling_std'] = data['rolling_std'].replace(0, np.nan)
        
        # 计算Z-Score
        data['z_score'] = (data[power_column] - data['rolling_mean']) / data['rolling_std']
        
        # 标记异常
        data['anomaly'] = np.abs(data['z_score']) > self.z_threshold
        data.loc[data['anomaly'], 'anomaly_type'] = 'zscore'
        data.loc[data['anomaly'], 'anomaly_score'] = np.abs(data['z_score'])
        
        # 填充缺失值
        data = data.fillna({'anomaly': False, 'anomaly_type': 'normal', 'anomaly_score': 0.0})
        
        return data
    
    def _detect_with_iqr(self, data):
        """
        使用IQR（四分位距）方法检测异常
        
        Args:
            data (pandas.DataFrame): 数据
        
        Returns:
            pandas.DataFrame: 标记了异常的数据
        """
        logger.info(f"使用IQR方法检测异常，因子: {self.iqr_factor}")
        
        power_column = self.config.get('data', 'power_column', 'power')
        
        # 计算滑动窗口内的四分位数
        data['rolling_q1'] = data[power_column].rolling(window=self.window_size).quantile(0.25)
        data['rolling_q3'] = data[power_column].rolling(window=self.window_size).quantile(0.75)
        
        # 计算IQR
        data['iqr'] = data['rolling_q3'] - data['rolling_q1']
        
        # 计算上下边界
        data['lower_bound'] = data['rolling_q1'] - (self.iqr_factor * data['iqr'])
        data['upper_bound'] = data['rolling_q3'] + (self.iqr_factor * data['iqr'])
        
        # 标记异常
        data['anomaly'] = (data[power_column] < data['lower_bound']) | (data[power_column] > data['upper_bound'])
        data.loc[data['anomaly'], 'anomaly_type'] = 'iqr'
        
        # 计算异常分数
        data['anomaly_score'] = np.where(
            data[power_column] > data['upper_bound'],
            (data[power_column] - data['upper_bound']) / data['iqr'],
            np.where(
                data[power_column] < data['lower_bound'],
                (data['lower_bound'] - data[power_column]) / data['iqr'],
                0
            )
        )
        
        # 填充缺失值
        data = data.fillna({'anomaly': False, 'anomaly_type': 'normal', 'anomaly_score': 0.0})
        
        return data
    
    def _detect_with_threshold(self, data):
        """
        使用阈值方法检测异常
        
        Args:
            data (pandas.DataFrame): 数据
        
        Returns:
            pandas.DataFrame: 标记了异常的数据
        """
        logger.info("使用阈值方法检测异常")
        
        power_column = self.config.get('data', 'power_column', 'power')
        appliance_column = self.config.get('data', 'appliance_column', 'appliance')
        
        # 如果数据中包含电器类型列，则使用特定电器的阈值
        if appliance_column in data.columns:
            # 获取所有唯一的电器类型
            appliance_types = data[appliance_column].unique()
            
            for appliance in appliance_types:
                # 获取电器配置
                appliance_config = self.appliance_configs.get(appliance, {})
                
                if appliance_config:
                    # 获取正常范围和异常阈值
                    normal_range = appliance_config.get('normal_range', [0, float('inf')])
                    anomaly_threshold = appliance_config.get('anomaly_threshold', float('inf'))
                    
                    # 标记异常
                    appliance_mask = data[appliance_column] == appliance
                    data.loc[appliance_mask, 'anomaly'] = (
                        (data.loc[appliance_mask, power_column] < normal_range[0]) | 
                        (data.loc[appliance_mask, power_column] > normal_range[1]) |
                        (data.loc[appliance_mask, power_column] > anomaly_threshold)
                    )
                    data.loc[appliance_mask & data['anomaly'], 'anomaly_type'] = f'threshold_{appliance}'
        else:
            # 使用全局阈值（从配置中获取第一个电器的配置作为默认值）
            if self.appliance_configs:
                first_appliance = next(iter(self.appliance_configs))
                appliance_config = self.appliance_configs[first_appliance]
                normal_range = appliance_config.get('normal_range', [0, float('inf')])
                anomaly_threshold = appliance_config.get('anomaly_threshold', float('inf'))
                
                # 标记异常
                data['anomaly'] = (
                    (data[power_column] < normal_range[0]) | 
                    (data[power_column] > normal_range[1]) |
                    (data[power_column] > anomaly_threshold)
                )
                data.loc[data['anomaly'], 'anomaly_type'] = 'threshold'
        
        # 计算异常分数
        data['anomaly_score'] = np.where(
            data['anomaly'],
            1.0,  # 简单的二分类分数
            0.0
        )
        
        return data
    
    def _detect_with_moving_average(self, data):
        """
        使用移动平均方法检测异常
        
        Args:
            data (pandas.DataFrame): 数据
        
        Returns:
            pandas.DataFrame: 标记了异常的数据
        """
        logger.info(f"使用移动平均方法检测异常，窗口大小: {self.window_size}")
        
        power_column = self.config.get('data', 'power_column', 'power')
        
        # 计算移动平均值和标准差
        data['moving_average'] = data[power_column].rolling(window=self.window_size).mean()
        data['moving_std'] = data[power_column].rolling(window=self.window_size).std()
        
        # 避免除零错误
        data['moving_std'] = data['moving_std'].replace(0, np.nan)
        
        # 计算与移动平均的偏差
        data['deviation'] = np.abs(data[power_column] - data['moving_average'])
        
        # 使用Z-Score方法检测与移动平均的偏差异常
        data['deviation_zscore'] = data['deviation'] / data['moving_std']
        
        # 标记异常
        data['anomaly'] = data['deviation_zscore'] > self.z_threshold
        data.loc[data['anomaly'], 'anomaly_type'] = 'moving_average'
        data.loc[data['anomaly'], 'anomaly_score'] = data['deviation_zscore']
        
        # 填充缺失值
        data = data.fillna({'anomaly': False, 'anomaly_type': 'normal', 'anomaly_score': 0.0})
        
        return data
    
    def _filter_short_anomalies(self, data):
        """
        过滤持续时间过短的异常
        
        Args:
            data (pandas.DataFrame): 标记了异常的数据
        
        Returns:
            pandas.DataFrame: 过滤后的数据
        """
        logger.info(f"过滤持续时间小于 {self.min_anomaly_duration} 的异常")
        
        # 标识连续的异常段
        data['anomaly_group'] = (data['anomaly'] != data['anomaly'].shift(1)).cumsum()
        
        # 计算每个异常段的长度
        group_lengths = data.groupby('anomaly_group')['anomaly'].transform('count')
        
        # 只保留长度大于等于最小持续时间的异常
        data.loc[(data['anomaly'] & (group_lengths < self.min_anomaly_duration)), 'anomaly'] = False
        data.loc[~data['anomaly'], 'anomaly_type'] = 'normal'
        data.loc[~data['anomaly'], 'anomaly_score'] = 0.0
        
        # 移除临时列
        data = data.drop(columns=['anomaly_group'])
        
        return data
    
    def get_anomaly_summary(self, results):
        """
        获取异常检测的摘要信息
        
        Args:
            results (pandas.DataFrame): 异常检测结果
        
        Returns:
            dict: 摘要信息
        """
        if results.empty:
            return {'total_anomalies': 0, 'anomaly_types': {}, 'severity_distribution': {}}
        
        # 计算总异常数量
        total_anomalies = results['anomaly'].sum()
        
        # 计算各类型异常的数量
        anomaly_types = results[results['anomaly']]['anomaly_type'].value_counts().to_dict()
        
        # 计算异常严重程度分布
        severity_distribution = {
            'low': len(results[(results['anomaly']) & (results['anomaly_score'] <= 1.5)]),
            'medium': len(results[(results['anomaly']) & (results['anomaly_score'] > 1.5) & (results['anomaly_score'] <= 3.0)]),
            'high': len(results[(results['anomaly']) & (results['anomaly_score'] > 3.0)])
        }
        
        # 计算异常持续时间统计
        duration_stats = {'min_duration': 0, 'max_duration': 0, 'avg_duration': 0}
        
        if 'anomaly' in results.columns and results['anomaly'].any():
            try:
                # 创建临时索引列以避免reindex问题
                results_copy = results.copy().reset_index(drop=True)
                
                # 标识连续的异常段
                results_copy['anomaly_group'] = (results_copy['anomaly'] != results_copy['anomaly'].shift(1)).cumsum()
                
                # 筛选出异常记录
                anomaly_records = results_copy[results_copy['anomaly']]
                
                if not anomaly_records.empty:
                    # 计算每个异常段的长度
                    anomaly_group_sizes = anomaly_records.groupby('anomaly_group').size()
                    if not anomaly_group_sizes.empty:
                        duration_stats = {
                            'min_duration': anomaly_group_sizes.min(),
                            'max_duration': anomaly_group_sizes.max(),
                            'avg_duration': anomaly_group_sizes.mean()
                        }
            except Exception as e:
                logger.warning(f"计算异常持续时间统计时出错: {str(e)}")
        
        summary = {
            'total_anomalies': total_anomalies,
            'anomaly_types': anomaly_types,
            'severity_distribution': severity_distribution,
            'duration_stats': duration_stats,
            'detection_method': self.detection_method,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        return summary