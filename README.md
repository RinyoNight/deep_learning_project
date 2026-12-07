# 中文 AI 生成文本识别

本课程小组项目研究 Transformer 的语义表示和文体特征能否共同提升中文 AI 文本识别。当前实验使用 RedNote-Vibe 小红书笔记，按作者提供的文件来源取标签，`0` 表示人工撰写，`1` 表示模型生成。CommentR 微博样本用于待核验的短评论分析，B 站评论另有一组带来源的答辩示例。

## 全组成果导航

| 环节 | 目前可以在仓库里找到 |
| --- | --- |
| P1 · 数据与文体特征 | 字段核验、清洗和配平脚本，11,654 篇候选笔记的 18 项特征及探索性分析，另有 11,452 篇的冻结数据版。[数据来源与清洗](docs/p1-12-04.md) · [特征与图表](docs/p1-12-05-07.md) |
| P2 · 三条基线 | TF-IDF＋逻辑回归、文体 MLP、中文 BERT 的交接说明和原始验证、测试指标。全量 BERT 结果待补。[实验结果与复现状态](experiments/baselines/README.md) |
| P3 · 模型比较 | 已备好与 P2 固定划分对接的 18 项特征提取器和命令。融合模型代码、权重和结果待交付。[融合实验的特征接口](docs/p1-12-05-07.md#给-p3-的最短操作步骤) |
| P4 · 留样复核 | 人工、AI 各 100 篇的来源回查，以及 P4 写下的 13 条文体观察。[复核说明与记录](evaluation/p4-review/README.md) |
| P5 · 汇报 | 现有汇报素材包括[数据概览图](outputs/p1-1207/pool.png)、[人工与 AI 文体分布图](outputs/p1-1207/review.png)和[基线结果](experiments/baselines/README.md#测试集结果)。最终课件待交付。[三张正式图及图注](outputs/p1-final/README.md) |

## 数据交接与答辩材料

- 固定划分 `p1-v1` 提供了数据生成、加载验收和标准化器。与 P2 此前基线的划分版本分别记录。[P2 数据交接与 P5 图表包](outputs/p1-final/README.md)
- 数据来源、清洗规则、划分与标签含义见[数据说明](docs/data.md)。
- 3 条早期人工代理评论及 2 条有公开来源的 AI 回复片段见[B 站示例](evaluation/bilibili/README.md)。

## 从原始数据生成 P1 特征

下载仓库后，在项目根目录运行。以下两条命令需要 Python 3.9+，使用标准库。

1. 下载 `training_set_human.jsonl` 和 `training_set_aigc.jsonl`，放到项目内的 `data/raw/RedNote-Vibe/`。项目外层放在哪个磁盘都可以。[RedNote-Vibe 作者数据目录](https://drive.google.com/drive/folders/1T8JV-DmIo7SI8pBOPeuiQvXzFwe8ns--?usp=sharing)
2. 清洗、配平、抽样并导出文体特征。

   ```bash
   python src/preprocess.py rednote
   python src/features.py data/cleaned/rednote_matched.jsonl data/processed/rednote_features.csv
   ```

`data/cleaned/` 里的 `rednote_matched.jsonl` 是配平候选池，`rednote_review.jsonl` 是 P4 留样。用 Windows 上的 Python 启动器时，把命令开头的 `python` 换成 `py`。仓库已提供数值版的[完整特征表](outputs/p1-1207/features.csv.gz)。

要复现 CommentR 核验，把三个 `Sampled_*.json` 放到 `data/raw/CommentR/`，运行 `python src/inspect_data.py` 和 `python src/preprocess.py commentr`。[作者样本目录](https://github.com/FDUDataNET/Comment-Robert/tree/main/sampled_data) · [字段核验结果](outputs/commentr_inspection.json) · [清洗统计](outputs/commentr_cleaning.json)

## 复现模型实验需要的文件

P2 的原始指标和交接说明已归档。训练、预测代码及固定的训练、验证、测试文件仍在 P2 原交接包中，仓库内可以复现 P1 的清洗、特征提取与 p1-v1 划分。正式的融合模型比较需要沿用 P2 的固定划分、训练规模和评价口径。[模型实验材料清单](experiments/baselines/README.md#训练与预测材料)

RedNote-Vibe 派生特征与统计沿用原数据的 CC BY-NC 4.0 许可。论文与来源链接见[数据说明](docs/p1-12-04.md#来源)。
