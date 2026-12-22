# 黄律文案 Skill & 多模型盲测擂台（`huang-media-rewrite-arena`）

丢进任意一篇你觉得写得不错的公众号或热点，**一步步引导你**：
1. 选文章与评测数量；
2. 选「无 Skill 对照 / 挂上黄律文案 Skill / **同时对比模式**」；
3. 按需通过 CLI 或开源 **[Open Computer Use](https://www.npmjs.com/package/open-computer-use)** 调度多个 Agent 生成「一题三稿」（公众号母盘 + 长视频口播 + 短视频口播）；
4. 自动生成极简**五档盲选看板**（最好 / 很好 / 一般 / 较差 / 差 + **好段/差段双向标注 + 评语**），打完分手动揭晓看**综合均分榜 & 多维对比总表**；
5. 偏好数据自动写入本地 `preference_db.jsonl`（同时支持一键导出 Markdown 报告与 JSONL 数据库），持续反哺 Skill 越写越懂你！

---

## 引导式 5 步工作流

```mermaid
flowchart LR
    A["1. 投入任意文章/台账<br/>设定限制数量"] --> B{"2. 是否挂载<br/>黄律文案 Skill?"}
    B -->|"冷对比"| C["无 Skill 基准生成<br/>(公众号+长/短视频)"]
    B -->|"Skill 改写"| D["黄律文案 Skill<br/>4 道工序+抛光"]
    B -->|"推荐: 双跑对比"| E["同时跑对照组 + Skill 组"]
    C --> F["3. 多 Agent 执行<br/>CLI / Open Computer Use"]
    D --> F
    E --> F
    F --> G["4. 五档打分 + 好/差段标注<br/>手动揭晓看综合均分看板"]
    G --> H["5. 自动沉淀偏好库<br/>preference_db.jsonl → 迭代 Skill"]
```

---

## 目录说明

- `skills/huang-lawyer-media-rewrite/`：可独立安装的**黄律文案 Skill**（含 `SKILL.md` 与 22 条好段落锚点 `references/style-and-polish.md`）。
- `RUBRIC.md`：**五档等级评分标准 + 好段/差段双向标注标签规范**。
- `prompts/`：无 Skill 对照提示词与 Skill 改写提示词（两阶段：母盘 → 长/短视频）。
- `scripts/wizard.py`：**引导式交互向导**（问完 5 个问题直接生成任务配置并拉起看板）。
- `scripts/build_arena_page.py`：**新版五档盲选看板生成器**（支持任意数量组、好/差段双向勾选、原因标签、手动揭晓出综合平均分榜、自动同步偏好库、并同时生成零泄露分享预测版）。
- `scripts/preference_server.py`：**本地偏好库接收器**（在浏览器打分/勾选好差段时，自动实时落盘到本地 `local_db/preference_db.jsonl`，方便 AI 直接读取学习！）。
- `data/preference_seed.jsonl`：已脱敏公开沉淀的 **Round6 22 条好段落偏好样本**（开箱即可学习什么是用户爱看的表达）。
- `examples/round7_campus_ai/`：**Round7 真实 15 组 45 篇对比样本**（基于「数字生命卡兹克」2026-12-21 公开文章的事实台账——不收录原作者全文，仅收录台账与各模型改写样本，含可交互 `demo_round7_5tier.html`）。

---

## 客观实测结论速览（Round7：15 组 × 3 篇 = 45 篇）

在 **14 个挂载「黄律文案 Skill」的组** 与 **1 个无 Skill 对照组**（同题同底模）对比中：
- **所有 14/14 挂 Skill 组**：禁用词 **0**、冒充亲历 **0**、来源归属 **100%**、回忆边界口径 **100%**、二选一互动 CTA **100%**。
- **无 Skill 对照组（同底模 `minimax-cn/DeepSeek-Flash`）**：命中禁用句式 `不是…而是…`、缺二选一 CTA、对话感（`你` 字仅 8 次）全场最低。
- 详情见 [`examples/round7_campus_ai/reports/Round7_全模型15组45篇对比报告.md`](examples/round7_campus_ai/reports/Round7_全模型15组45篇对比报告.md)。

---

## 如何把多个桌面端 Agent 也拉进来横评（Open Computer Use 路径）

1. 先按上游说明安装开源工具：`npm install -g open-computer-use`（或 `ocu`）。
2. 在你的 Agent 客户端挂载 stdio MCP（`open-computer-use.exe mcp` / `ocu mcp`）。
3. 运行 `python scripts/wizard.py`，勾选“启用桌面端 UI 任务书生成”，它会为每个桌面端 Agent（如 ZCode 等）生成独立任务书，引导你的主控 Agent 通过 `ocu` 投喂并回收成稿。

> 本仓库仅提供调用说明与集成方法，不打包第三方二进制或源码；第三方组件归属详见根目录 [`../THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md)。

## 一起沉淀更好用的偏好库

每次你在看板里勾选「☆ 留这一段」「✕ 不喜欢这段」并打完 5 档分，本地 `preference_db.jsonl` 会自动追加脱敏记录。欢迎去掉个人信息后提交 PR 到 `data/`，大家一起把中文自媒体写作调教得更有人味！
