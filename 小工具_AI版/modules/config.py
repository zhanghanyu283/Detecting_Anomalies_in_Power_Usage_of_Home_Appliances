#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
配置管理模块
负责加载、解析和管理应用程序的配置信息
"""

import json
import os
import logging

logger = logging.getLogger(__name__)


class Config:
    """配置管理类"""
    
    def __init__(self, config_file):
        """
        初始化配置管理类
        
        Args:
            config_file (str): 配置文件路径
        """
        self.config_file = config_file
        self.config_data = {}
        self.load_config()
    
    def load_config(self):
        """加载配置文件"""
        try:
            if not os.path.exists(self.config_file):
                logger.warning(f"配置文件 {self.config_file} 不存在，将使用默认配置")
                self._set_default_config()
                return
            
            with open(self.config_file, 'r', encoding='utf-8') as f:
                self.config_data = json.load(f)
            
            # 验证配置文件结构
            self._validate_config()
            
        except json.JSONDecodeError as e:
            logger.error(f"配置文件格式错误: {str(e)}")
            self._set_default_config()
        except Exception as e:
            logger.error(f"加载配置文件失败: {str(e)}")
            self._set_default_config()
    
    def _set_default_config(self):
        """设置默认配置"""
        self.config_data = {
            "data": {
                "input_file": "data/sample_data.csv",
                "output_file": "reports/analysis_report.html",
                "date_format": "%Y-%m-%d %H:%M:%S",
                "timestamp_column": "timestamp",
                "power_column": "power",
                "appliance_column": "appliance"
            },
            "appliance": {
                "type": "all",
                "models": {
                    "refrigerator": {
                        "normal_range": [100, 200],
                        "anomaly_threshold": 250,
                        "expected_daily_consumption": 1.5
                    },
                    "air_conditioner": {
                        "normal_range": [800, 2500],
                        "anomaly_threshold": 3000,
                        "expected_daily_consumption": 8.0
                    },
                    "washing_machine": {
                        "normal_range": [400, 1200],
                        "anomaly_threshold": 1500,
                        "expected_daily_consumption": 1.2
                    },
                    "television": {
                        "normal_range": [50, 300],
                        "anomaly_threshold": 400,
                        "expected_daily_consumption": 0.8
                    },
                    "light": {
                        "normal_range": [5, 100],
                        "anomaly_threshold": 150,
                        "expected_daily_consumption": 0.5
                    }
                }
            },
            "detection": {
                "method": "zscore",
                "window_size": 24,
                "z_threshold": 3.0,
                "iqr_factor": 1.5,
                "min_anomaly_duration": 2,
                "smooth_factor": 0.2
            },
            "report": {
                "format": "html",
                "output_file": "reports/analysis_report.html",
                "include_plots": true,
                "generate_summary": true,
                "send_email": false,
                "email_config": {
                    "recipient": "user@example.com",
                    "subject": "家用电器耗能异常检测报告"
                }
            },
            "logging": {
                "level": "INFO",
                "file": "appliance_monitor.log",
                "format": "%(asctime)s - %(levelname)s - %(message)s"
            }
        }
    
    def _validate_config(self):
        """验证配置文件结构"""
        # 检查必要的配置部分是否存在
        required_sections = ['data', 'appliance', 'detection', 'report']
        for section in required_sections:
            if section not in self.config_data:
                logger.warning(f"配置文件缺少 {section} 部分，使用默认值")
                # 添加缺失的部分，使用默认值
                self._add_missing_section(section)
    
    def _add_missing_section(self, section):
        """添加缺失的配置部分"""
        default_config = {
            "data": {
                "input_file": "data/sample_data.csv",
                "output_file": "reports/analysis_report.html",
                "date_format": "%Y-%m-%d %H:%M:%S",
                "timestamp_column": "timestamp",
                "power_column": "power",
                "appliance_column": "appliance"
            },
            "appliance": {
                "type": "all",
                "models": {}
            },
            "detection": {
                "method": "zscore",
                "window_size": 24,
                "z_threshold": 3.0,
                "iqr_factor": 1.5,
                "min_anomaly_duration": 2,
                "smooth_factor": 0.2
            },
            "report": {
                "format": "html",
                "output_file": "reports/analysis_report.html",
                "include_plots": true,
                "generate_summary": true,
                "send_email": false
            }
        }
        
        if section in default_config:
            self.config_data[section] = default_config[section]
    
    def get(self, section, key, default=None):
        """
        获取配置项的值
        
        Args:
            section (str): 配置部分
            key (str): 配置键
            default: 默认值
        
        Returns:
            配置值或默认值
        """
        if section in self.config_data and key in self.config_data[section]:
            return self.config_data[section][key]
        logger.warning(f"配置项 {section}.{key} 不存在，返回默认值")
        return default
    
    def set(self, section, key, value):
        """
        设置配置项的值
        
        Args:
            section (str): 配置部分
            key (str): 配置键
            value: 配置值
        """
        if section not in self.config_data:
            self.config_data[section] = {}
        self.config_data[section][key] = value
        logger.debug(f"已设置配置项 {section}.{key} = {value}")
    
    def save_config(self, file_path=None):
        """
        保存配置到文件
        
        Args:
            file_path (str): 保存路径，如果为None则覆盖原文件
        """
        try:
            save_path = file_path if file_path else self.config_file
            with open(save_path, 'w', encoding='utf-8') as f:
                json.dump(self.config_data, f, ensure_ascii=False, indent=2)
            logger.info(f"配置已保存到 {save_path}")
        except Exception as e:
            logger.error(f"保存配置失败: {str(e)}")
    
    def get_appliance_config(self, appliance_type):
        """
        获取特定电器类型的配置
        
        Args:
            appliance_type (str): 电器类型
        
        Returns:
            电器配置字典或None
        """
        if ('appliance' in self.config_data and 
            'models' in self.config_data['appliance'] and 
            appliance_type in self.config_data['appliance']['models']):
            return self.config_data['appliance']['models'][appliance_type]
        logger.warning(f"电器类型 {appliance_type} 的配置不存在")
        return None
    
    def get_detection_method(self):
        """获取异常检测方法"""
        return self.get('detection', 'method', 'zscore')
    
    def get_detection_params(self):
        """获取异常检测参数"""
        if 'detection' in self.config_data:
            return self.config_data['detection']
        return {}