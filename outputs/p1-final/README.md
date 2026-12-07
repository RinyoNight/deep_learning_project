# p1-v1 数据和汇报用图

## P2 数据包

在仓库根目录运行以下命令。使用 Python 3.12，原始数据的文件名和放置位置见[首页](../../README.md)。

```bash
python -m pip install -r requirements-data.txt
python src/preprocess.py rednote
python src/freeze_data.py
python src/verify_frozen_data.py data/processed/p1-v1
```

`data/processed/p1-v1/` 下会出现三个 JSONL、`metadata.json` 和 `scaler.pkl`。读第一条训练样本，可以这样检查字段和向量长度。

```python
import json
from pathlib import Path

with Path("data/processed/p1-v1/train.jsonl").open(encoding="utf-8") as file:
    row = json.loads(next(file))
print(row["label"], len(row["styl_feat"]))
```

第二个数应为 18。训练直接读取 `styl_feat`，这列已经标准化。单条新正文要先清洗、提取相同顺序的特征，再调用本版 scaler 的 `transform`。[18 项特征说明](../../docs/p1-12-05-07.md)、[标准化器](scaler.pkl)

验收脚本会逐行比对已发布划分对应的正文、标签和顺序，检查三个集合之间以及与 P4 留样之间的重复，再重算特征和训练集的标准化参数。最后用一个 CPU 分类器试读数据。预期输出为训练 8,016 条、验证 1,718 条、测试 1,718 条。P2 的本地接入仍由本人确认。[固定清单](../../data/splits/p1-v1.json)、[校验值](metadata.json)

## P5 图表包

[下载三张 PNG 和图注](P5-eda-p1-v1.zip)

| 图 | 可以在汇报里讲什么 |
| --- | --- |
| [正文长度](01-lengths.png) | 冻结版里，人工笔记的正文长度中位数为 365 字符，AI 笔记为 364。两张小图共用纵轴，区间占比按各自类别计算。 |
| [标签占比](02-labels.png) | 人工、AI 各 5,726 篇，正好各占一半。这个比例来自抽样设计。 |
| [文体特征核密度曲线](03-stylometry-kde.png) | 只看训练集的 8,016 篇。左图是标点，右图是重复二元组。横轴为占比，纵轴为概率密度。两组曲线重叠的范围里，两类文章都有。 |

重新绘图时运行下面的命令。脚本会一起更新 ZIP 里的图片和图注。需要指定中文字体时可加 `--font 字体文件路径`。

```bash
python src/plot_final_eda.py data/processed/p1-v1 outputs/p1-final
```
