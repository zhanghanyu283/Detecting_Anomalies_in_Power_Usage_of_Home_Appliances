# 家用电器耗能异常检测小工具

![Python版本](https://img.shields.io/badge/python-3.7%2B-blue)
![许可证](https://img.shields.io/badge/license-MIT-green)

## 项目介绍

这是一个用于检测家用电器耗能异常的Python小工具。通过分析家用电器的能耗数据，该工具能够自动识别异常耗能模式，帮助用户发现潜在的能源浪费问题或电器故障风险。

## 功能特点

- **多种异常检测算法**：支持Z-Score、IQR、阈值法和移动平均法等多种异常检测算法
- **多电器类型支持**：内置常见家用电器（冰箱、空调、洗衣机、电视、照明等）的能耗模型
- **可视化报告**：生成包含图表和统计信息的HTML格式报告
- **灵活配置**：通过配置文件自定义检测参数和电器模型
- **命令行界面**：支持通过命令行参数快速启动分析任务
- **示例数据生成**：在没有输入数据时自动创建示例数据用于测试

## 系统要求

- Python 3.7或更高版本
- 所需依赖包见[requirements.txt](requirements.txt)

## 安装步骤

1. 克隆或下载本项目到本地

2. 安装依赖包
   ```bash
   pip install -r requirements.txt
   ```

## 使用方法

### 基本使用

在项目根目录下运行以下命令：

```bash
python main.py
```

这将使用默认配置文件`config.json`进行异常检测，并在`reports`目录下生成分析报告。

### 命令行参数

工具支持以下命令行参数：

```
--config CONFIG    指定配置文件路径（默认：config.json）
--input INPUT      指定输入数据文件路径
--output OUTPUT    指定输出报告文件路径
--appliance TYPE   指定特定电器类型进行分析
--debug            启用调试模式
```

例如，使用自定义数据文件和输出路径：

```bash
python main.py --input data/my_appliance_data.csv --output reports/my_report.html --debug
```

## 配置文件说明

配置文件`config.json`包含以下主要部分：

### data部分
- `input_file`: 输入数据文件路径
- `output_file`: 输出报告文件路径
- `date_format`: 日期时间格式
- `timestamp_column`: 时间戳列名
- `power_column`: 功率列名
- `appliance_column`: 电器类型列名

### appliance部分
- `type`: 要分析的电器类型，默认为'all'表示分析所有电器
- `models`: 各种电器的能耗模型配置，包括正常范围、异常阈值和预期日耗电量

### detection部分
- `method`: 异常检测方法，可选值：'zscore', 'iqr', 'threshold', 'moving_average', 'all'
- `window_size`: 滑动窗口大小
- `z_threshold`: Z-Score阈值
- `iqr_factor`: IQR因子
- `min_anomaly_duration`: 最小异常持续时间
- `smooth_factor`: 平滑因子

### report部分
- `format`: 报告格式，目前支持'html', 'csv', 'json'
- `output_file`: 报告输出文件路径
- `include_plots`: 是否包含图表
- `generate_summary`: 是否生成摘要
- `send_email`: 是否发送邮件（需配置SMTP）

## 数据格式要求

输入数据文件应包含以下列：

- 时间戳列：记录测量时间
- 功率列：记录能耗功率值（单位：瓦特）
- 电器类型列（可选）：记录电器类型

支持的文件格式：CSV、JSON、Excel

## 报告说明

生成的HTML报告包含以下内容：

- 报告摘要：包括异常数量、比例、数据点总数等统计信息
- 异常时间段：列出检测到的异常发生的时间范围、持续时间和最大功率
- 最严重的异常：按异常分数排序的前5个异常记录
- 数据可视化：能耗时间序列图、异常检测结果图、异常分布图等
- 改进建议：针对检测结果提供的节能和维护建议

## 示例数据

如果没有提供输入数据文件，工具会自动生成示例数据用于测试。示例数据包含5种常见家用电器的能耗数据，并故意添加了一些异常值。

## 常见问题

### Q: 如何添加新的电器类型？
A: 在配置文件的`appliance.models`部分添加新的电器配置，包括正常范围、异常阈值和预期日耗电量。

### Q: 检测结果不准确怎么办？
A: 可以尝试调整配置文件中的检测参数，如`z_threshold`、`iqr_factor`或`window_size`，以获得更准确的检测结果。

### Q: 工具支持实时数据检测吗？
A: 目前版本主要针对历史数据进行批量分析，实时检测功能将在未来版本中添加。

## 开发说明

项目结构如下：

```
├── main.py                # 主程序入口
├── config.json            # 配置文件
├── requirements.txt       # 依赖包列表
├── modules/               # 功能模块
│   ├── config.py          # 配置管理模块
│   ├── data_loader.py     # 数据加载器模块
│   ├── anomaly_detector.py # 异常检测器模块
│   └── report_generator.py # 报告生成器模块
├── data/                  # 数据目录
└── reports/               # 报告输出目录
```

## 许可证

本项目采用MIT许可证 - 详见[LICENSE](LICENSE)文件

## 致谢

感谢所有为本项目提供支持和建议的人员。

## 更新日志

- v1.0.0 (2023-09-12): 初始版本，支持基本的异常检测功能和报告生成

## 联系方式

如有问题或建议，请联系项目维护者。