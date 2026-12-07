# P1 数据与图表交接 · p1-v1

## P2 数据包

在仓库根目录用 Python 3.12 执行。先按项目首页把两份 RedNote-Vibe 文件放到 `data/raw/RedNote-Vibe/`。

```bash
python -m pip install -r requirements-data.txt
python src/preprocess.py rednote
python src/freeze_data.py
python src/verify_frozen_data.py data/processed/p1-v1
```

目录 `data/processed/p1-v1/` 会生成 `train.jsonl`、`val.jsonl`、`test.jsonl`、`scaler.pkl` 和 `metadata.json`。包含正文的 JSONL 在本地生成。GitHub 提供固定划分、脚本、标准化器和本次生成文件的参考校验信息。[划分清单](../../data/splits/p1-v1.json) · [scaler.pkl](scaler.pkl) · [字段顺序及文件校验值](metadata.json)

P2 接入时只需读取 `text`、`label`、`styl_feat`。批量读入后文体张量形状为 `(样本数, 18)`，可以按模型需要转成 float32。该列已经标准化。自己导出的特征可使用本版的 scaler 转换一次。使用已有 10 维 MLP 权重时需要它对应的 10 项提取器与原标准化器。

本次已用本地加载验收脚本检查三个集合的字段、行数、重复和留样隔离，按正文重算 18 维特征，核对训练集拟合的均值和尺度，并跑通 scikit-learn 分类器的训练与验证集读取。P2 个人环境的接入结果待其确认。旧基线与 `p1-v1` 的划分文件应配套记录。[数据来源、清洗和划分说明](../../docs/data.md)

## P5 图表包

[下载三张 PNG 和图注](P5-eda-p1-v1.zip)

| 图 | 汇报口径 |
| --- | --- |
| [正文长度分布](01-lengths.png) | 全部 11,452 篇。按 50 字符分组，纵轴为各长度区间占各自来源类别的比例。清洗后的正文长度中位数分别为人工 365、AI 364 字符。 |
| [来源标签占比](02-labels.png) | 人工与生成各 5,726 篇。两类各占 50% 来自配平步骤。 |
| [文体特征 KDE](03-stylometry-kde.png) | 仅使用 8,016 篇训练笔记。标点占比与字符二元组重复占比的两组曲线有重叠。横轴为原始比例换算成的百分数，纵轴为概率密度。 |

图表用 Python 的 Matplotlib 和 SciPy 绘制。复现命令如下。若系统缺少已识别的中文字体，可用 `--font` 指定字体文件。

```bash
python src/plot_final_eda.py data/processed/p1-v1 outputs/p1-final
```
