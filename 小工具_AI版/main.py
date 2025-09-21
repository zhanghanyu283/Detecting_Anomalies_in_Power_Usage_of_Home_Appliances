#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
家用电器耗能异常检测小工具
功能：分析家用电器的能耗数据，检测异常耗能模式
"""

import os
import sys
import json
import argparse
import logging
from datetime import datetime

# 设置日志配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("appliance_monitor.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 导入模块
from modules.data_loader import DataLoader
from modules.anomaly_detector import AnomalyDetector
from modules.report_generator import ReportGenerator
from modules.config import Config


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='家用电器耗能异常检测小工具')
    parser.add_argument('--config', type=str, default='config.json',
                        help='配置文件路径（默认：config.json）')
    parser.add_argument('--input', type=str, help='输入数据文件路径')
    parser.add_argument('--output', type=str, help='输出报告文件路径')
    parser.add_argument('--appliance', type=str, help='特定电器类型')
    parser.add_argument('--debug', action='store_true', help='启用调试模式')
    return parser.parse_args()


def main():
    """主函数"""
    try:
        # 解析命令行参数
        args = parse_arguments()
        
        # 如果启用调试模式，设置日志级别为DEBUG
        if args.debug:
            logger.setLevel(logging.DEBUG)
            logger.debug("调试模式已启用")
        
        # 加载配置
        config = Config(args.config)
        logger.info(f"已加载配置文件: {args.config}")
        
        # 如果命令行参数中指定了输入文件、输出文件或电器类型，则覆盖配置文件中的设置
        if args.input:
            config.set('data', 'input_file', args.input)
        if args.output:
            config.set('report', 'output_file', args.output)
        if args.appliance:
            config.set('appliance', 'type', args.appliance)
        
        # 创建数据加载器实例
        data_loader = DataLoader(config)
        
        # 加载数据
        logger.info(f"正在加载数据文件: {config.get('data', 'input_file')}")
        data = data_loader.load_data()
        
        if data.empty:
            logger.warning("未加载到有效数据，请检查输入文件")
            return
        
        logger.info(f"成功加载 {len(data)} 条数据记录")
        
        # 创建异常检测器实例
        detector = AnomalyDetector(config)
        
        # 检测异常
        logger.info("开始检测耗能异常...")
        results = detector.detect_anomalies(data)
        
        # 创建报告生成器实例
        report_gen = ReportGenerator(config)
        
        # 生成报告
        logger.info(f"正在生成报告: {config.get('report', 'output_file')}")
        report_path = report_gen.generate_report(data, results)
        
        logger.info(f"报告已生成: {report_path}")
        logger.info("家用电器耗能异常检测完成")
        
    except Exception as e:
        logger.error(f"程序运行出错: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()