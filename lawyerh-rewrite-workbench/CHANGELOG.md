# 改写对比工作台版本记录

黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918） · [仓库](https://github.com/Terry0918/social-media-skill-LAWH) · [Custom MIT with Anthropic/Claude Restriction](../LICENSE)

## 4.0.0 · 2026-12-25

**更新说明**（同 [docs/releases/v4.0.0.md](../docs/releases/v4.0.0.md)）：

> 「改写对比工作台 4.0.0」把上一版从一次性生成页升级为固定模板 + 数据文件的产品结构：页面壳、样式与脚本不再随内容变化，新一批文章只需替换 `board_data_*.js`，旧评分、批注、星标、列顺序与列勾选自动保留。列区底部滚动条常显可拖，鼠标滚轮（含 Shift）直接横滚，页面不跟着跑；顶部只留短标题与必要按钮，列选择与保存收进「列 ▾」「保存 ▾」，说明移入「?」。看板、工作台、总览三种视图，原文原稿台账可收起，整段改写浮窗、逐句精校、五档评分、候选句、复制全文/本列/本篇齐备。另有无脚本手机静态版，示例与空白模板一并更新。

- **固定模板 + 数据分离**：模板为 `scripts/v4/`（`page.html`、`style.css`、`model.js`、`storage.js`、`workbench.js`），构建时内联进 HTML 壳；内容单独输出为 `window.BOARD_DATA = {...}` 数据文件（`lawyerh-rewrite-board-v4`）。`?data=xxx.js` 可临时换数据，`--inline-data` 可内嵌成单文件。
- **横向滚动修复**：`body` 为 `100dvh` app-shell，滚动只发生在列容器内；`::-webkit-scrollbar` 14px 常显可拖（Firefox 回退 `scrollbar-width/scrollbar-color`）；滚轮 `deltaY → scrollLeft` 并阻止页面纵滚，Shift+滚轮同，Alt+滚轮上下，←/→ 与 PageUp/PageDown 翻页；列头 ◀ ▶、⠿ 拖动排序保留；390px 手机外层无横向溢出。
- **顶部瘦身**：删去 `#intro`、列预设说明行、hint 长句与页脚 `.foot`。顶栏只剩短标题 + 题目切换 + 看板/工作台/总览 + 复制全文 + 候选句 + 「列 N ▾」（体裁、业主序/该体裁全部列/全部列、列勾选与拖动排序）+ 「保存 ▾」（保存到本地文件、打开本地文件、我的定稿、备份 JSON、导出 JSONL、复盘 MD、导入 JSON/JSONL、清空评分）+「?」帮助弹层。
- **评审能力**（整合 v3 并强化）：原文原稿 · 事实台账列（可收起）；多列对比默认 6 列、可勾选至 15 列；标题/小标题/引语/强调句与段五档评分；段尾「→ 整段」整段改写浮窗；逐句改、标签、评语、★、候选句；一键复制全文/本列/本篇；手机可看。
- **状态与迁移**：`localStorage` 键 `wh{YYYYMMDD}_v4_review` / `wh{YYYYMMDD}_v4_basket`（旧键 `wh{YYYYMMDD}_v3_review`、`wh{YYYYMMDD}_review_v4`、`wh{YYYYMMDD}_v3_basket` 首次打开自动迁入并落盘，旧键保留）；本地 JSON 默认 `review_{YYYYMMDD}_v4.json`。反馈 schema `lawyerh-rewrite-feedback-v5`，兼容导入 v3 的 JSON/JSONL 与旧 v4 雏形 JSON。
- **构建器** `scripts/build_rewrite_workbench_v4.py`：`--board`（多题×体裁×模型）、`--config`（简化 topic+versions）、`--input-dir`、`--base/--variant`；`--data-name`、`--inline-data`、`--static-out`（无脚本手机静态版）、`--date`、`--title-short`、`--no-author`。同一输入重复构建字节一致，不改写任何输入稿件。
- **示例与截图**：`examples/sample_v4/`（`demo_v4.html` + `demo_v4_data.js`）、`examples/blank_v4/`；`docs/screenshots/07–09` 看板整页 / 整段改写浮窗 / 手机 390×844。
- **保留**：v3 生成器 `build_rewrite_workbench.py`、v2.1、v3 示例与说明原样未动。

## 3.x

沿用 [原版说明与示例](examples/README.md)。v3 的 `localStorage`（`wh{YYYYMMDD}_v3_review`）与 JSONL 在 v4 首次打开时自动迁移/可直接导入。
