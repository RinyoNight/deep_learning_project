# B 站评论示例

这一组留给答辩。比如先读一句“车万大法好”，再看一条列出视频章节时间的回复，请观众说说自己的判断依据，最后展示来源。下表中的编号对应[五条示例原文](samples.jsonl)。

| 编号 | 内容 | 为什么这样标 |
| --- | --- | --- |
| BL-H01 | 翻了几千条评论才找到想看的回复 | 发表于 2017 年 |
| BL-H02 | “车万大法好” | 发表于 2018 年 |
| BL-H03 | 从 AV 号换到 BV 号的感慨 | 发表于 2020 年 |
| BL-A01 | 带视频章节时间戳的回复 | 开发者公开的自动回复截图，节录三个时间点 |
| BL-A02 | 讨论视频彩蛋的短回复 | 同一开发者公开的另一条回复，按截图转录 |

前三条来自「字幕君交流场所」评论区。我们按早期发布时间把它们列为人工对照，作者本人没有逐条确认。JSONL 同时给出评论编号、所属楼层和北京时间日期，可回到评论区查证。[原视频](https://www.bilibili.com/video/BV1xx411c7mD/)、[评论来源](https://api.bilibili.com/x/v2/reply?type=1&oid=2&pn=1&sort=2)

后两条取自插件作者在项目中标注的实际运行效果。原图已打码，数据中用 `is_excerpt` 标记节录。可以对照[作者说明](https://github.com/bronyacccxz/dsh-bilibili-reply/blob/85a92410e41b2110920f7510446b79a9106b985b/README.md#实际效果)、[时间戳回复](https://github.com/bronyacccxz/dsh-bilibili-reply/blob/85a92410e41b2110920f7510446b79a9106b985b/examples/01-timestamps.png)和[彩蛋回复](https://github.com/bronyacccxz/dsh-bilibili-reply/blob/85a92410e41b2110920f7510446b79a9106b985b/examples/02-emotion.png)。

五条评论的年代、话题和长度差别很大，因此只作定性展示，单独存放，不参与训练或准确率统计。
