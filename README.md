# `social-media-skill-LAWH`｜`lawyerh-*` 中文写作与自媒体开源 Skill 套装

> **作者 / 出品人**：黄泰瑜（懂点技术的黄律师 / `lawyerh` / `LAWH` / `Terry0918`）  
> **署名约定**：本套 `lawyerh-*` 系列 Skill 由黄泰瑜原创整理并开源，使用、二次修改或分享衍生模板时请保留作者署名与本仓库地址。  
> **开源协议**：基于 MIT 修改的自定义协议（**明确排除 Anthropic 与 Claude**），详情见 [`LICENSE`](LICENSE) 与 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

<p align="center">
  <a href="https://github.com/Terry0918/social-media-skill-LAWH/issues">欢迎提 Issue / 反馈建议</a> ·
  <a href="#一先看这张表你的场景该用哪个-skill">场景速查</a> ·
  <a href="#二6-大-lawyerh--skill-逐个详解是什么--怎么用--交付什么">6 大模块详解</a> ·
  <a href="#六同作者其他开源项目">更多开源项目</a> ·
  <a href="#七关于作者">关于作者</a> ·
  <a href="#九联系作者与交流合作">联系作者</a>
</p>

---

## 一、先看这张表：你的场景该用哪个 Skill？

很多人第一次打开仓库容易晕，其实**按你手头在干哪一步选就行**，6 个模块各司其职、互不抢活：

```mermaid
flowchart LR
    A["1. 找选题 / 盯热点<br/>lawyerh-hot-topic-radar"] --> B["2. 写稿 / 一鱼三吃压缩<br/>lawyerh-media-rewrite"]
    B --> C["3. 多 AI 同题遮名盲测<br/>lawyerh-media-arena"]
    B --> D["4. 多稿并排逐句精校<br/>lawyerh-rewrite-workbench v4"]
    C --> D
    D --> E["5. 反 AI 检测回执（可选）<br/>lawyerh-zhuque-check"]
    F["写公文 / 法律文书 / 正式报告<br/>lawyerh-written-rigor-zh v2.1"] --> D
```

| 你此刻的真实场景 | 该用哪个模块 | 一句话区别 |
|---|---|---|
| 每天想盯多个行业的热点、筛出值得拍的题，点一下就发给 Agent 写稿 | **[`lawyerh-hot-topic-radar/`](lawyerh-hot-topic-radar/SKILL.md)** | 固定标准本地工作台（`热点池 → 预备题 → 派单`），支持**自定义任意行业频道与关键词**，不限 AI |
| 有了一个选题或长素材，要写成**公众号长文 + 长视频口播 + 短视频口播** | **[`lawyerh-media-rewrite/`](lawyerh-media-rewrite/SKILL.md)** | 专管**自媒体口语化完整表达**：先立母盘，再无损压缩派生双视频，少碎片、有主语、去 AI 味 |
| 手头有好几个 AI / 模型 / 提示词，想公平比比**哪个写得更像人话** | **[`lawyerh-media-arena/`](lawyerh-media-arena/SKILL.md)** | 遮名随机打乱 + 五档打分 + 好/差段双向留评 + 自动写本地 `JSONL` 偏好库 + `1080w` 长图 |
| 已经生成了好几版改写稿，想**左右并排对着原稿逐段逐句挑毛病、改定稿** | **[`lawyerh-rewrite-workbench/`](lawyerh-rewrite-workbench/SKILL.md)** | **v4.0.0 固定壳 + 数据分离**：冻结原文台账、常显横滚、整段改写、逐句精校与本地 JSON 保存 |
| 要写或改**公文、法律意见书、商业报告、正式邮件/方案**（不是自媒体） | **[`lawyerh-written-rigor-zh/`](lawyerh-written-rigor-zh/SKILL.md)** | 严谨现代书面中文：**无口播热梗**，专治逻辑断层、跳步硬转、僵硬无主语与假老练公文套话 |
| 写完稿件，想独立打包丢去**朱雀反 AI 检测**并汇总统计报告 | **[`lawyerh-zhuque-check/`](lawyerh-zhuque-check/README.md)** | 与写作/盲测完全解耦：只生成待测纯文本队列、回执 CSV 与 HTML 报告（不绕验证码、不伪造分） |

---

## 二、6 大 `lawyerh-*` Skill 逐个详解（是什么 / 怎么用 / 交付什么）

