# social-media-skill-LAWH

**LAWH（黄泰瑜 / 懂点技术的黄律师）** 个人自媒体 AI 改写、去 AI 味与多 Agent 盲测开源项目集合。

> 严谨中文书面语 / 法律文书 / 报告去 AI 味，请访问姊妹仓库（标准 MIT）：**[written-rigor-zh](https://github.com/Terry0918/written-rigor-zh)**。  
> 本仓库专注于：**把一篇爆款公众号/热点新闻改写为「有人味、有立场、可发可录」的个人 IP 一题三稿，并用五档盲测看板横向对比多模型与 Skill 效果。**

## 子项目导航

| 子项目 | 说明 |
|---|---|
| [`huang-media-rewrite-arena/`](huang-media-rewrite-arena/README.md) | **黄律文案 Skill**（公众号母盘 + 长视频 + 短视频 + 第 2 遍抛光）+ 引导式 5 步对比向导 + **五档打分 & 好/差段双向标注盲选看板** + **自动偏好数据库（JSONL）** + Round7 15 组 45 篇真实评测样本 |

## 一分钟跑起来

```bash
git clone https://github.com/Terry0918/social-media-skill-LAWH.git
cd social-media-skill-LAWH/huang-media-rewrite-arena

# 1. 直接启动引导式向导（一步步选文章、限制组数/篇数、是否挂 Skill 或跑对比模式）
python scripts/wizard.py

# 2. 或直接打开已生成的 Round7 15组45篇「五档打分 + 好/差段」示例看板体验！
python scripts/preference_server.py --dir examples/round7_campus_ai --port 8811
# 浏览器打开 http://127.0.0.1:8811/demo_round7_5tier.html
```

## 开源协议声明（重要）

本仓库使用 **基于 MIT 修改的自定义协议（含 Anthropic / Claude 排除条款）**，详情见 [`LICENSE`](LICENSE)。  
**请注意：该协议不是标准 OSI 认可的 MIT 协议**，仅约束本仓库原创内容；第三方开源项目（如 [`open-computer-use`](THIRD_PARTY_NOTICES.md)、`written-rigor-zh`）继续遵循其各自原协议。

## 致谢与开放共建

- 电脑桌面端跨 Agent 自动评测说明依赖开源项目 `open-computer-use`（`npm install -g open-computer-use`）。
- 欢迎大家把自己的脱敏**好段/差段偏好库**（`preference_db.jsonl`）和评测经验提 PR 一起沉淀，让中文自媒体 AI 改写越来越像活人。
