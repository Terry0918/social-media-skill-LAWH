# `social-media-skill-LAWH`｜`lawyerh-*` 中文写作与自媒体开源 Skill 套装

> **作者 / 出品人**：黄泰瑜（懂点技术的黄律师 / `lawyerh` / `LAWH` / `Terry0918`）  
> **署名约定**：本套 `lawyerh-*` 系列 Skill 由黄泰瑜原创整理并开源，使用、二次修改或分享衍生模板时请保留作者署名与本仓库地址。  
> **开源协议**：基于 MIT 修改的自定义协议（**明确排除 Anthropic 与 Claude**），详情见 [`LICENSE`](LICENSE) 与 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

## 联系作者 / 交流合作

| 渠道 | 信息 |
|---|---|
| **微信号** | `13580920607` |
| **联系电话** | `13580920607` |
| **微信二维码** | `【待放入：docs/contact/wechat_qr.png】` |
| **GitHub** | https://github.com/Terry0918/social-media-skill-LAWH |

## `lawyerh-*` 全系统一目录结构（6 大模块）

| 目录 | 定位 | 解决什么真实痛点 |
|---|---|---|
| **[`lawyerh-hot-topic-radar/`](lawyerh-hot-topic-radar/SKILL.md)** | **热点监控台 v2.0（标准固定工作台 + Skill）** | **告别一次性 HTML**：固定 `app/` 前端壳 + `radar_server.py` 本地 JSON 持久化；支持**自定义任意行业监控频道与关键词**（不限 AI），标准流转：`热点池 → 预备题 → 派单生成`（默认当前会话或指定多 Agent） |
| **[`lawyerh-media-rewrite/`](lawyerh-media-rewrite/SKILL.md)** | **自媒体改写与无损压缩 Skill** | **专管自媒体口语化完整表达**：提炼自 `ZCode + 便宜优先` 实战，先立「公众号母盘」→ 重写压缩为「长视频（950–1,150 字）」与「短视频（380–440 字）」，保主语、少碎片、带旁证、去 AI 味 |
| **[`lawyerh-rewrite-workbench/`](lawyerh-rewrite-workbench/SKILL.md)** | **改写对比工作台 v4.0.0** | **固定模板 + 数据分离的多列精校看板**：冻结首列原文台账、14px 常显横滚条 + 滚轮横滑、单行极简顶栏、五档评分、整段改写与逐句精校、本地 JSON 自动保存与定稿导出 |
| **[`lawyerh-media-arena/`](lawyerh-media-arena/SKILL.md)** | **自媒体大擂台**（盲测打分 + 偏好沉淀 + 1080w 长图） | **同题多 Agent / 多模型遮名盲评**：测新工作台、新模型、新 Skill；五档打分 + 外层标黄批注 + 悬停速览，自动写本地 `JSONL` 偏好库 |
| **[`lawyerh-written-rigor-zh/`](lawyerh-written-rigor-zh/SKILL.md)** | **公文与正式文章去 AI 味（完整自然 v2.1）** | **专治公文“逻辑不顺、僵硬碎片”**：与自媒体 Skill 彻底分开；强化“删标题还能接上”、结论先行、完整主谓句、自然克制有人味与双轮回读 |
| **[`lawyerh-zhuque-check/`](lawyerh-zhuque-check/README.md)** | **朱雀反 AI 检测独立模块** | 把任意 `runs/` 打包为纯文本队列与回执 CSV 并生成 HTML 报告（绝不绕过验证码、不伪造分数） |

> 完整开源体验入口：[热点监控台示例](lawyerh-hot-topic-radar/examples/sample_radar/demo_hot_radar.html) · [改写对比工作台 v4 示例](lawyerh-rewrite-workbench/examples/sample_v4/demo_v4.html) · [多列看板示例](lawyerh-rewrite-workbench/examples/sample_v4/demo_columns_v4.html) · [盲选擂台纯净示例](lawyerh-media-arena/examples/sample_blind_arena/demo_arena_v33_sample.html)

---

## 先体验改写对比工作台 v4.0.0

![改写对比工作台 v4 看板](docs/screenshots/07_workbench_v4_board.png)

下载仓库后，用 Chrome 或 Edge 打开 [示例工作台 HTML](lawyerh-rewrite-workbench/examples/sample_v4/demo_v4.html)（`demo_v4_data.js` 放同一目录）；想看多列看板可打开 [多列示例](lawyerh-rewrite-workbench/examples/sample_v4/demo_columns_v4.html)（`demo_columns_v4_data.js` 同目录，带手机静态版 `demo_columns_v4_static.html`）。最左是只读的「原文原稿 · 事实台账」（可收起），右侧并排多列改写稿：滚轮直接横滚（Shift+滚轮同样，Alt+滚轮上下，←/→ 翻列），列头 ◀ ▶ 翻列、⠿ 拖动排序；段尾「→ 整段」打开整段改写浮窗，点句子逐句改（改句、标签、评语、★、候选句）；标题 / 小标题 / 引语 / 强调句 / 段五档评分；「列 ▾」自选 15 列内任意列，「保存 ▾」里可保存到本地 JSON 文件、备份、导出 JSONL / 复盘 MD、导入。