### 1. [`lawyerh-hot-topic-radar/`](lawyerh-hot-topic-radar/SKILL.md) — 标准热点监控工作台 v2.0

- **它是什么**：告别“每次让 AI 生成一个一次性网页”的**固定前端壳 + 零依赖本地 JSON 持久化服务**（`app/` + `scripts/radar_server.py`）。
- **适用场景**：每天盯多个领域热点（如 AI 合规、商业财经、出海电商、开源工具等），先全量汇聚到「热点池」，再按**自选频道与关键词**筛选，挑中的收入「预备题」，确认后一键生成派单提示词交给 **当前会话** 或指定多 Agent。
- **不适用场景**：已确定具体底稿、只需要精校改句时，直接用 `lawyerh-rewrite-workbench`。
- **怎么用**：
  ```bash
  # 推荐：启动标准本地持久化工作台（数据存在仓库外独立目录，支持刷新读回）
  python lawyerh-hot-topic-radar/scripts/radar_server.py \
    --data-dir ./my_radar_data \
    --port 8822
  # 浏览器打开 http://127.0.0.1:8822/

  # 可选：离线导出单份纯净示例 HTML
  python lawyerh-hot-topic-radar/scripts/build_hot_radar.py \
    --data lawyerh-hot-topic-radar/examples/sample_radar/radar_sample.json \
    --no-author --out output/hot_radar.html
  ```
- **直接体验**：[离线中性示例](lawyerh-hot-topic-radar/examples/sample_radar/demo_hot_radar.html)（无个人名与隐私）｜`channels.json` / `items.json` / `dispatches.jsonl` 持久化结构见 [`SKILL.md`](lawyerh-hot-topic-radar/SKILL.md)。

---

### 2. [`lawyerh-media-rewrite/`](lawyerh-media-rewrite/SKILL.md) — 自媒体改写与无损压缩 Skill

- **它是什么**：一套专门面向自媒体的两段式写作与压缩规范，提炼自 **`ZCode + 便宜优先`** 多轮实战与真实盲评反馈。
- **适用场景**：围绕同一个选题或热点素材，按 **「公众号母盘（完整证据与逻辑）→ 长视频口播（950–1,150 字，8–12 条旁证带出处）→ 短视频口播（380–440 字，4–5 条旁证，首句禁重复标题）」** 重写与无损压缩。
- **不适用场景**：公文、合同、法律文书或正式报告（请用下面的 `lawyerh-written-rigor-zh`）。
- **怎么用**：把 [`SKILL.md`](lawyerh-media-rewrite/SKILL.md) 装进你的 Agent Skill 目录（或直接把 `SKILL.md` + `references/` 附在任务提示词里），要求模型按阶段 1（只交母盘 + 事实核对）→ 阶段 2（由母盘派生双视频口播）执行。
- **核心交付**：规范文档见 [`compression-pipeline.md`](lawyerh-media-rewrite/references/compression-pipeline.md)（压缩配额与红线）与 [`voice-and-completeness.md`](lawyerh-media-rewrite/references/voice-and-completeness.md)（补主语、少碎片电报体、删说明书腔、去假老练过渡词与 AI 套话）。

---

### 3. [`lawyerh-rewrite-workbench/`](lawyerh-rewrite-workbench/SKILL.md) — 改写对比工作台 v4.0.0

![改写对比工作台 v4 看板](docs/screenshots/07_workbench_v4_board.png)

- **它是什么**：固定模板（`scripts/v4/` 的 HTML 壳、CSS、JS）+ 独立数据文件（`window.BOARD_DATA`）分离的多列精校看板。**换新一批文章只换 `*_data.js`，旧评分、批注、星标、列顺序与列勾选全部保留。**
- **适用场景**：你已经有了底稿与多份 AI/人工改写稿，希望像 Excel 一样冻结最左「原文原稿 · 事实台账」，右侧并排多列、鼠标滚轮直接横滚（底部常显 `14px` 滚动条），点段打开整段改写浮窗、点句逐句修改、对标题/小标题/引语/段落五档打分，并一键导出定稿 MD / 备份 JSON / 复盘 JSONL。
- **怎么用**：
  ```bash
  # 从配置构建（示例为中性素材，无个人名）
  python lawyerh-rewrite-workbench/scripts/build_rewrite_workbench_v4.py \
    --config lawyerh-rewrite-workbench/examples/sample_v4/board.json \
    --no-author \
    --out output/demo_v4.html
  ```
