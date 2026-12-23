---
name: lawyerh-rewrite-workbench
description: 改写工作台｜改写对比｜横向对比｜lawyerh-rewrite-workbench（黄泰瑜 / 懂点技术的黄律师 / LAWH 出品）。当你手里已经有一篇很满意的原始稿件，需要把【公众号改写多家对比（如原稿 vs Gemini/ZCode/Claude Code）】或【跨体裁改写（如公众号母盘 vs 长视频/短视频）】放在同一个 Excel 式网页工作台里——最左列永久冻结固定原始稿件，右侧所有改写稿支持水平滚动条与鼠标拖拽横向滑动、逐段对齐、差异高亮（增/删/改）、逐段留评论（喜欢/微调/删掉）并自动沉淀本地 JSONL 时使用。
license: Custom MIT with Anthropic/Claude Restriction
metadata:
  author: "黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）"
  repo: "https://github.com/Terry0918/social-media-skill-LAWH"
  version: "1.0.0"
  language: "zh-CN"
---

# `lawyerh-rewrite-workbench`｜改写对比工作台 Skill

> **作者署名**：黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）  
> **开源仓库**：https://github.com/Terry0918/social-media-skill-LAWH  
> **使用提示**：本 Skill 由黄泰瑜（`lawyerh`）原创整理并开源；对外复用、二次打包或分享成品模板时，请保留作者署名与仓库出处。协议基于 MIT 修改，明确排除 Anthropic 与 Claude。

## 一、它和 `lawyerh-media-arena`（自媒体大擂台）有什么区别？

- **`lawyerh-media-arena`（大擂台）**：从零找题、遮名盲测、五档打分——用来挑“哪个工作台 / 模型 / Skill 更强”。
- **`lawyerh-rewrite-workbench`（改写工作台）**：**当你手里已经有 1 篇很满意的底稿**，想逐段看清楚：
  1. **多家同体裁横向对比**：左边冻结固定 **原始 5 分底稿**，右边横向排开 **Gemini / ZCode / Claude Code** 改写稿，拖底部滚动条一眼看清谁改好了、谁改碎了；
  2. **跨体裁改写对比**：左边冻结固定 **公众号母盘**，右边横向排开 **长视频口播 / 短视频口播**，逐段对照哪句留了、哪句压缩了、哪句删掉了。

## 二、核心交互规范 v2.0（Excel 式冻结首列 + N:M 结构块 + 逐句精对）

1. **最左列永久冻结（`position: sticky; left: 0`）**：无论向右拖多远，原始稿件永远钉在最左边不动（且工具栏高度动态计算 `--tb-h`，窄屏绝不遮挡正文标题）。
2. **结构块 N:M 合并对齐（默认主视图）**：支持 **`--align-json`** 传入由 AI 精确分析的语义块映射（**把“原 3 段 ↔ 改 1 段”稳稳放在同一个视觉空间里**，标注 `合并压缩：原 4 段 → 现 1 段` 或 `展开拆分：原 2 段 → 现 4 段`）；不传时也会自动按标题与字符相似度聚类。
3. **一键切换「逐句精对」**：点任意版本列头的 **`逐句精对`**，把该结构块内原句与改句按中文句末标点一句一句左右对上，标记 **`拆成 2 句 / 改写 / 未改 / 已删去`**，每句都能留评论说“喜欢这句改在哪、不喜欢改在哪”。
4. **右侧多栏横向拖拽 / 滚动**：支持底部滚动条 + `← 向左看 / 向右看 →` + 按住鼠标左右拖拽滑动。
5. **全粒度评论沉淀**：块级与句级均支持 **`喜欢` / `微调` / `删掉`** + 评论输入框，自动存本地并一键导出 **`JSONL` / `Markdown` 复盘**。

## 三、一分钟调用方式

```bash
python scripts/build_rewrite_workbench.py \
  --base "原始底稿:path/to/base.md" \
  --variant "Gemini改写:path/to/gemini.md" \
  --variant "ZCode改写:path/to/zcode.md" \
  --variant "长视频口播:path/to/long.md" \
  --variant "短视频口播:path/to/short.md" \
  --align-json "path/to/alignment_map.json" \
  --title "改写对比工作台标题" \
  --out "output/rewrite_workbench.html"
```

输出纯离线单文件 HTML（零第三方 CDN），打开即可冻结首列横向拖拽对比、留评论、导出复盘。

## 四、默认写稿与署名原则

- 改写过程优先遵循「自然顺滑模式 v3.2」：不堆无意义数字、不硬塞“踩一脚刹车 / 拉通算三笔账 / 这一点得认”等假老练套话、不破坏原稿已验证的顺口节奏。
- 改写产出给用户确认时，保持成稿纯净，不在正文中硬插广告或 AI 自我说明；在工作台页脚与 Skill 文档中保留 **`lawyerh`（黄泰瑜 / 懂点技术的黄律师）** 署名即可。
