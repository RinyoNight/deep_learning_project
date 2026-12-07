# 中文社交平台上的 AI 文本识别

一篇小红书笔记里，标点多少、换不换行、有没有重复用词，能给文本分类提供多少线索？我们用 RedNote-Vibe 做人工笔记和 AI 笔记的二分类，先比较字符特征、文体特征和中文 BERT，再用这些结果检验融合模型。B 站的几条真实回复留作答辩案例。

目前有两套实验记录。P2 的基线成绩来自旧划分，测试集有 1,717 篇。后来整理的 `p1-v1` 测试集有 1,718 篇。引用成绩时请写明版本。融合模型和全量 BERT 的成绩待补。[三条基线的原始结果](experiments/baselines/README.md)

下面是 p1-v1 全部 11,452 篇笔记的正文长度。人工笔记的中位数是 365 个字符，AI 笔记是 364 个。我们选数据时就在每个主题内按长度配过平，两类笔记在这张图里本来就应该差不多长。

![人工和 AI 笔记的正文长度分布，每 50 个字符一组](outputs/p1-final/01-lengths.png)

## 第一次运行

使用 Python 3.12，在仓库根目录打开终端。从作者的数据目录下载下面两个文件，按图放好。外层项目文件夹可以放在任意位置。[RedNote-Vibe 数据下载](https://drive.google.com/drive/folders/1T8JV-DmIo7SI8pBOPeuiQvXzFwe8ns--?usp=sharing)

```text
data/raw/RedNote-Vibe/
    training_set_human.jsonl
    training_set_aigc.jsonl
```

```bash
python -m pip install -r requirements-data.txt
python src/preprocess.py rednote
python src/freeze_data.py
python src/verify_frozen_data.py data/processed/p1-v1
```

最后一条命令应显示 `PASS`，并列出 8,016 条训练数据、1,718 条验证数据和 1,718 条测试数据。生成的 JSONL 和标准化器都在 `data/processed/p1-v1/`。Windows 若使用 Python 启动器，可将命令开头的 `python` 换成 `py -3.12`。

还没下载笔记时，也可以先用 `python -m unittest discover -s tests -v` 检查本机能否运行数据验收和工作簿复核的小样例。

## 组内文件

| 用途 | 去哪里找 |
| --- | --- |
| 查数据怎么来的、如何划分 | [数据说明](docs/data.md)、[最初的选数记录](docs/p1-12-04.md) |
| 给模型读取正文和 18 维文体特征 | [P2 数据接口](outputs/p1-final/README.md)、[P3 特征定义](docs/p1-12-05-07.md) |
| 引用三条基线的指标 | [原始 CSV 和交接 PDF](experiments/baselines/README.md) |
| 回查 P4 提出的 13 条疑问 | [复核记录](evaluation/p4-review/README.md) |
| 给 P5 准备汇报和演示 | [三张统计图及图注](outputs/p1-final/P5-eda-p1-v1.zip)、[五条 B 站案例](evaluation/bilibili/README.md) |

P2 的完整训练源码、模型权重和原划分在组内交接包中。仓库可独立运行数据清洗、特征提取、划分验收和绘图。原始笔记按数据作者的 CC BY-NC 4.0 许可使用。[数据作者与许可](https://github.com/ydli-ai/RedNote-Vibe)
