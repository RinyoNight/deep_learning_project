# B 站评论 · 答辩定性示例

[下载 5 条样本 JSONL](samples.jsonl)

| ID | 内容和来源依据 |
| --- | --- |
| BL-H01 | 2017 年的真实回复，用户说自己翻了几千条评论。日期早于目前常用生成式聊天工具普及时间，作人工代理样本。 |
| BL-H02 | 2018 年的真实回复，正文为「车万大法好」。同样按发布时间作为人工代理依据。 |
| BL-H03 | 2020 年的真实评论，讨论 AV 号切换为 BV 号。按发布时间作为人工代理依据。 |
| BL-A01 | AI 回复插件作者公开的实际效果，列出视频章节和时间戳。取截图中完整可读的三个时间点。 |
| BL-A02 | 同一作者公开的另一条短回复，提及视频彩蛋。正文从截图转录。 |

三条早期评论来自「字幕君交流场所」评论区，记录了回复 ID、所属楼层 ID 与北京时间日期。使用时通过日期说明人工代理依据。日期无法提供逐条作者确认。[B 站视频](https://www.bilibili.com/video/BV1xx411c7mD/) · [公开评论返回](https://api.bilibili.com/x/v2/reply?type=1&oid=2&pn=1&sort=2)

两条 AI 样本来自发布者标注为「实际效果」且已打码的 B 站回复截图。它们的来源证据是开发者的项目说明，数据文件以 `is_excerpt=true` 标明片段。[项目说明](https://github.com/bronyacccxz/dsh-bilibili-reply/blob/85a92410e41b2110920f7510446b79a9106b985b/README.md#实际效果) · [章节截图](https://github.com/bronyacccxz/dsh-bilibili-reply/blob/85a92410e41b2110920f7510446b79a9106b985b/examples/01-timestamps.png) · [短回复截图](https://github.com/bronyacccxz/dsh-bilibili-reply/blob/85a92410e41b2110920f7510446b79a9106b985b/examples/02-emotion.png)

答辩时可以先展示一条短回复和一条带时间戳的回复，让观众对照写法，再介绍出处与标注依据。两组评论的时间、话题和长度不同，样本仅用于定性展示。独立存放于 `evaluation/bilibili/`。
