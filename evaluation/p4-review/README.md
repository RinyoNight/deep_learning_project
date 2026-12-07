# 200 篇笔记的复核记录

P4 收到的样本含人工和 AI 笔记各 100 篇。工作簿第二张表记了 13 条读起来与来源标签不一致的样本。4 篇人工笔记用了广告话术，读起来像 AI。另有 9 篇生成笔记，因为口吻日常或细节具体，被认为像真人。导出的 CSV 保留了 P4 原话和工作簿行号。[13 条观察](observations.csv)

P1 按源文件行号逐条回查，200 篇的正文清洗结果、主题和来源标签均能对应，包括上述 13 篇。标签因此沿用数据作者提供的来源。工作簿没有填写每条笔记的隐私检查结论。[200 条回查结果](../../outputs/p1-1207/p4_audit.csv)

## 重做回查

按首页生成清洗文件后，将组内的 `复核记录.xlsx` 放在项目根目录，运行以下命令。输出按 `sheet1_row` 对应工作簿，`matches_source` 为 1 表示与原来源记录吻合。

```bash
python src/review_audit.py 复核记录.xlsx data/cleaned/rednote_review.jsonl data/raw/RedNote-Vibe outputs/p1-1207/p4_audit.csv
```