- **直接体验**：[示例工作台](lawyerh-rewrite-workbench/examples/sample_v4/demo_v4.html) · [多列看板示例](lawyerh-rewrite-workbench/examples/sample_v4/demo_columns_v4.html)（含手机静态版 `demo_columns_v4_static.html`）· [空白模板](lawyerh-rewrite-workbench/examples/blank_v4/) · [v4.0.0 更新说明](docs/releases/v4.0.0.md)

---

### 4. [`lawyerh-media-arena/`](lawyerh-media-arena/SKILL.md) — 自媒体盲选大擂台

![Round7 五档盲选界面实拍](docs/screenshots/02_round7_5tier_ui.png)

- **它是什么**：同题并发盲测与个人偏好沉淀工作台。把多个模型 / 多个 Agent / 多套 Skill 的稿件藏起作者名并随机打乱顺序，供你公平打分并沉淀自己的好/差段偏好库。
- **适用场景**：① 评估新搭的 **Harness（工作台）**；② 盲测刚发布的新**模型**；③ 验证新改的 **Skill / 提示词** 到底是变好了还是改碎了。
- **核心能力**：五档独立打分（最好 5 → 差 1）、点「喜欢/不喜欢」均可留评语、支持**外层标黄/红条/绿条着色 + 句级 `<mark>` 高亮 + 悬停秒出速览卡片**、`单篇精评 / 快速 2 篇 / 快速 3 篇`（可固定最左翻页）、自动写本地 `JSONL` 偏好库、导出 `1080w` 竖屏榜单长图。
- **怎么用**：
  ```bash
  # 启动盲选看板（纯净中性咖啡示例，无个人名）
  python lawyerh-media-arena/scripts/preference_server.py \
    --dir lawyerh-media-arena/examples/sample_blind_arena \
    --db-dir lawyerh-media-arena/local_db \
    --port 8811

  # 用引导式向导发起你自己的多 Agent / 多模型盲测
  python lawyerh-media-arena/scripts/wizard.py

  # 导出 1080px 竖屏榜单长图（适配公众号 / 竖屏短视频）
  python lawyerh-media-arena/scripts/export_long_image.py \
    --summary-json <汇总统计.json> \
    --out leaderboard_1080w.png
  ```
- **直接体验**：[纯净盲选示例](lawyerh-media-arena/examples/sample_blind_arena/demo_arena_v33_sample.html)（3 匿名示例 × 3 赛道 = 9 稿）· [计算方法与权重说明](lawyerh-media-arena/METHODS.md)

---

### 5. [`lawyerh-written-rigor-zh/`](lawyerh-written-rigor-zh/SKILL.md) — 公文与正式文章去 AI 味（完整自然 v2.1）

