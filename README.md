# social-media-skill-LAWH

**LAWH（黄泰瑜 / 懂点技术的黄律师）** 个人中文写作、去 AI 味、自媒体对照盲测平台与文案 Skill 开源仓库。

> **这个项目真正解决两个问题：**
> 1. **横向对比盲测打分**：同一个话题、同一个素材，同时喂给多个模型 / 多个 Agent，匿名打乱后按五档（`最好 5 → 差 1`）实评，手动揭晓才看真实底模与分数；
> 2. **好段 / 差段双向沉淀与持续学习**：每篇都能直接给单个段落点「`☆ 喜欢` / `× 不喜欢`」并打原因标签（或手动填理由），自动写入本地偏好数据库（`JSONL`），让 AI 越写越懂你的口吻、少踩你的雷区。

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

## 三个独立子项目导航

| 子项目 | 定位 | 独立协议 |
|---|---|---|
| [`huang-media-rewrite-arena/`](huang-media-rewrite-arena/README.md) | **黄律文案 Skill（现已更新至自然顺滑 v3.2 开源版）** + 引导式 5 步向导 + **五档打分 & 好/差段双向标注盲选看板** + **自动偏好数据库（JSONL）** + **1080w 长图导出** + 脱敏权重样例 `data/personal_weights_LAWH.json` | 自定义 MIT 修改版（见 [`LICENSE`](LICENSE)，排除 Anthropic/Claude） |
| [`written-rigor-zh/`](written-rigor-zh/README.md) | **严谨中文书面语与去 AI 味 Skill**（源自同作者 [Terry0918/written-rigor-zh](https://github.com/Terry0918/written-rigor-zh) `2f039ec`）——适合法律文书、报告、业务说明与公文审校 | 自定义 MIT 修改版（见 [`written-rigor-zh/LICENSE`](written-rigor-zh/LICENSE)，排除 Anthropic/Claude） |
| [`zhuque-ai-check/`](zhuque-ai-check/README.md) | **朱雀反 AI 检测独立模块**——与写作/盲测解耦，把任意 `runs/` 成稿打包为纯文本队列与回执 CSV，并汇总生成独立 HTML 对比看板（绝不绕过验证码/不伪造分数） | 自定义 MIT 修改版（见 [`LICENSE`](LICENSE)） |

## 交付与实测报告

- [社交媒体 Skill 与盲测开源交付总报告](reports/社交媒体Skill与盲测开源交付总报告.md)
- [Round7 45 篇真实盲评深度分析与个人风格权重报告（脱敏版）](reports/Round7_45篇真实盲评深度分析与个人风格权重报告.md)
- [Round7 15 组 45 篇客观指标对比报告](huang-media-rewrite-arena/examples/round7_campus_ai/reports/Round7_全模型15组45篇对比报告.md)
- [计算方法与权重说明（METHODS.md）](huang-media-rewrite-arena/METHODS.md)
- [朱雀反 AI 检测 Round7 待测队列报告（45 篇待测）](zhuque-ai-check/reports/round7_batch/zhuque_report.md)

## 一分钟跑起来

```bash
git clone https://github.com/Terry0918/social-media-skill-LAWH.git
cd social-media-skill-LAWH

# 1) 体验「黄律文案擂台」五档盲选看板（含偏好库自动写入 JSONL）
python huang-media-rewrite-arena/scripts/preference_server.py \
  --dir huang-media-rewrite-arena/examples/round7_campus_ai \
  --db-dir huang-media-rewrite-arena/local_db \
  --port 8811
# 打开 http://127.0.0.1:8811/demo_round7_5tier.html

# 2) 用向导对你的新文章发起多 Agent / 多模型盲测
python huang-media-rewrite-arena/scripts/wizard.py

# 3) 生成 1080px 竖屏榜单长图（适配公众号 / 竖屏短视频）
python huang-media-rewrite-arena/scripts/export_long_image.py \
  --summary-json <你的汇总统计.json> \
  --out leaderboard_1080w.png

# 4) 独立打包待测稿件给朱雀反 AI 检测
python zhuque-ai-check/scripts/prepare_zhuque_batch.py \
  --runs-dir huang-media-rewrite-arena/examples/round7_campus_ai/runs \
  --out-dir zhuque-ai-check/reports/round7_batch
```

## 许可说明（重要）

本仓库内全部原创模块（`huang-media-rewrite-arena/`、`written-rigor-zh/`、`zhuque-ai-check/`）**统一使用基于 MIT 修改的自定义协议（含 Anthropic / Claude 排除条款，非标准 OSI MIT）**，详情见 [`LICENSE`](LICENSE) 与 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。外部第三方工具（如 `open-computer-use`）继续遵循各自上游原协议。
