#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
报告生成器模块
负责生成家用电器耗能异常检测的报告
"""

import os
import json
import pandas as pd
import numpy as np
import logging
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns

# 设置中文字体支持
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'WenQuanYi Micro Hei']
plt.rcParams['axes.unicode_minus'] = False

logger = logging.getLogger(__name__)


class ReportGenerator:
    """报告生成器类"""
    
    def __init__(self, config):
        """
        初始化报告生成器
        
        Args:
            config (Config): 配置对象
        """
        self.config = config
        self.output_file = config.get('report', 'output_file', 'reports/analysis_report.html')
        self.include_plots = config.get('report', 'include_plots', True)
        self.generate_summary = config.get('report', 'generate_summary', True)
        self.report_format = config.get('report', 'format', 'html').lower()
        self.send_email = config.get('report', 'send_email', False)
        
        # 创建输出目录
        output_dir = os.path.dirname(self.output_file)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
            logger.info(f"已创建输出目录: {output_dir}")
    
    def generate_report(self, data, results):
        """
        生成异常检测报告
        
        Args:
            data (pandas.DataFrame): 原始数据
            results (pandas.DataFrame): 异常检测结果
        
        Returns:
            str: 报告文件路径
        """
        if results.empty:
            logger.warning("没有数据用于生成报告")
            return None
        
        logger.info(f"正在生成{self.report_format.upper()}格式报告...")
        
        # 根据报告格式选择生成方法
        if self.report_format == 'html':
            report_path = self._generate_html_report(data, results)
        elif self.report_format == 'csv':
            report_path = self._generate_csv_report(results)
        elif self.report_format == 'json':
            report_path = self._generate_json_report(results)
        else:
            logger.error(f"不支持的报告格式: {self.report_format}")
            # 默认生成HTML格式报告
            report_path = self._generate_html_report(data, results)
        
        logger.info(f"报告已生成: {report_path}")
        
        # 如果配置了发送邮件，则发送报告
        if self.send_email:
            self._send_report_email(report_path)
        
        return report_path
    
    def _generate_html_report(self, data, results):
        """
        生成HTML格式的报告
        
        Args:
            data (pandas.DataFrame): 原始数据
            results (pandas.DataFrame): 异常检测结果
        
        Returns:
            str: 报告文件路径
        """
        # 创建图表目录
        plots_dir = os.path.join(os.path.dirname(self.output_file), 'plots')
        os.makedirs(plots_dir, exist_ok=True)
        
        # 生成图表
        plots = []
        if self.include_plots:
            plots.append(self._generate_power_plot(results, plots_dir))
            plots.append(self._generate_anomaly_plot(results, plots_dir))
            plots.append(self._generate_anomaly_distribution_plot(results, plots_dir))
            if 'appliance' in results.columns:
                plots.append(self._generate_appliance_comparison_plot(results, plots_dir))
        
        # 生成摘要信息
        summary = self._generate_summary(results)
        
        # 生成HTML内容
        html_content = self._create_html_template(summary, plots)
        
        # 写入文件
        with open(self.output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return self.output_file
    
    def _generate_csv_report(self, results):
        """
        生成CSV格式的报告
        
        Args:
            results (pandas.DataFrame): 异常检测结果
        
        Returns:
            str: 报告文件路径
        """
        # 只保留异常记录
        anomaly_data = results[results['anomaly']].copy()
        
        if anomaly_data.empty:
            # 如果没有异常，也保存结果
            results.to_csv(self.output_file, index=True, encoding='utf-8')
        else:
            # 保存异常记录
            anomaly_data.to_csv(self.output_file, index=True, encoding='utf-8')
        
        return self.output_file
    
    def _generate_json_report(self, results):
        """
        生成JSON格式的报告
        
        Args:
            results (pandas.DataFrame): 异常检测结果
        
        Returns:
            str: 报告文件路径
        """
        # 生成摘要信息
        summary = self._generate_summary(results)
        
        # 提取异常记录
        anomalies = results[results['anomaly']].reset_index().to_dict(orient='records')
        
        # 构建JSON报告
        report_data = {
            'summary': summary,
            'anomalies': anomalies,
            'report_time': datetime.now().isoformat(),
            'detection_method': self.config.get_detection_method()
        }
        
        # 写入文件
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)
        
        return self.output_file
    
    def _generate_summary(self, results):
        """
        生成报告摘要
        
        Args:
            results (pandas.DataFrame): 异常检测结果
        
        Returns:
            dict: 报告摘要
        """
        # 计算异常数量
        total_anomalies = results['anomaly'].sum()
        
        # 计算数据统计信息
        power_column = self.config.get('data', 'power_column', 'power')
        power_stats = {
            'min': results[power_column].min(),
            'max': results[power_column].max(),
            'mean': results[power_column].mean(),
            'median': results[power_column].median(),
            'std': results[power_column].std()
        }
        
        # 计算异常时间段
        anomaly_periods = []
        if total_anomalies > 0:
            # 标识连续的异常段
            results_copy = results.copy()
            results_copy['anomaly_group'] = (results_copy['anomaly'] != results_copy['anomaly'].shift(1)).cumsum()
            
            # 获取每个异常段的开始和结束时间
            anomaly_groups = results_copy[results_copy['anomaly']].groupby('anomaly_group')
            for _, group in anomaly_groups:
                if not group.empty:
                    start_time = group.index[0]
                    end_time = group.index[-1]
                    duration = (end_time - start_time).total_seconds() / 3600  # 转换为小时
                    max_power = group[power_column].max()
                    
                    anomaly_periods.append({
                        'start_time': start_time.strftime('%Y-%m-%d %H:%M:%S'),
                        'end_time': end_time.strftime('%Y-%m-%d %H:%M:%S'),
                        'duration_hours': round(duration, 2),
                        'max_power': round(max_power, 2)
                    })
        
        # 获取最严重的异常
        top_anomalies = []
        if total_anomalies > 0:
            # 按异常分数排序，取前5个
            top_anomalies = results[results['anomaly']].nlargest(5, 'anomaly_score').reset_index()
            top_anomalies = top_anomalies.apply(lambda x: {
                'timestamp': x.name.strftime('%Y-%m-%d %H:%M:%S'),
                'power': round(x[power_column], 2),
                'score': round(x['anomaly_score'], 2),
                'type': x['anomaly_type']
            }, axis=1).tolist()
        
        # 获取时间范围信息
        start_time = end_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        if not results.empty:
            # 检查索引类型
            if hasattr(results.index[0], 'strftime'):
                # 如果索引有strftime属性（如DatetimeIndex）
                start_time = results.index[0].strftime('%Y-%m-%d %H:%M:%S')
                end_time = results.index[-1].strftime('%Y-%m-%d %H:%M:%S')
            else:
                # 尝试从数据列中获取时间信息
                if 'timestamp' in results.columns and pd.api.types.is_datetime64_any_dtype(results['timestamp']):
                    start_time = results['timestamp'].min().strftime('%Y-%m-%d %H:%M:%S')
                    end_time = results['timestamp'].max().strftime('%Y-%m-%d %H:%M:%S')
                elif 'time' in results.columns and pd.api.types.is_datetime64_any_dtype(results['time']):
                    start_time = results['time'].min().strftime('%Y-%m-%d %H:%M:%S')
                    end_time = results['time'].max().strftime('%Y-%m-%d %H:%M:%S')
                else:
                    logger.warning("无法获取时间范围信息，使用当前时间")
        
        summary = {
            'total_anomalies': int(total_anomalies),
            'data_points': len(results),
            'anomaly_ratio': round(total_anomalies / len(results) * 100, 2) if len(results) > 0 else 0,
            'time_range': {
                'start': start_time,
                'end': end_time
            },
            'power_stats': power_stats,
            'detection_method': self.config.get_detection_method(),
            'report_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'anomaly_periods': anomaly_periods,
            'top_anomalies': top_anomalies
        }
        
        return summary
    
    def _generate_power_plot(self, results, plots_dir):
        """
        生成功率随时间变化的图表
        
        Args:
            results (pandas.DataFrame): 异常检测结果
            plots_dir (str): 图表保存目录
        
        Returns:
            str: 图表文件路径
        """
        plt.figure(figsize=(12, 6))
        
        power_column = self.config.get('data', 'power_column', 'power')
        
        # 绘制正常数据
        normal_data = results[~results['anomaly']]
        plt.plot(normal_data.index, normal_data[power_column], 'b-', alpha=0.6, label='正常能耗')
        
        # 绘制异常数据
        anomaly_data = results[results['anomaly']]
        if not anomaly_data.empty:
            plt.scatter(anomaly_data.index, anomaly_data[power_column], color='red', marker='o', label='异常能耗')
        
        plt.title('家用电器能耗时间序列')
        plt.xlabel('时间')
        plt.ylabel('功率 (W)')
        plt.legend()
        plt.grid(True)
        
        # 设置x轴日期格式
        ax = plt.gca()
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
        plt.xticks(rotation=45)
        
        plt.tight_layout()
        
        # 保存图表
        plot_path = os.path.join(plots_dir, 'power_time_series.png')
        plt.savefig(plot_path, dpi=300)
        plt.close()
        
        return plot_path
    
    def _generate_anomaly_plot(self, results, plots_dir):
        """
        生成异常检测结果图表
        
        Args:
            results (pandas.DataFrame): 异常检测结果
            plots_dir (str): 图表保存目录
        
        Returns:
            str: 图表文件路径
        """
        plt.figure(figsize=(12, 8))
        
        power_column = self.config.get('data', 'power_column', 'power')
        
        # 绘制功率和异常分数
        ax1 = plt.subplot(2, 1, 1)
        ax1.plot(results.index, results[power_column], 'b-', alpha=0.6, label='能耗')
        ax1.set_ylabel('功率 (W)')
        ax1.set_title('能耗和异常分数')
        ax1.grid(True)
        
        # 标记异常点
        anomaly_data = results[results['anomaly']]
        if not anomaly_data.empty:
            ax1.scatter(anomaly_data.index, anomaly_data[power_column], color='red', marker='o', label='异常')
        
        ax1.legend()
        
        # 绘制异常分数
        ax2 = plt.subplot(2, 1, 2, sharex=ax1)
        ax2.plot(results.index, results['anomaly_score'], 'g-', alpha=0.6, label='异常分数')
        ax2.axhline(y=1.0, color='orange', linestyle='--', alpha=0.5, label='异常阈值')
        ax2.set_xlabel('时间')
        ax2.set_ylabel('异常分数')
        ax2.grid(True)
        
        # 设置x轴日期格式
        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
        plt.xticks(rotation=45)
        
        plt.tight_layout()
        
        # 保存图表
        plot_path = os.path.join(plots_dir, 'anomaly_detection_results.png')
        plt.savefig(plot_path, dpi=300)
        plt.close()
        
        return plot_path
    
    def _generate_anomaly_distribution_plot(self, results, plots_dir):
        """
        生成异常分布图表
        
        Args:
            results (pandas.DataFrame): 异常检测结果
            plots_dir (str): 图表保存目录
        
        Returns:
            str: 图表文件路径
        """
        plt.figure(figsize=(10, 5))
        
        # 按小时统计异常数量
        if not results.empty:
            # 添加小时列
            results_copy = results.copy()
            
            # 检查索引类型并获取小时信息
            if hasattr(results_copy.index, 'hour'):
                # 如果索引有hour属性（如DatetimeIndex），直接使用
                results_copy['hour'] = results_copy.index.hour
            else:
                # 否则尝试从时间列获取小时信息
                if 'timestamp' in results_copy.columns:
                    results_copy['hour'] = pd.to_datetime(results_copy['timestamp']).dt.hour
                elif 'time' in results_copy.columns:
                    results_copy['hour'] = pd.to_datetime(results_copy['time']).dt.hour
                else:
                    # 如果没有时间信息，创建虚拟小时数据
                    logger.warning("无法获取时间信息，使用随机小时分布")
                    results_copy['hour'] = np.random.randint(0, 24, size=len(results_copy))
            
            # 统计每小时的异常数量
            hourly_anomalies = results_copy[results_copy['anomaly']].groupby('hour').size()
            
            # 确保所有小时都有数据
            all_hours = pd.Series(0, index=range(24))
            all_hours.update(hourly_anomalies)
            
            # 绘制柱状图
            plt.bar(all_hours.index, all_hours.values, color='skyblue')
            plt.title('异常按小时分布')
            plt.xlabel('小时')
            plt.ylabel('异常数量')
            plt.grid(True, axis='y')
            plt.xticks(range(0, 24, 2))
        
        plt.tight_layout()
        
        # 保存图表
        plot_path = os.path.join(plots_dir, 'anomaly_distribution.png')
        plt.savefig(plot_path, dpi=300)
        plt.close()
        
        return plot_path
    
    def _generate_appliance_comparison_plot(self, results, plots_dir):
        """
        生成不同电器类型的异常比较图表
        
        Args:
            results (pandas.DataFrame): 异常检测结果
            plots_dir (str): 图表保存目录
        
        Returns:
            str: 图表文件路径
        """
        if 'appliance' not in results.columns:
            return None
        
        plt.figure(figsize=(12, 6))
        
        # 按电器类型统计异常数量
        appliance_anomalies = results[results['anomaly']].groupby('appliance').size()
        appliance_total = results.groupby('appliance').size()
        
        # 计算异常比例
        anomaly_ratio = (appliance_anomalies / appliance_total * 100).fillna(0)
        
        # 绘制柱状图
        anomaly_ratio.plot(kind='bar', color='lightcoral')
        plt.title('不同电器类型的异常比例')
        plt.xlabel('电器类型')
        plt.ylabel('异常比例 (%)')
        plt.grid(True, axis='y')
        
        plt.tight_layout()
        
        # 保存图表
        plot_path = os.path.join(plots_dir, 'appliance_comparison.png')
        plt.savefig(plot_path, dpi=300)
        plt.close()
        
        return plot_path
    
    def _create_html_template(self, summary, plots):
        """
        创建HTML报告模板
        
        Args:
            summary (dict): 报告摘要
            plots (list): 图表文件路径列表
        
        Returns:
            str: HTML内容
        """
        # 转换图表路径为相对路径
        base_dir = os.path.dirname(self.output_file)
        relative_plots = [os.path.relpath(plot, base_dir) for plot in plots if plot]
        
        # 构建HTML内容
        html_content = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>家用电器耗能异常检测报告</title>
    <style>
        body {{
            font-family: 'Microsoft YaHei', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        h1, h2, h3 {{ color: #2c3e50; }}
        .container {{
            background-color: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .header {{ text-align: center; margin-bottom: 30px; }}
        .summary-box {{
            background-color: #f8f9fa;
            padding: 20px;
            border-radius: 6px;
            margin-bottom: 30px;
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .stat-item {{
            background-color: #e9ecef;
            padding: 15px;
            border-radius: 6px;
            text-align: center;
        }}
        .stat-value {{
            font-size: 24px;
            font-weight: bold;
            color: #007bff;
        }}
        .plot-container {{
            margin-bottom: 30px;
            text-align: center;
        }}
        .plot-container img {{
            max-width: 100%;
            height: auto;
            border-radius: 4px;
            box-shadow: 0 1px 5px rgba(0,0,0,0.1);
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 20px;
        }}
        th, td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }}
        th {{
            background-color: #007bff;
            color: white;
        }}
        tr:hover {{
            background-color: #f5f5f5;
        }}
        .warning {{ color: #dc3545; font-weight: bold; }}
        .footer {{
            text-align: center;
            margin-top: 50px;
            color: #6c757d;
            font-size: 14px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>家用电器耗能异常检测报告</h1>
            <p>生成时间: {summary['report_time']}</p>
        </div>
        
        <div class="summary-box">
            <h2>报告摘要</h2>
            <div class="stats-grid">
                <div class="stat-item">
                    <div class="stat-value">{summary['total_anomalies']}</div>
                    <div>检测到的异常数量</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">{summary['anomaly_ratio']}%</div>
                    <div>异常比例</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">{summary['data_points']}</div>
                    <div>数据点总数</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">{summary['detection_method']}</div>
                    <div>检测方法</div>
                </div>
            </div>
            
            <h3>时间范围</h3>
            <p>开始时间: {summary['time_range']['start']} | 结束时间: {summary['time_range']['end']}</p>
            
            <h3>能耗统计</h3>
            <p>最小功率: {summary['power_stats']['min']:.2f}W | 最大功率: {summary['power_stats']['max']:.2f}W | 平均功率: {summary['power_stats']['mean']:.2f}W</p>
        </div>
        
        {self._generate_anomaly_periods_table(summary['anomaly_periods'])}
        
        {self._generate_top_anomalies_table(summary['top_anomalies'])}
        
        {self._generate_plots_section(relative_plots)}
        
        {self._generate_recommendations(summary)}
        
        <div class="footer">
            <p>家用电器耗能异常检测小工具 © {datetime.now().year}</p>
        </div>
    </div>
</body>
</html>
"""
        
        return html_content
    
    def _generate_anomaly_periods_table(self, anomaly_periods):
        """
        生成异常时间段表格
        
        Args:
            anomaly_periods (list): 异常时间段列表
        
        Returns:
            str: HTML表格内容
        """
        if not anomaly_periods:
            return "<h2>异常时间段</h2><p>未检测到异常。</p>"
        
        table_content = """
        <h2>异常时间段</h2>
        <table>
            <thead>
                <tr>
                    <th>开始时间</th>
                    <th>结束时间</th>
                    <th>持续时间(小时)</th>
                    <th>最大功率(W)</th>
                </tr>
            </thead>
            <tbody>
        """
        
        for period in anomaly_periods:
            table_content += f"""
                <tr>
                    <td>{period['start_time']}</td>
                    <td>{period['end_time']}</td>
                    <td>{period['duration_hours']}</td>
                    <td>{period['max_power']}</td>
                </tr>
            """
        
        table_content += """
            </tbody>
        </table>
        """
        
        return table_content
    
    def _generate_top_anomalies_table(self, top_anomalies):
        """
        生成最严重异常表格
        
        Args:
            top_anomalies (list): 最严重异常列表
        
        Returns:
            str: HTML表格内容
        """
        if not top_anomalies:
            return ""
        
        table_content = """
        <h2>最严重的异常</h2>
        <table>
            <thead>
                <tr>
                    <th>时间戳</th>
                    <th>功率(W)</th>
                    <th>异常分数</th>
                    <th>异常类型</th>
                </tr>
            </thead>
            <tbody>
        """
        
        for anomaly in top_anomalies:
            table_content += f"""
                <tr>
                    <td>{anomaly['timestamp']}</td>
                    <td>{anomaly['power']}</td>
                    <td><span class="warning">{anomaly['score']}</span></td>
                    <td>{anomaly['type']}</td>
                </tr>
            """
        
        table_content += """
            </tbody>
        </table>
        """
        
        return table_content
    
    def _generate_plots_section(self, plots):
        """
        生成图表展示部分
        
        Args:
            plots (list): 图表文件路径列表
        
        Returns:
            str: HTML图表部分内容
        """
        if not plots:
            return ""
        
        plots_content = "<h2>数据可视化</h2>"
        
        plot_titles = [
            "能耗时间序列",
            "异常检测结果",
            "异常按小时分布",
            "不同电器类型的异常比例"
        ]
        
        for i, plot_path in enumerate(plots):
            title = plot_titles[i] if i < len(plot_titles) else f"图表 {i+1}"
            plots_content += f"""
            <div class="plot-container">
                <h3>{title}</h3>
                <img src="{plot_path}" alt="{title}">
            </div>
            """
        
        return plots_content
    
    def _generate_recommendations(self, summary):
        """
        生成改进建议
        
        Args:
            summary (dict): 报告摘要
        
        Returns:
            str: HTML建议部分内容
        """
        if summary['total_anomalies'] == 0:
            recommendations = "<p>您的家用电器能耗正常，继续保持良好的用电习惯。</p>"
        else:
            recommendations = """
            <h2>改进建议</h2>
            <ul>
                <li>检查异常时间段内的电器使用情况，确认是否有不必要的长时间开机</li>
                <li>对于频繁出现异常的电器，建议进行检查和维护</li>
                <li>考虑在用电高峰时段减少大功率电器的使用，以降低能耗</li>
                <li>定期记录和分析家用电器的能耗数据，及时发现潜在问题</li>
            </ul>
            """
        
        return recommendations
    
    def _send_report_email(self, report_path):
        """
        发送报告邮件
        
        Args:
            report_path (str): 报告文件路径
        """
        try:
            # 获取邮件配置
            email_config = self.config.get('report', 'email_config', {})
            recipient = email_config.get('recipient', '')
            subject = email_config.get('subject', '家用电器耗能异常检测报告')
            
            if not recipient:
                logger.warning("邮件接收人未配置，无法发送报告")
                return
            
            # 这里是邮件发送的示例代码，实际使用时需要配置SMTP服务器
            logger.info(f"准备发送报告邮件到: {recipient}")
            
            # 由于实际环境中邮件配置可能不同，这里仅记录日志，不实际发送邮件
            logger.info("邮件发送功能已记录，但由于未配置SMTP服务器，未实际发送邮件。")
            logger.info("如需启用邮件发送功能，请在配置文件中设置正确的SMTP服务器信息。")
            
        except Exception as e:
            logger.error(f"发送报告邮件失败: {str(e)}")