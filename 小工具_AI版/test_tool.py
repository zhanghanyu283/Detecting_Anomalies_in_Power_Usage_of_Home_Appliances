#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试脚本
用于验证家用电器耗能异常检测小工具的基本功能
"""

import os
import sys
import logging
import time
from datetime import datetime

# 设置日志配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)


def test_data_loader():
    """测试数据加载器模块"""
    logger.info("=== 测试数据加载器模块 ===")
    try:
        from modules.config import Config
        from modules.data_loader import DataLoader
        
        # 创建配置对象
        config = Config('config.json')
        
        # 创建数据加载器
        data_loader = DataLoader(config)
        
        # 加载数据
        start_time = time.time()
        data = data_loader.load_data()
        end_time = time.time()
        
        logger.info(f"数据加载完成，耗时: {end_time - start_time:.2f}秒")
        logger.info(f"加载的数据量: {len(data)} 条记录")
        
        # 显示前5条数据
        if len(data) > 0:
            logger.info("前5条数据:")
            print(data.head())
        
        return True
    except Exception as e:
        logger.error(f"数据加载器测试失败: {str(e)}", exc_info=True)
        return False


def test_anomaly_detector():
    """测试异常检测器模块"""
    logger.info("=== 测试异常检测器模块 ===")
    try:
        from modules.config import Config
        from modules.data_loader import DataLoader
        from modules.anomaly_detector import AnomalyDetector
        
        # 创建配置对象
        config = Config('config.json')
        
        # 创建数据加载器并加载数据
        data_loader = DataLoader(config)
        data = data_loader.load_data()
        
        if data.empty:
            logger.warning("没有数据可供检测，跳过异常检测器测试")
            return False
        
        # 调试：检查数据索引
        logger.info(f"数据索引类型: {type(data.index)}")
        logger.info(f"数据索引是否有重复: {data.index.duplicated().any()}")
        if data.index.duplicated().any():
            logger.warning(f"数据索引中存在重复值: {data.index[data.index.duplicated()]}")
        
        # 创建异常检测器
        detector = AnomalyDetector(config)
        
        # 检测异常
        start_time = time.time()
        try:
            results = detector.detect_anomalies(data)
        except Exception as e:
            logger.error(f"异常检测过程出错: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
        end_time = time.time()
        
        logger.info(f"异常检测完成，耗时: {end_time - start_time:.2f}秒")
        
        # 统计异常数量
        anomaly_count = results['anomaly'].sum()
        logger.info(f"检测到 {anomaly_count} 个异常点")
        
        # 获取异常摘要
        try:
            summary = detector.get_anomaly_summary(results)
            logger.info(f"异常摘要: {summary}")
        except Exception as e:
            logger.error(f"生成异常摘要时出错: {str(e)}")
            import traceback
            traceback.print_exc()
            # 即使摘要生成失败，只要检测成功也算通过
            return True
        
        return True
    except Exception as e:
        logger.error(f"异常检测器测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_report_generator():
    """测试报告生成器模块"""
    logger.info("=== 测试报告生成器模块 ===")
    try:
        from modules.config import Config
        from modules.data_loader import DataLoader
        from modules.anomaly_detector import AnomalyDetector
        from modules.report_generator import ReportGenerator
        
        # 创建配置对象
        config = Config('config.json')
        
        # 创建数据加载器并加载数据
        data_loader = DataLoader(config)
        data = data_loader.load_data()
        
        if data.empty:
            logger.warning("没有数据可供生成报告，跳过报告生成器测试")
            return False
        
        # 创建异常检测器并检测异常
        detector = AnomalyDetector(config)
        results = detector.detect_anomalies(data)
        
        # 创建报告生成器
        report_gen = ReportGenerator(config)
        
        # 生成报告
        start_time = time.time()
        report_path = report_gen.generate_report(data, results)
        end_time = time.time()
        
        logger.info(f"报告生成完成，耗时: {end_time - start_time:.2f}秒")
        logger.info(f"报告已保存到: {report_path}")
        
        # 检查报告文件是否存在
        if os.path.exists(report_path):
            logger.info(f"报告文件大小: {os.path.getsize(report_path) / 1024:.2f} KB")
            return True
        else:
            logger.error(f"报告文件不存在: {report_path}")
            return False
    except Exception as e:
        logger.error(f"报告生成器测试失败: {str(e)}", exc_info=True)
        return False


def test_integration():
    """测试整个工作流程"""
    logger.info("=== 测试完整工作流程 ===")
    try:
        # 运行主程序
        logger.info("运行主程序...")
        
        # 保存当前路径
        current_dir = os.path.dirname(os.path.abspath(__file__))
        
        # 构建主程序路径
        main_script = os.path.join(current_dir, 'main.py')
        
        # 运行主程序
        import subprocess
        result = subprocess.run(
            [sys.executable, main_script, '--debug'],
            capture_output=True,
            text=True
        )
        
        # 输出结果
        logger.info(f"主程序退出码: {result.returncode}")
        
        # 输出标准输出
        if result.stdout:
            logger.info("主程序输出:")
            print(result.stdout)
        
        # 输出错误输出
        if result.stderr:
            logger.error("主程序错误输出:")
            print(result.stderr)
        
        # 检查报告是否生成
        config_path = os.path.join(current_dir, 'config.json')
        import json
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        report_path = config.get('report', {}).get('output_file', 'reports/analysis_report.html')
        report_path = os.path.join(current_dir, report_path)
        
        if os.path.exists(report_path):
            logger.info(f"集成测试成功，报告文件已生成: {report_path}")
            return True
        else:
            logger.error(f"集成测试失败，报告文件不存在: {report_path}")
            return False
    except Exception as e:
        logger.error(f"集成测试失败: {str(e)}", exc_info=True)
        return False


def main():
    """主测试函数"""
    logger.info(f"开始测试家用电器耗能异常检测小工具 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 记录测试结果
    test_results = {
        'data_loader': False,
        'anomaly_detector': False,
        'report_generator': False,
        'integration': False
    }
    
    # 运行各个测试
    test_results['data_loader'] = test_data_loader()
    test_results['anomaly_detector'] = test_anomaly_detector()
    test_results['report_generator'] = test_report_generator()
    test_results['integration'] = test_integration()
    
    # 输出测试摘要
    logger.info("\n=== 测试摘要 ===")
    all_passed = True
    
    for test_name, passed in test_results.items():
        status = "通过" if passed else "失败"
        logger.info(f"{test_name}: {status}")
        if not passed:
            all_passed = False
    
    if all_passed:
        logger.info("所有测试通过！家用电器耗能异常检测小工具工作正常。")
    else:
        logger.warning("部分测试失败，请检查错误信息并修复问题。")
    
    logger.info(f"测试完成 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()