- **它是什么**：源自同作者独立开源项目 [`Terry0918/written-rigor-zh`](https://github.com/Terry0918/written-rigor-zh)（完整 v1.11.0 快照保留于 [`legacy-v1/written-rigor-zh/`](lawyerh-written-rigor-zh/legacy-v1/written-rigor-zh/README.md)），并融合多轮真实写作盲测升级至 **v2.1**。
- **适用场景**：公文、法律意见书、分析报告、正式邮件、项目方案、制度与对外说明。重点解决 **“逻辑不顺、跳步硬转、僵硬无主语、电报体碎片、防御免责垃圾段、假老练过渡词”**。
- **与自媒体 Skill 的边界**：不引入口播热梗与调侃，保持严谨、平实、克制且“像专业负责人当面交代事情”的现代中文书面语。
- **怎么用**：加载 [`SKILL.md`](lawyerh-written-rigor-zh/SKILL.md) 与 [`logic-flow-and-anti-ai-v2.md`](lawyerh-written-rigor-zh/references/logic-flow-and-anti-ai-v2.md)；配套检查脚本（`lint_text.py` / `flow_check.py` / `personal_corpus.py`）位于 `legacy-v1/written-rigor-zh/scripts/`。

---

### 6. [`lawyerh-zhuque-check/`](lawyerh-zhuque-check/README.md) — 朱雀反 AI 检测独立模块

- **它是什么**：与写作、盲测完全解耦的独立检测辅助模块，用于批量整理待测文本队列与统计回执结果。
- **适用场景**：想把任意 `runs/` 成稿规范打包送往朱雀等反 AI 检测工具记录真实检测结果、生成独立 HTML 对比报表（绝不绕过登录/验证码，未检测一律如实标“待测”）。
- **怎么用**：
  ```bash
  python lawyerh-zhuque-check/scripts/prepare_zhuque_batch.py \
    --runs-dir <你的稿件目录> \
    --out-dir <输出队列目录>
  ```

---

## 三、降 AI 味原理与真实盲测成绩（为什么这样做管用）

![真实原句前后对比与4步降AI味原理](docs/screenshots/06_before_after_real_quotes.png)

1. **旧“狠词”指标已证伪**：早期手工整理的 24 个网感词（旧 `SHARP_VERBS`，如 `踩一脚刹车 / 拉通看三笔账`）在 Round7（61 条好段 vs 75 条差段）中出现频率两边都是 `0.49`（区分度 `1.00×`），**硬塞口号反而制造新的 AI 味**。
2. **真正拉开差距的要素**：具体数字（`2.56×`）、带引号原话（`2.38×`）、句内轻条件词（`1.57×`）、完整主谓句与自然因果承接，以及**第 2 轮独立回读改稿**（同底模 `DeepSeek-Flash` 下多轮回读的 `ZCode UI` 比单轮直出高出 **2.00–2.33 分**）。
3. **更多实测截图与报告**：
   - [Round7 15 模型 45 篇总榜长图](docs/screenshots/01_round7_leaderboard_1080w.png) · [深度分析与风格权重报告（脱敏版）](reports/Round7_45篇真实盲评深度分析与个人风格权重报告.md)
   - [Round6 六赛道盲选揭晓](docs/screenshots/03_round6_6track_revealed.png) · [Round8 V4 从零写热点复盘](docs/screenshots/04_round8_v4_scoreboard.png) · [v3.2 自然气口对照台](docs/screenshots/05_v32_natural_flow_workbench.png)
   - [社交媒体 Skill 与盲测开源交付总报告](reports/社交媒体Skill与盲测开源交付总报告.md) · [朱雀待测队列示例](lawyerh-zhuque-check/reports/round7_batch/zhuque_report.md)

---

## 四、本地偏好数据库与原数据共建（默认仅存本地，鼓励分享一起维护）

> 完整规范见 [`CONTRIBUTING_DATA.md`](CONTRIBUTING_DATA.md)，共同维护者与贡献者名单见 [`CONTRIBUTORS.md`](CONTRIBUTORS.md)。

**默认隐私原则**：当你在改稿或盲测后给出了评分、标记了喜欢/不喜欢的句子或调整了参数，Skill 会**先只保存在你自己的本地电脑**（绝不静默上传）。

**鼓励共享实践**：如果你觉得这套工具好用、并且已经用了一段时间，我们非常欢迎你把自己的**脱敏原数据**（模型/Agent 档位、评分分布、喜欢与拒绝的句型规律）公开分享出来，用来一起检验和改进 Skill。你可以随时通过下面 **3 步** 安全确认：

1. **记录并解释低分风格**：通过 [`feedback_db.py`](lawyerh-media-rewrite/scripts/feedback_db.py) 记录你使用的 **`Agent / 模型 / 思考或成本档位 / 评分 / 喜欢的句型 / 明确拒绝或否认的句型`**，同时导出 **SQLite / JSONL / Excel CSV / 脱敏 `transparent_preview.md`** 四种常用格式，并说明哪些风格评分偏低（这类风格在公众号、长视频、短视频里往往是大家普遍不喜欢、容易出戏的写法）。
2. **先给你看「透明版」本地数据**：明确展示脱敏预览文档（自动剔除本地路径、手机号与邮箱等敏感信息，仅包含参数与句型统计/脱敏摘要），让你看完心里有底。
3. **自愿分享 → 核验更新 → 加入共同维护者名单（可留联系方式）**：
   - **会用 GitHub**：直接前往 [GitHub Issues](https://github.com/Terry0918/social-media-skill-LAWH/issues) 上传透明版 `MD` / `CSV` / `JSONL` 或提 PR；
   - **不会用 GitHub 也没关系**：直接加**黄律师微信 `13580920607`**（二维码见文末），把导出的 `MD` / `Excel CSV` / `JSON` 文档直接微信发给黄律师即可；
   - **核验合入与共同维护者署名**：收到并核验脱敏后，我们会把有效数据与改进更新到项目里，同时记录你的信息，**把你加入 [`CONTRIBUTORS.md`](CONTRIBUTORS.md) 的共同维护者 / 贡献者名单**，你也可以**自愿留下联系方式或主页**（如 GitHub、公众号、微信号等，不想留也可以只写昵称）。

```bash
# 把改写工作台/盲选台导出的 JSONL 汇入本地偏好数据库并生成透明版预览
python lawyerh-media-rewrite/scripts/feedback_db.py \
  --db-dir ./my_pref_db \
  ingest --input rewrite_feedback_v3.jsonl \
  --agent "ZCode" --model "便宜优先" --tier "最高" --genre "公众号"
```

---

## 五、欢迎 Issue / PR / 一起改进

这个项目仍在持续实战迭代中，非常欢迎你通过以下方式参与：

- **提交 Bug / 界面优化建议**：前往 [GitHub Issues](https://github.com/Terry0918/social-media-skill-LAWH/issues) 提单（附复现步骤、浏览器截图或控制台报错更便于快速修复）。
- **分享你的盲测样本 / 行业模板**：欢迎提交不含个人隐私与真实客户信息的**中性示例包**、新行业监控频道预设，或新的改写压缩规则 PR。
- **提出新场景需求**：如果你在做播客脚本、小红书图文、跨境出海内容或其他垂类工作流，欢迎在 Issue 留言说说痛点，我会优先考虑收进 `lawyerh-*` 套装。

> 提交 PR 前请自检：① 不包含真实姓名、手机号、私人聊天记录或 API Key；② 新增示例保持零隐私中性素材；③ 沿用仓库现有许可条款并保留作者署名。

---

## 六、同作者其他开源项目

除本仓库外，我还开源了以下面向 **中文写作、企业数据合规与民商事执行律师** 的实用项目，欢迎一起 Star / Issue：

| 项目 | 简介 |
|---|---|
| **[`social-media-skill-LAWH`](https://github.com/Terry0918/social-media-skill-LAWH)**（本仓） | `lawyerh-*` 自媒体热点监控、改写压缩、多 Agent 盲测与对比工作台 6 模块套装 |
| **[`written-rigor-zh`](https://github.com/Terry0918/written-rigor-zh)** | 严谨中文书面语与交付质量 Skill：拆解、计划、分析、耦合、生成、审校 |
| **[`DataPass`](https://github.com/Terry0918/DataPass)** | 渡数 · 中文离线 GDPR 工作台：企业分步填报、律师复核、数据流筛查与可导出工作底稿 |
| **[`zhixingbao-open`](https://github.com/Terry0918/zhixingbao-open)** | 执行宝开源版：企业背调 + 执行中心分析，财产线索四轮递进方法论、六道成本闸门、FastAPI 前后端与背调 Skill |
| **[`enforcement-lawyer-advisory-suite`](https://github.com/Terry0918/enforcement-lawyer-advisory-suite)** | 执行律师专家顾问团：面向中国民商事执行律师的 7 个可独立安装 Skill 套件（按证据等级标注，不编造引文与页码） |

---

## 七、关于作者

<table>
<tr>
<td width="220" valign="top" align="center">
  <img src="docs/author/huang_taiyu_portrait.jpg" width="200" alt="黄泰瑜律师形象照" />
  <br />
  <sub>黄泰瑜（懂点技术的黄律师）</sub>
</td>
<td valign="top">

- **身份与团队**：**黄泰瑜律师**（`lawyerh` / `LAWH` / `Terry0918`），**科思 AI｜FDE 工程师**、**广东科思律师事务所 人工智能法研究中心 高级研究员 / 顾问**；
- **教育与资格**：**东莞理工学院软件工程专业**背景（曾有 5 年软件工程相关经历），**西南政法大学硕士研究生在读**；执业律师、**欧盟 GDPR 认证 DPO（数据保护官）**、**腾讯官方认证 OPC 从业者**；
- **核心业务方向**：**计算机犯罪 / 技术刑事风险、企业数据合规与个人信息保护、AI 落地合规**（同时深耕民商事强制执行与拒执罪）；
- **开源工具与实务沉淀**：牵头整理企业刑事合规工具套件（刑事红线速查表、五级风险动作红绿灯、刑事风险评估报告模板、风险自查 50 问），并在多家软件、互联网与智能硬件企业用于技术团队内训与自查；
- **写作与宣讲**：参与撰写 **《法律人AI应用场景指南——腾讯AI法律应用实践白皮书》**；入围**广东省律师协会 AI 应用技能大赛决赛**；主讲**惠州市第三届数据应用创新大赛配套培训**，多次在**清远、东莞、深圳**等地律师协会及大湾区头部律所开展 AI 实务专题宣讲；
- **开源理念**：把办案、写作、审稿与多 Agent 协作中踩过的坑沉淀成可复现的 Skill 与本地工具，少讲空话、多交能直接跑起来的东西。

</td>
</tr>
</table>

<details>
<summary>点击查看完整讲师介绍卡（惠州政数局宣讲 PPT 第 4 页原图）</summary>
<br />
<img src="docs/author/huang_taiyu_speaker_card.png" width="760" alt="黄泰瑜律师讲师介绍卡" />
</details>

## 八、致谢与开源寄语

### 特别致谢：「法穿」的开源精神激励

特别感谢 **黄崧律师** 及其开源法律科技项目 **[`法穿 SI Copilot`（`Lawyer-ray/FachuanHybridSystem`）](https://github.com/Lawyer-ray/FachuanHybridSystem)**（GitHub 主页：[`github.com/Lawyer-ray`](https://github.com/Lawyer-ray)，“推动法律科技行业进步”）。正是看到同行律师愿意毫无保留地把方法、工具与工程经验开放出来，我才下定决心把这一整套从无数轮盲测、改稿和踩坑里打磨出来的 Skill 与工作台彻底整理开源，而不是锁在自己电脑里独自使用。

### 逐项致谢本仓库引用与致敬的全部开源项目

经全仓逐项核对，本仓库内代码、文档、规范与示例涉及的所有外部开源项目、第三方工具与公开来源逐一列明如下（**仅借鉴方法思路、调用说明或链接引用，未复制第三方代码、提示词或语料库**；各项目详细版本、许可文件与使用边界见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) 与 [`sources.md`](lawyerh-written-rigor-zh/legacy-v1/written-rigor-zh/references/sources.md)）：

#### 1. 跨端自动化与基础运行依赖（2 项）

| 项目 / 依赖 | 协议 | 用途与致谢 |
|---|---|---|
| **[`iFurySt/open-computer-use`](https://github.com/iFurySt/open-computer-use)**（npm: [`open-computer-use`](https://www.npmjs.com/package/open-computer-use) / `ocu`） | MIT | 感谢提供跨平台开源 Computer Use CLI 与 stdio MCP 服务，帮助本仓库支持在多 Agent 桌面客户端间自动化执行评测流程（本仓仅写安装与调用说明，不含其源码或二进制） |
| **`Pillow`（PIL）** | 上游开源协议 | 感谢 Python 图像处理库支持 `lawyerh-media-arena/scripts/export_long_image.py` 导出 `1080px` 竖屏榜单长图（未内置源码） |

#### 2. 中文写作、去 AI 味、公文与法律校对上游开源项目（11 项）

均源自本仓库内置 `lawyerh-written-rigor-zh`（原 `written-rigor-zh`）的 [`references/sources.md`](lawyerh-written-rigor-zh/legacy-v1/written-rigor-zh/references/sources.md)，逐个致谢：

| # | 项目 | 许可 | 启发与致谢 |
|---|---|---|---|
| 1 | **[`wocessade/gongwen-writing-skill`](https://github.com/wocessade/gongwen-writing-skill)** | MIT | 感谢启发“动笔前先选文种，想清楚收件人读完要办什么事”的起草顺序 |
| 2 | **[`maoningwood/gongwen`](https://github.com/maoningwood/gongwen)** | MIT | 感谢提醒打开成品逐页核对中文字体与实际排版效果（通用模板参数不直接视为国标） |
| 3 | **[`blader/humanizer`](https://github.com/blader/humanizer)** | MIT | 感谢提供按问题分类对读原句与改句、识别虚假对立、限定叠加和意义夸大的审校思路 |
| 4 | **[`ai-zixun/humanizer-zh`](https://github.com/ai-zixun/humanizer-zh)** | MIT | 感谢启发在段落层面通读复核翻译腔、机械结尾和重复套话 |
| 5 | **[`syydaniel/renwei`](https://github.com/syydaniel/renwei)** | MIT | 感谢启发初稿先定一句话主张与因果链、区分熟悉套话与最短路径压缩、对照改稿前后「一 + 量词」/连接词/逗号变化、积累本地表达库并防止改过头 |
| 6 | **[`geekjourneyx/md2wechat-skill`](https://github.com/geekjourneyx/md2wechat-skill)** | 自定义 Source Available | 感谢参考编辑强度分级与对照方式（本仓独立定义轻校、标准、深改三档，无代码/提示词/词库移植） |
| 7 | **[`Youchu-lawhub/gutachten-civil-case`](https://github.com/Youchu-lawhub/gutachten-civil-case)** | Apache 2.0 | 感谢启发从具体请求出发，逐项拆解可查明的成立条件、已知事实与可能异议 |
| 8 | **[`K-Dense-AI/scientific-agent-skills`](https://github.com/K-Dense-AI/scientific-agent-skills)** | MIT | 感谢启发核查主张与原始证据是否相称、回到原始记录校对引文 |
| 9 | **[`AiverAiva/zhlinter`](https://github.com/AiverAiva/zhlinter)** | MIT | 感谢启发按语境区分中英文标点、单位、符号和专名（仅提示，不全局硬改） |
| 10 | **[`KKKKhazix/khazix-skills`](https://github.com/KKKKhazix/khazix-skills)** | MIT | 感谢 `khazix-writer` 启发原文与修改稿对照、分层自查与“读到卡顿回改”的复查方法 |
| 11 | **[`KKKKhazix/human-writing`](https://github.com/KKKKhazix/human-writing)** | MIT | 感谢启发主干先出现、动作顺势承接、长定语拆开、朗读回看和“先保留成立部分”的句法工艺 |

#### 3. 同作者基础开源项目、外部检测服务与公开示例来源

- **同作者基础项目**：[`Terry0918/written-rigor-zh`](https://github.com/Terry0918/written-rigor-zh)（v1.11.0 完整快照保留于 [`lawyerh-written-rigor-zh/legacy-v1/written-rigor-zh/`](lawyerh-written-rigor-zh/legacy-v1/written-rigor-zh/README.md)；本仓内统一适用根目录自定义 MIT 修改版，排除 Anthropic 与 Claude）。
- **外部反 AI 检测入口**：[腾讯朱雀 AI 检测助手](https://matrix.tencent.com/ai-detect/ai_gen_txt)（`lawyerh-zhuque-check/` 对接的公开合规检测入口，不含任何绕过登录/验证码/反爬代码）。
- **公开示例议题来源**：感谢微信公众号「数字生命卡兹克」《AI正在校园里，制造一种新的不公平》（2026-12-21 [虎嗅网授权转载](https://www.huxiu.com/article/4915144.html)）作为 `round7_campus_ai` 改写对照的公开议题来源（版权归原作者所有，本仓仅保留结构化事实台账与来源链接，不含原作者整篇正文）。
- **规范与方法参照**：另感谢《党政机关公文处理工作条例》与《党政机关公文格式》等公开标准、王泽鉴先生《民法学说与判例研究》的问题分析方法，以及公有领域英文小说对克制判断与句式控制的启发（具体链接见 [`sources.md`](lawyerh-written-rigor-zh/legacy-v1/written-rigor-zh/references/sources.md)）。

也衷心感谢每一位 Star、提 Issue、分享脱敏偏好参数、以及在微信和评论区提出直白批评的朋友。好的工具从来不是一个人闭门写出来的，希望我们都能多一点开放分享的精神，把真实可用的中文 AI 写作与工作流生态越做越好。

## 九、联系作者与交流合作

| 渠道 | 信息 |
|---|---|
| **作者** | 黄泰瑜（懂点技术的黄律师 / `lawyerh` / `LAWH` / `Terry0918`） |
| **微信号** | `13580920607` |
| **联系电话** | `13580920607` |
| **GitHub** | https://github.com/Terry0918/social-media-skill-LAWH |
| **微信二维码** | <img src="docs/contact/wechat_qr.png" width="210" alt="黄律师微信二维码（广东 东莞）" /> |

---

## 许可说明（重要）

本仓库内全部原创模块**统一使用基于 MIT 修改的自定义协议（含 Anthropic / Claude 排除条款，非标准 OSI MIT）**，详情见 [`LICENSE`](LICENSE) 与 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。外部第三方工具继续遵循各自上游原协议。
