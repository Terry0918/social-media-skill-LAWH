---
name: lawyerh-media-rewrite
description: 自媒体多体裁改写与无损压缩 Skill｜lawyerh-media-rewrite（黄泰瑜 / 懂点技术的黄律师 / LAWH 出品）。提炼自 ZCode + 便宜优先多轮高分实战：先写信息密度充足的「公众号母盘」，再按气口与旁证配额无损压缩派生为「长视频口播（950–1150 字）」和「短视频口播（380–440 字）」。重点解决说话碎片化、缺主语、AI 味重、假老练过渡词与漏掉关键数字/边界问题。与公文 Skill（lawyerh-written-rigor-zh）彻底区分。
license: Custom MIT with Anthropic/Claude Restriction
metadata:
  author: "黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）"
  repo: "https://github.com/Terry0918/social-media-skill-LAWH"
  version: "1.0.0"
  language: "zh-CN"
---

# `lawyerh-media-rewrite`｜自媒体改写与无损压缩 Skill（母盘 → 长视频 → 短视频）

> **定位区别**：
> - 本 Skill（**`lawyerh-media-rewrite`**）专管**自媒体内容**：公众号长文、长视频口播、短视频口播，核心追求**完整信息密度 + 自然口语节奏 + 强开场钩子 + 无损压缩**。
> - 正式公文/法律文书/商业报告请改用 **[`lawyerh-written-rigor-zh`](../lawyerh-written-rigor-zh/SKILL.md)**（严谨书面语、无热梗反问、守公文逻辑链）。

## 一、核心两段式流水线（提炼自 `ZCode + 便宜优先` 高分范式）

详细规范见 [`references/compression-pipeline.md`](references/compression-pipeline.md) 与 [`references/voice-and-completeness.md`](references/voice-and-completeness.md)。

1. **阶段 1｜先立「公众号母盘」（保留最大信息量与硬证据）**
   - 动笔前先锁**事实边界卡**（硬事实 / 出处 / 待核项 / 禁编红线）；
   - 目标：把事情的起因、数据、反差、影响、另一面转折和落地结论讲完整；
   - **宁完整不碎切**：每个自然段用完整主谓句推进，把条件和出处（`据某机构`、`待核`）轻融进句内，**禁止单开免责段**。
2. **阶段 2｜从母盘「重写式无损压缩」派生双视频口播（严禁机械删段拼接！）**
   - **长视频口播（950–1,150 字，含标题）**：
     - 保持母盘主线顺序；
     - 嵌入 **8–12 条旁证**（每条 2–3 句、≤50 字、带简短出处），讲完即回主线；
     - 保留 1 个画面感细节、1 个生活狠比喻、1–2 个高音反问。
   - **短视频口播（380–440 字，含标题）**：
     - **正文第 1 句严禁重复标题**；
     - 严卡 **2 秒（狠钩子）→ 5 秒（反直觉转折）→ 10 秒（大信息量）**；
     - 只打穿 **1–2 个最重锚点**，嵌入 **4–5 条母盘已有旁证**（每条 1 句、简短带出处），不新增母盘外任何数字。

## 二、说话更完整、更有人味的 6 条铁律