工作台分三层：**固定模板**（`scripts/v4/` 的 HTML 壳、CSS、JS，不随内容变）、**数据文件**（`window.BOARD_DATA = {...}` 的 `*_data.js`，每批只换它，也可 `?data=别的.js`）、**评审状态**（`localStorage` 按批次日期分键 + 可选本地 JSON）。换新一批文章不用重做页面，旧评分、批注、星标、列顺序与列勾选都还在。

在仓库根目录运行以下命令即可从示例配置重建页面。请把自己的稿件放在独立目录，生成的数据文件含全文。

```bash
python lawyerh-rewrite-workbench/scripts/build_rewrite_workbench_v4.py --config lawyerh-rewrite-workbench/examples/sample_v4/board.json --no-author --out output/demo_v4.html
```

[空白模板](lawyerh-rewrite-workbench/examples/blank_v4/) · [用法、数据格式与迁移](lawyerh-rewrite-workbench/SKILL.md) · [更新说明](docs/releases/v4.0.0.md) · [版本记录](lawyerh-rewrite-workbench/CHANGELOG.md) · [保留的 v3 示例和说明](lawyerh-rewrite-workbench/examples/README.md)

工作台由黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）出品，沿用 [Custom MIT with Anthropic/Claude Restriction](LICENSE)。[仓库主页](https://github.com/Terry0918/social-media-skill-LAWH)

---

## 原理拆解：我们到底是怎么降低「AI 味」的？

很多人只看总榜分数，最常问三个问题：**“你说的‘狠词’到底是什么？‘你×’又是什么？Skill 到底怎么降低 AI 味的？”** 这里直接摊开讲实话，不造黑话：

![真实原句前后对比与4步降AI味原理](docs/screenshots/06_before_after_real_quotes.png)

### 1. 先解释两个容易误解的旧指标
- **「狠词（旧 `SHARP_VERBS`）」到底是什么？**：早期（Round6 后）手工整理的 24 个所谓“有网感/有劲词”，例如 `踩一脚刹车`、`拉通看`、`算一笔账`、`稳不过`、`卷不过`、`干不过`、`甩出来`、`摊到桌上`、`拆明白`、`干烧`、`卡脖子`、`交卷`、`红线`、`氪金` 等（完整词表见 [`scripts/build_arena_page.py`](huang-media-rewrite-arena/scripts/build_arena_page.py)）。**Round7 实测 61 条好段 vs 75 条差段后发现：两边出现频率都是 `0.49`（区分度 `1.00×`），彻底无效！** 更糟的是，模型把 `踩一脚刹车 / 拉通算三笔账` 当成固定口号满篇复读，反而制造了新的 AI 味。
- **「对话（`你×`）」到底是什么？**：只是代码统计正文里 `“你”` 字出现了几次，用来粗看 AI 是在“居高临下播报新闻”还是“面对面聊天”。好段平均 `0.61` 次/段、差段 `0.39` 次/段（`1.56×`）。**但它只是辅助参考**，硬塞“你”字同样假；真正决定像不像人话的，是**具体数字 + 原话对白 + 顺滑逻辑**。

### 2. 实际降低 AI 味的 4 步机制（Skill v3.2 怎么实现的）
1. **先锁事实边界（不瞎编 + 不单开免责段）**：动笔前强制拆清「硬事实 / 待核边界 / 禁编红线」；把“据受访者回忆 / 可能”轻融在句内，**禁止**单开一段写“以下都是转述、不是我亲历”拖垮节奏。
2. **双模式分流（不一套八股套所有题）**：热点锐评走**模式 A**（禁报出处腔、禁堆技术参数，用生活比喻讲结果）；案例故事走**模式 B**（先完整讲人与选择，再落规则与法律）。
3. **砍套话 + 拉黑假老练 AI 过渡词**：自动扫除三类最容易出戏的句式：
   - 典型 AI 腔：`值得注意的是`、`赋能`、`抓手`、`闭环`、`毋庸置疑`、`总而言之`、`希望对大家有帮助`、`大家好/今天我们来聊聊`；
   - 显性及跨句对比套话：`不是……而是……`、`这不是……这是……`、`并非……只是……`、`与其说……不如说……`；
   - 盲评实测高频翻车的假老练过渡词：`这一点得认`、`分寸咱得说清楚`、`分寸我也摆清楚`、`多留个心眼别碰红线就行`。
4. **多轮回读自检 + 人工好/差段 JSONL 反馈闭环**：写完不直接交卷，强制执行第 2 遍回读改稿（实测同底模 `DeepSeek-Flash`，多轮回读的 `ZCode UI` 比单轮直出高出 **2.00–2.33 分**）；再把人亲手标出来的「喜欢/不喜欢」写回本地 `JSONL`，下一轮喂给 AI 持续进化。

### 3. 真实原句对照（翻车 vs 好段）

| 类型 | 真实原句切片（未美化） | 为什么这样判 |
|---|---|---|
| **差段（旧口号反噬）** | “最后，我作为律师，得给你踩一脚刹车。” | 机械复读旧推荐词 + 硬端架子 |
| **差段（报三笔账）** | “拉通看下来，这事至少有三笔账。第一笔是技术账……第二笔是规则账……” | 哪怕总榜冠军稿，套公式照样被标红 |
| **差段（假老练 AI 腔）** | “模型强归强，这一点得认。” / “当然，分寸咱得说清楚。” | 评审原话批注：“什么什么得认，这就是标准的 AI 味啊” |
| **差段（单开免责段）** | “文章里有几位学生，我按自己的理解重新讲一遍，都只是转述，不是我亲历的事。” | 啰嗦免责，打断阅读与口播节奏 |
| **好段（具体+情绪）** | “这些Token，在充得起ChatGPT Pro的人眼里可能根本不算什么，落到这位同学身上，却是一天一天的自由。” | 具体对比落到人身上，克制有后劲 |
| **好段（原话+轻边界）** | “小贺说，直接给我CPU干烧了，至于吗，至于吗。据小贺回忆，那组最终分数比小贺那组高了快10分。” | 鲜活原话直出，“据回忆”轻融句内 |
| **好段（大白话比喻）** | “以前咱使唤 AI，特像带了个每天失忆的实习生。窗口一关全忘……现在它开始带出更聪明的徒弟。” | 零术语，一秒听懂技术变化 |

---

## 真实盲测成绩与截图一览（Round6 → Round7 → Round8 → v3.2）

### 1. Round7：15 个模型/工作台 × 3 体裁 = 45 篇五档盲评总榜（`1080w` 导出长图）

- **核心结论**：挂载 Skill 后 **14/14 组**零禁用词、零冒充亲历；同底模 `DeepSeek-Flash` 下，**`ZCode UI`（4.33/5）比无 Skill 对照组（1.67/5）高出 2.66 分，比单轮直出高出 2.00–2.33 分**。
- **反直觉发现**：旧「狠词计数」区分度为 `1.00×`（彻底失效），真正拉分的是**具体数字（2.56×）、带引号原话（2.38×）、自然条件词（1.57×）、`你` 字对话感（1.56×）**；而 `AI味重` 占了全部差段的 **84%（63/75）**。

![Round7 15模型盲评总榜长图](docs/screenshots/01_round7_leaderboard_1080w.png)

### 2. 五档盲选 + 好/差段双向标注界面实拍

一键切换赛道、逐篇五档打分、段落悬浮标「喜欢 / 不喜欢」、查看透明规则与词库、导出 **`1080w` 竖屏长图 PNG / 偏好 JSONL / Markdown 报告**。

![Round7 五档盲选界面实拍](docs/screenshots/02_round7_5tier_ui.png)

### 3. Round6：六赛道独立盲选揭晓汇总（22 条好段）

爆款二创改写场景下，V1/V2 短视频、长视频、公众号六个赛道独立打乱盲选，手动揭晓后展示真实底模映射。

![Round6 六赛道盲选揭晓汇总](docs/screenshots/03_round6_6track_revealed.png)

### 4. Round8 V4：从零写热点盲测（诚实复盘为什么翻车）

不回避低分：当我们把冷冰冰的参数台账直接喂给模型从零写热点时，4 组均分跌到 `1.33–2.67/5`（11 好段 / 44 差段）。正是通过这轮差段批注，抓出了“报出处腔、参数轰炸、假老练 AI 过渡词（`这一点得认` / `分寸咱得说清楚`）”三大病根。

![Round8 V4 热点五档盲选看板](docs/screenshots/04_round8_v4_scoreboard.png)

### 5. v3.2 自然气口对照台（实录原稿 vs 去碎句扩顺版）

结合 6 分 48 秒真人实录声学拆解与 `v3.1` 偏碎纠偏，最终定型为 **`自然顺滑模式 v3.2`**：拒绝长难句播报腔，也不硬剁成干瘪电报体。

![v3.2 自然气口对照台](docs/screenshots/05_v32_natural_flow_workbench.png)

---

## 独立子项目导航

| 子项目 | 定位 | 独立协议 |
|---|---|---|
| [`lawyerh-hot-topic-radar/`](lawyerh-hot-topic-radar/README.md) | 热点监控台（Skill + 固定壳 HTML）：每日监控、一键选点生成派单 | [Custom MIT with Anthropic/Claude Restriction](LICENSE) |
| [`lawyerh-media-rewrite/`](lawyerh-media-rewrite/README.md) | 自媒体改写与无损压缩 Skill：母盘 → 长视频 → 短视频，完整口语化少碎片 | [Custom MIT with Anthropic/Claude Restriction](LICENSE) |
| [`lawyerh-rewrite-workbench/`](lawyerh-rewrite-workbench/README.md) | 多稿对照 v4.0.0：固定壳 + 数据分离、常显横滚、整段改写、逐句精校与定稿导出 | [Custom MIT with Anthropic/Claude Restriction](LICENSE) |
| [`lawyerh-media-arena/`](lawyerh-media-arena/README.md) | 五档盲选大擂台 + 引导式向导 + 自动偏好数据库（JSONL）+ 1080w 长图导出 | [Custom MIT with Anthropic/Claude Restriction](LICENSE) |
| [`lawyerh-written-rigor-zh/`](lawyerh-written-rigor-zh/README.md) | 公文与正式文章去 AI 味（完整自然 v2.1，含原 `written-rigor-zh` v1.11.0 快照） | [Custom MIT with Anthropic/Claude Restriction](LICENSE) |
| [`lawyerh-zhuque-check/`](lawyerh-zhuque-check/README.md) | 朱雀反 AI 检测独立模块：纯文本队列、回执 CSV 与独立 HTML 报告 | [Custom MIT with Anthropic/Claude Restriction](LICENSE) |

## 交付与实测报告

- [社交媒体 Skill 与盲测开源交付总报告](reports/社交媒体Skill与盲测开源交付总报告.md)
- [Round7 45 篇真实盲评深度分析与个人风格权重报告（脱敏版）](reports/Round7_45篇真实盲评深度分析与个人风格权重报告.md)
- [Round7 15 组 45 篇客观指标对比报告](lawyerh-media-arena/examples/round7_campus_ai/reports/Round7_全模型15组45篇对比报告.md)
- [计算方法与权重说明（METHODS.md）](lawyerh-media-arena/METHODS.md)
- [朱雀反 AI 检测 Round7 待测队列报告（45 篇待测）](lawyerh-zhuque-check/reports/round7_batch/zhuque_report.md)

## 一分钟跑起来

```bash
git clone https://github.com/Terry0918/social-media-skill-LAWH.git
cd social-media-skill-LAWH

# 0) 生成并打开极简「热点监控台」（只换 *_data.js 即可日常更新）
python lawyerh-hot-topic-radar/scripts/build_hot_radar.py \
  --data lawyerh-hot-topic-radar/examples/sample_radar/radar_sample.json \
  --no-author \
  --out output/hot_radar.html

# 1) 体验「改写对比工作台 v4.0.0」（只换 board_data_*.js）
python lawyerh-rewrite-workbench/scripts/build_rewrite_workbench_v4.py \
  --config lawyerh-rewrite-workbench/examples/sample_v4/board.json \
  --no-author \
  --out output/demo_v4.html

# 2) 体验「盲选大擂台」五档盲选看板（含偏好库自动写入 JSONL）
python lawyerh-media-arena/scripts/preference_server.py \
  --dir lawyerh-media-arena/examples/sample_blind_arena \
  --db-dir lawyerh-media-arena/local_db \
  --port 8811

# 3) 用向导对你的新文章发起多 Agent / 多模型盲测
python lawyerh-media-arena/scripts/wizard.py

# 4) 生成 1080px 竖屏榜单长图（适配公众号 / 竖屏短视频）
python lawyerh-media-arena/scripts/export_long_image.py \
  --summary-json <你的汇总统计.json> \
  --out leaderboard_1080w.png

# 5) 独立打包待测稿件给朱雀反 AI 检测
python lawyerh-zhuque-check/scripts/prepare_zhuque_batch.py \
  --runs-dir lawyerh-media-arena/examples/round7_campus_ai/runs \
  --out-dir lawyerh-zhuque-check/reports/round7_batch
```

## 许可说明（重要）

本仓库内全部原创模块（含 `lawyerh-rewrite-workbench/`）**统一使用基于 MIT 修改的自定义协议（含 Anthropic / Claude 排除条款，非标准 OSI MIT）**，详情见 [`LICENSE`](LICENSE) 与 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。外部第三方工具（如 `open-computer-use`）继续遵循各自上游原协议。
