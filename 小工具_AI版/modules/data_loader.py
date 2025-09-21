#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据加载器模块
负责加载和预处理家用电器的能耗数据
"""

import os
import pandas as pd
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class DataLoader:
    """数据加载器类"""
    
    def __init__(self, config):
        """
        初始化数据加载器
        
        Args:
            config (Config): 配置对象
        """
        self.config = config
        self.input_file = config.get('data', 'input_file')
        self.date_format = config.get('data', 'date_format')
        self.timestamp_column = config.get('data', 'timestamp_column', 'timestamp')
        self.power_column = config.get('data', 'power_column', 'power')
        self.appliance_column = config.get('data', 'appliance_column', 'appliance')
        self.selected_appliance = config.get('appliance', 'type', 'all')
    
    def load_data(self):
        """
        加载数据文件
        
        Returns:
            pandas.DataFrame: 加载并预处理后的数据
        """
        try:
            # 检查文件是否存在
            if not os.path.exists(self.input_file):
                logger.error(f"输入文件不存在: {self.input_file}")
                # 尝试创建示例数据
                return self._create_sample_data()
            
            # 根据文件扩展名选择合适的加载方法
            file_ext = os.path.splitext(self.input_file)[1].lower()
            
            if file_ext == '.csv':
                data = self._load_csv()
            elif file_ext == '.json':
                data = self._load_json()
            elif file_ext in ['.xlsx', '.xls']:
                data = self._load_excel()
            else:
                logger.error(f"不支持的文件格式: {file_ext}")
                return pd.DataFrame()
            
            # 数据预处理
            if not data.empty:
                data = self._preprocess_data(data)
                
                # 按电器类型过滤
                if self.selected_appliance != 'all':
                    data = self._filter_by_appliance(data)
            
            return data
            
        except Exception as e:
            logger.error(f"加载数据时出错: {str(e)}", exc_info=True)
            # 创建示例数据作为备份
            return self._create_sample_data()
    
    def _load_csv(self):
        """加载CSV文件"""
        logger.info(f"正在加载CSV文件: {self.input_file}")
        try:
            # 尝试多种编码
            encodings = ['utf-8', 'gbk', 'latin1']
            for encoding in encodings:
                try:
                    return pd.read_csv(self.input_file, encoding=encoding)
                except UnicodeDecodeError:
                    continue
            logger.error(f"无法解码CSV文件: {self.input_file}")
            return pd.DataFrame()
        except Exception as e:
            logger.error(f"加载CSV文件时出错: {str(e)}")
            return pd.DataFrame()
    
    def _load_json(self):
        """加载JSON文件"""
        logger.info(f"正在加载JSON文件: {self.input_file}")
        try:
            with open(self.input_file, 'r', encoding='utf-8') as f:
                data = pd.read_json(f)
            return data
        except Exception as e:
            logger.error(f"加载JSON文件时出错: {str(e)}")
            return pd.DataFrame()
    
    def _load_excel(self):
        """加载Excel文件"""
        logger.info(f"正在加载Excel文件: {self.input_file}")
        try:
            return pd.read_excel(self.input_file)
        except Exception as e:
            logger.error(f"加载Excel文件时出错: {str(e)}")
            return pd.DataFrame()
    
    def _preprocess_data(self, data):
        """
        预处理数据
        
        Args:
            data (pandas.DataFrame): 原始数据
        
        Returns:
            pandas.DataFrame: 预处理后的数据
        """
        logger.info("正在预处理数据...")
        
        # 检查必要的列是否存在
        required_columns = [self.timestamp_column, self.power_column]
        missing_columns = [col for col in required_columns if col not in data.columns]
        
        if missing_columns:
            logger.error(f"数据缺少必要的列: {missing_columns}")
            return pd.DataFrame()
        
        # 转换时间戳列
        try:
            data[self.timestamp_column] = pd.to_datetime(data[self.timestamp_column], format=self.date_format)
        except ValueError:
            # 尝试自动识别日期格式
            try:
                data[self.timestamp_column] = pd.to_datetime(data[self.timestamp_column])
            except Exception:
                logger.error(f"无法解析时间戳列: {self.timestamp_column}")
                return pd.DataFrame()
        
        # 设置时间戳为索引
        data = data.set_index(self.timestamp_column)
        
        # 确保功率列是数值类型
        data[self.power_column] = pd.to_numeric(data[self.power_column], errors='coerce')
        
        # 移除功率为负数或NaN的行
        data = data[data[self.power_column] >= 0].dropna(subset=[self.power_column])
        
        # 按时间排序
        data = data.sort_index()
        
        # 重采样数据（可选，根据需要）
        # data = data.resample('15T').mean()
        
        logger.info(f"数据预处理完成，保留 {len(data)} 条有效记录")
        return data
    
    def _filter_by_appliance(self, data):
        """
        按电器类型过滤数据
        
        Args:
            data (pandas.DataFrame): 数据
        
        Returns:
            pandas.DataFrame: 过滤后的数据
        """
        if self.appliance_column in data.columns:
            filtered_data = data[data[self.appliance_column] == self.selected_appliance]
            logger.info(f"按电器类型 '{self.selected_appliance}' 过滤后，剩余 {len(filtered_data)} 条记录")
            return filtered_data
        else:
            logger.warning(f"数据中没有 '{self.appliance_column}' 列，无法按电器类型过滤")
            return data
    
    def _create_sample_data(self):
        """
        创建示例数据用于测试
        
        Returns:
            pandas.DataFrame: 示例数据
        """
        logger.warning("创建示例数据用于测试")
        
        # 创建日期范围
        dates = pd.date_range(start='2023-09-01', end='2023-09-10', freq='H')
        
        # 创建不同电器的示例数据
        appliances = ['refrigerator', 'air_conditioner', 'washing_machine', 'television', 'light']
        
        # 正常范围和异常值
        data_list = []
        for appliance in appliances:
            # 基本功率范围
            if appliance == 'refrigerator':
                base_power = 150
                波动 = 30
            elif appliance == 'air_conditioner':
                base_power = 1500
                波动 = 500
            elif appliance == 'washing_machine':
                base_power = 800
                波动 = 300
            elif appliance == 'television':
                base_power = 100
                波动 = 50
            else:  # light
                base_power = 40
                波动 = 20
            
            # 生成随机功率数据
            import numpy as np
            np.random.seed(42)  # 设置随机种子，确保结果可复现
            power = base_power + np.random.normal(0, 波动, len(dates))
            power = np.maximum(0, power)  # 确保功率不为负数
            
            # 添加一些异常值
            if appliance == 'refrigerator':
                # 冰箱在某些时间点功率异常高
                power[100:105] = 350  # 异常高功率
                power[200:203] = 50   # 异常低功率
            elif appliance == 'air_conditioner':
                # 空调在某些时间点功率异常
                power[50:55] = 4000   # 异常高功率
            
            # 创建数据框
            df = pd.DataFrame({
                self.timestamp_column: dates,
                self.power_column: power,
                self.appliance_column: appliance
            })
            data_list.append(df)
        
        # 合并所有电器的数据
        sample_data = pd.concat(data_list)
        
        # 保存示例数据到文件
        sample_data_path = self.input_file
        # 确保使用绝对路径
        if not os.path.isabs(sample_data_path):
            # 获取当前工作目录
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(current_dir)  # 回到项目根目录
            sample_data_path = os.path.join(project_root, sample_data_path)
        
        # 确保创建目录（不管是否存在）
        data_dir = os.path.dirname(sample_data_path)
        if data_dir:
            os.makedirs(data_dir, exist_ok=True)  # exist_ok=True会忽略目录已存在的错误
        sample_data.to_csv(sample_data_path, index=False, encoding='utf-8')
        logger.info(f"示例数据已保存到: {sample_data_path}")
        
        # 预处理示例数据
        sample_data = self._preprocess_data(sample_data)
        
        # 如果指定了电器类型，进行过滤
        if self.selected_appliance != 'all':
            sample_data = self._filter_by_appliance(sample_data)
        
        return sample_data