1. **每句有明确主语**：禁用 `更头疼的是… / 更难受的是… / 网上的测评看了一堆…` 无主语泛起手。
2. **合并碎片电报体**：别把一句顺畅的话硬切三四截；长短交错，读出声一口气接得上。
3. **删说明书/清单腔**：禁用 `第一件事…第二件事…先挑…再用向导…最后揭晓…`；用真实因果和转折推进。
4. **用具体事实和生活比喻说话**：少堆形容词和参数，用日常比喻一秒听懂（例：`像把门框焊在墙上，想拓宽得先拆墙`）。
5. **拉黑 AI 腔、假老练与对比套话**：
   - 禁：`值得注意的是`、`赋能`、`抓手`、`闭环`、`毋庸置疑`、`总而言之`、`大家好`、`今天我们来聊聊`；
   - 禁假老练过渡：`这一点得认`、`分寸咱得说清楚`、`多留个心眼别碰红线就行`；
   - 禁对比套话：`不是……而是……`、`这不是……这是……`、`并非……只是……`、`与其说……不如说……`；
   - 禁旧机械口号：`踩一脚刹车`、`拉通看三笔账`、`可接下来这件事才是关键`；
   - 禁正文反引号 `` ` `` 与镜头/表情括号脚本（如 `[停顿]`、`（笑）`）。
6. **成稿前强制两轮回读**：第 1 轮核事实与数字零新增、待核照写待核；第 2 轮大声顺读去碎句、去 AI 腔、补主语。自检过程不写进正文。

## 三、衔接工作台

- 多版本对比与逐句精校：接入 **[`lawyerh-rewrite-workbench` v4](../lawyerh-rewrite-workbench/SKILL.md)**；
- 多 Agent / 多模型盲选打分：接入 **[`lawyerh-media-arena`](../lawyerh-media-arena/SKILL.md)**；
- 每天热点选点起稿：接入 **[`lawyerh-hot-topic-radar`](../lawyerh-hot-topic-radar/SKILL.md)**。

## 四、改稿反馈与偏好数据库（默认仅存本地，确认后再自愿贡献）

详细规范见仓库 [`CONTRIBUTING_DATA.md`](../CONTRIBUTING_DATA.md)，配套零依赖脚本见 [`scripts/feedback_db.py`](scripts/feedback_db.py)。每当用户改完稿、给出评分或指出不喜欢的表达后，Agent **必须按以下 3 步执行**：

1. **先写入用户本地数据库并解释低分参数**
   - 调用 `feedback_db.py` 记录本次 **`Agent / 模型 / 思考或成本档位 / 体裁 / 评分 / 喜欢的句型 / 明确拒绝或否认的句型`**，同步生成 `preference_db.sqlite`、`preference_db.jsonl`、`preference_db.csv`（Excel/WPS 直开）与脱敏版 `transparent_preview.md`。
   - 对低分项（≤3 分）主动用大白话解释：这类风格在当前文档的评分里偏低，说明大家做公众号、长视频、短视频时往往比较不喜欢、容易觉得生硬或有 AI 味，已先记入本地避坑库。
2. **先让用户亲眼查看「透明版」与本地数据库**
   - 告知本地 4 种格式文件位置，并出示已自动剔除本地路径、手机号与邮箱等敏感信息的 `transparent_preview.md`（“只会展示上传了哪个脱敏样本、用了什么模型档位以及偏好/拒绝句型”）。
3. **征询是否愿意公开分享（共同维护者署名 + 可自愿留联系方式 + 微信直传）**
   - 明确询问：*“如果你用了一段时间觉得这套工具不错，看完本地透明版确认没问题后，愿意把这份脱敏后的原数据分享出来，协助我们一起实践和改进 Skill 吗？更新合入后，我们会记录你的信息，把你加入 `CONTRIBUTORS.md` 共同维护者 / 贡献者名单，你也可以自愿留下联系方式（如 GitHub、公众号、微信号等）。”*
   - **会用 GitHub**：前往 [GitHub Issues](https://github.com/Terry0918/social-media-skill-LAWH/issues) 上传透明版 MD / CSV / JSONL 或提 PR；
   - **不会用 GitHub**：直接加**黄律师微信 `13580920607`**（二维码见仓库首页 `README.md`），把导出的 `MD` / `Excel CSV` / `JSON` 文档直接微信发给黄律师，核验后同样会更新合入。
   - **红线**：未获用户明确确认，严禁静默上传或自动 push。

---
<sub>维护者：黄泰瑜（科思 AI｜FDE 工程师，执业律师，欧盟 GDPR 认证 DPO，《法律人AI应用场景指南——腾讯AI法律应用实践白皮书》作者）· 致谢黄崧律师「法穿」（[`Lawyer-ray/FachuanHybridSystem`](https://github.com/Lawyer-ray/FachuanHybridSystem)）及众开源项目启发 · 欢迎 Issue 或微信 `13580920607` 交流。</sub>
