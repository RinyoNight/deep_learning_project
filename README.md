# deep_learning_project

课程选题为「融合 Transformer 与文体特征的中文 AI 文本识别」。第一阶段先验证文本来源、清洗规则和训练数据的适用范围。当前使用 RedNote-Vibe 作为有标签的中文社媒笔记基准，保留 CommentR 作为待核验来源的微博短评论材料。B 站评论作为后续应用案例。

- [12 月 5–7 日 P1 文体特征、统计图和 P4 复核结果](docs/p1-12-05-07.md)
- [12 月 4 日 P1 交接与数据决策](docs/p1-12-04.md)
- [CommentR 字段核验](outputs/commentr_inspection.json) · [清洗统计](outputs/commentr_cleaning.json)
- [RedNote-Vibe 清洗及抽样统计](outputs/rednote_cleaning.json)

## 本地复现

在仓库根目录运行。Python 3.9+，数据脚本只用标准库。

1. 将三个 CommentR 样本 JSON 放入 `data/raw/CommentR/`。可从 [CommentR 作者样本目录](https://github.com/FDUDataNET/Comment-Robert/tree/main/sampled_data) 获取。
2. 将 `training_set_human.jsonl` 和 `training_set_aigc.jsonl` 放入 `data/raw/RedNote-Vibe/`。使用 [作者的数据目录](https://drive.google.com/drive/folders/1T8JV-DmIo7SI8pBOPeuiQvXzFwe8ns--?usp=sharing)。
3. 运行对应命令。Windows 上可将 `python` 换成 `py`。

```bash
python src/inspect_data.py
python src/preprocess.py commentr
python src/preprocess.py rednote
```

脚本将汇总统计打印到终端，清洗结果写入 `data/cleaned/`。该目录及原始数据目录已加入 Git 忽略规则。仓库包含复现代码、汇总统计和引用链接。保留正文的数据及人工复核样本在本地生成和审阅，遮盖规则只能移除部分可识别信息。
