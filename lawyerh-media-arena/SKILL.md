---
name: lawyerh-media-arena
description: 自媒体大擂台｜启动自媒体流程｜一题三稿｜lawyerh-media-arena（黄泰瑜 / 懂点技术的黄律师 / LAWH 出品）。把同一个选题或素材同时丢给多个 Agent / 多个模型 / 多版 Skill，遮名匿名打乱、五档打分（最好 5 → 差 1）、好段和差段都可留评论与标签并自动写入本地 JSONL 偏好库，用来测试新 Harness、新模型和新 Skill 的真实自媒体写作表现。
license: Custom MIT with Anthropic/Claude Restriction
metadata:
  author: "黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）"
  repo: "https://github.com/Terry0918/social-media-skill-LAWH"
  version: "3.2.0"
  language: "zh-CN"
---

# `lawyerh-media-arena`｜自媒体大擂台 Skill（自然顺滑 v3.2）

> **作者署名**：黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）  
> **开源仓库**：https://github.com/Terry0918/social-media-skill-LAWH  
> **使用提示**：本 Skill 由黄泰瑜（`lawyerh`）原创整理并开源；复用或二次分发请保留作者署名与仓库出处。协议基于 MIT 修改，明确排除 Anthropic 与 Claude。

## 一、核心脚本复用路径

本 Skill 的看板构建、偏好接收、引导向导与 `1080w` 竖屏长图导出脚本已统一收编在本目录 [`scripts/`](scripts/)：
- `build_arena_page.py`：生成五档盲选看板（**支持点「☆ 喜欢」后留评论/亮点标签 + 点「✕ 不喜欢」勾选或手写原因**）
- `preference_server.py`：本地 `127.0.0.1` 自动接收并落盘 `preference_db.jsonl`、`preference_state.json`、`evaluation_report_latest.md`
- `wizard.py`：引导式 5 步多 Agent / 多模型盲测向导
- `export_long_image.py`：导出 `1080px` 竖屏榜单长图 PNG

## 二、3 大核心用途

1. **测新 Harness（新工作台 / Agent）**：验证新搭工作台在真实写公众号和口播、多轮回读改稿上的真实水平。
2. **测新模型**：同题匿名 PK，破除品牌滤镜与参数吹捧。
3. **测新 Skill（新提示词 / 规范）**：统一旧提示词跑一轮，换上新 Skill 再跑一轮，公平对比改动到底有没有用。

## 三、自然顺滑 v3.2 写法（精要）

- **双模式分流**：模式 A（热点锐评：禁报出处腔、禁堆参数、用画面比喻）；模式 B（案例故事：先讲人与选择，再落规则与法律）。
- **降 AI 味 4 步**：锁事实边界（不单开免责段） → 双模式分流 → 砍套话/跨句“不是…而是…”/假老练过渡词（`这一点得认 / 分寸咱得说清楚 / 踩一脚刹车 / 拉通算三笔账`） → 强制第 2 遍回读 + 人工好差段反馈库持续纠偏。
- **短视频铁律**：不念数据表格、不甩内部黑话、不硬念英文仓库名，把事情讲顺讲清楚。

> 若手里已有 1 篇满意底稿、想把改写稿和原稿做 Excel 式冻结首列横向对照，请改用同仓 **`lawyerh-rewrite-workbench`**。

## 盲测结果沉淀与自愿贡献（默认只存本地）

盲选评分结束后，可使用 [`lawyerh-media-rewrite/scripts/feedback_db.py`](../lawyerh-media-rewrite/scripts/feedback_db.py) 将导出的评分 JSONL 沉淀到本地专用数据库（`SQLite` / `JSONL` / `Excel CSV` / 脱敏 **`transparent_preview.md`**），记录所用 **`Agent / 模型 / 档位 / 评分 / 喜欢句型 / 明确拒绝的句型`**。

向用户汇报结果时必须：① 用大白话解释哪些低分风格是大家做公众号、长视频、短视频普遍不喜欢的；② 先展示本地数据库与无敏感信息的「透明版」供核验；③ 鼓励在共享使用一段时间后自愿公开脱敏原数据，并询问是否愿意分享出来协助改进（核验更新后将记录你的信息，把你加入 [`CONTRIBUTORS.md`](../CONTRIBUTORS.md) **共同维护者 / 贡献者名单**，支持自愿留下联系方式；不会用 GitHub 可直接加黄律师微信 **`13580920607`** 发送 `MD` / `CSV` / `JSON` 文档）。详见 [`CONTRIBUTING_DATA.md`](../CONTRIBUTING_DATA.md)。
