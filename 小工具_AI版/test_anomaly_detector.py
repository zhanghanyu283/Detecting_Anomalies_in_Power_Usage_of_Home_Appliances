#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
专门用于测试异常检测器模块的脚本
提供更详细的调试信息以定位reindex错误
"""

import os
import sys
import logging

# 设置详细的日志配置
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)


def test_anomaly_detector_debug():
    """测试异常检测器模块（详细调试）"""
    try:
        # 导入必要的模块
        from modules.config import Config
        from modules.data_loader import DataLoader
        from modules.anomaly_detector import AnomalyDetector
        
        # 创建配置对象
        config = Config('config.json')
        
        # 创建数据加载器并加载数据
        data_loader = DataLoader(config)
        data = data_loader.load_data()
        
        logger.info(f"数据形状: {data.shape}")
        logger.info(f"数据列: {data.columns.tolist()}")
        logger.info(f"数据索引类型: {type(data.index)}")
        logger.info(f"数据索引是否有重复: {data.index.duplicated().any()}")
        
        # 检查是否有重复索引
        if data.index.duplicated().any():
            duplicate_indices = data.index[data.index.duplicated()]
            logger.warning(f"发现 {len(duplicate_indices)} 个重复索引")
            # 重置索引以避免问题
            data = data.reset_index(drop=True)
            logger.info("已重置索引以移除重复值")
        
        # 创建异常检测器
        detector = AnomalyDetector(config)
        logger.info(f"使用的检测方法: {detector.detection_method}")
        
        # 尝试检测异常
        logger.info("开始异常检测...")
        try:
            # 尝试不同的检测方法
            for method in ['zscore', 'iqr', 'threshold', 'moving_average']:
                logger.info(f"测试检测方法: {method}")
                detector.detection_method = method
                results = detector.detect_anomalies(data)
                logger.info(f"方法 {method} 检测完成，发现 {results['anomaly'].sum()} 个异常点")
        except Exception as e:
            logger.error(f"异常检测过程出错: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
        
        logger.info("异常检测器测试成功！")
        return True
    except Exception as e:
        logger.error(f"测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_anomaly_detector_debug()
    sys.exit(0 if success else 1)