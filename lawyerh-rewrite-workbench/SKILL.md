---
name: lawyerh-rewrite-workbench
description: 改写对比工作台 v4.0.0（黄泰瑜 / LAWH）。固定模板 HTML 壳 + 独立数据文件 window.BOARD_DATA（file:// 可用）：原文原稿台账 + 多列改写看板，滚轮横滚、整段/逐句改写、五档评分、★ 星标、候选句、列自选排序、本地 JSON 自动保存、导出 JSONL 与复盘 Markdown，自动迁移 v3 评审，另出无脚本手机静态版。
license: Custom MIT with Anthropic/Claude Restriction
metadata:
  author: "黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）"
  repo: "https://github.com/Terry0918/social-media-skill-LAWH"
  version: "4.0.0"
  language: "zh-CN"
---

# `lawyerh-rewrite-workbench`｜改写对比工作台 Skill（v4.0.0）

> **作者署名**：黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）  
> **开源仓库**：https://github.com/Terry0918/social-media-skill-LAWH  
> **使用提示**：本 Skill 由黄泰瑜（`lawyerh`）原创整理并开源；对外复用、二次打包或分享成品模板时，请保留作者署名与仓库出处。协议基于 MIT 修改，明确排除 Anthropic 与 Claude。

## 一、它是什么

**模板固定，只换数据。** 一次做好 HTML 壳，以后每批新文章只生成一个 `*_data.js`；评审状态按「批次日期 + 题|体裁|模型」存本地，换数据后旧评分、批注、星标、列勾选与列顺序都在。页面纯离线，`file://` 双击可用，不回写稿件，不向外发任何请求。

| 层 | 位置 | 说明 |
|---|---|---|
| 固定模板 | `scripts/v4/{page.html,style.css,model.js,storage.js,workbench.js}` | 壳 HTML、样式、数据模型、存储/导入导出、视图逻辑。构建时内联进 HTML，**不随内容变** |
| 数据文件 | 与 HTML 同目录的 `*_data.js` | `window.BOARD_DATA = {...};`（UTF-8，`<` 已转义为 `\u003c`）。也可以 `?data=别的.js` 临时换数据 |
| 构建器 | `scripts/build_rewrite_workbench_v4.py` | Python 3.10+，仅标准库；Markdown → 块 → 数据文件 + HTML 壳（可选静态版） |
| 评审 | 浏览器 `localStorage` + 可选本地 JSON | 自动保存；「保存 ▾ → 保存到本地文件」用 File System Access API 直接写盘 |

## 二、使用流程

1. 先打开中性示例 [examples/sample_v4/demo_v4.html](examples/sample_v4/demo_v4.html)（`demo_v4_data.js` 须在同目录）。自用时复制 [examples/blank_v4/](examples/blank_v4/) 到独立目录，替换稿件与 `board.json`。
2. 用 Python 3.10+ 在本目录（`lawyerh-rewrite-workbench/`）运行构建命令（见第四节）。交付物是 HTML 壳 + 数据文件；不写回任何输入稿件。
3. 看板左列是「原文原稿 · 事实台账」（只读，可收起），右侧为默认列（如业主序 6 列）。滚轮横滚，Shift+滚轮同样横滚，Alt+滚轮上下，←/→ 或 PageUp/PageDown 翻列；列头 ◀ ▶ 翻列，⠿ 拖动排序列。顶部「列 ▾」勾选 15 列内任意列（业主序 / 该体裁全部列 / 全部列），点「列 N ▾」即收起。
4. 评审：标题、小标题、引语、强调句、段各打五档（很好 5 / 较好 4 / 一般 3 / 不好 2 / 差 1，再点同档取消，悬停或浮窗内按 1–5）。点句子（或「▾ 逐句精校」）打开逐句浮窗：改句、标签、「加入候选句」、评语、★ 重点摘录、「还原原句」、上一句/下一句。段尾「→ 整段」打开整段改写浮窗：改后整段、整段五档与评语、还原原段、清除整段记录；整段改写优先于逐句。段头/段尾评分条与输入框同步。
5. 视图：「看板」多列并排；「工作台」按当前体裁把各列同段对齐、逐块改写与评分（底部同样横向滚动）；「总览」列 × 题覆盖表（字数、已评进度、段评、块评、整段改、★）。顶栏「复制全文」「候选句」（浮窗里「☆ 加入候选句」或 Alt+单击句子收进篮子，可复制全部或导出 Markdown）；卡片上有「复制本列」与底部的「复制本篇」（均套用整段/逐句改写）。
6. 保存：「保存 ▾ → 保存到本地文件」选一个 `review_{YYYYMMDD}_v4.json` 自动写盘（状态显示「已写入 文件名 时:分:秒」）；「打开本地文件」读回已有评审；「备份 JSON」下载当前磁盘对象；「导出 JSONL / 复盘 MD」；「导入 JSON / JSONL」；「清空评分」只清 cards（星标、列顺序、候选句不动）。只在浏览器本地时数据在 `localStorage`，换浏览器请用备份 JSON / JSONL。
7. 手机：390px 视口可用（顶栏两行紧凑、原稿列收起成竖条、卡片一屏一列、左右滑）。没有脚本的环境（微信预览等）显示 `<noscript>` 提示；构建时加 `--static-out` 另出无脚本手机静态版（每题材账 + 默认列纯文本，`<details>` 折叠），主页面会链到它。

## 三、数据格式

### 3.1 `window.BOARD_DATA`（schema: `lawyerh-rewrite-board-v4`）

| 字段 | 说明 |
|---|---|
| `schema` / `feedbackSchema` / `app` / `version` / `versionTag` | `lawyerh-rewrite-board-v4` / `lawyerh-rewrite-feedback-v5` / `rewrite-workbench` / `4.0.0` / `v4` |
| `title` / `titleShort` / `date` / `boardId` | 页标题、顶栏短标题、批次日期（如 `2026-12-25`）、批次号（如 `20261225`） |
| `topics` | `{ "A": {label, short, tab, note}, ... }`，`tab` 是题切换按钮文字 |
| `genres` | `{ "gzh": "公众号母盘", "lv": "长视频口播", ... }` |
| `modelOrder` / `models` / `nModels` | 列顺序（key 数组）；`models[key] = {tag, short, sub}`；`nModels` |
| `keys` | 有数据的 `题\|体裁` 列表，如 `["A\|gzh", "B\|sv"]` |
| `cards[题\|体裁][model]` | 稿件：`{model, tag, short, sub, file, count_ws, count_pure, title, blocks}`；`blocks` 是构建器解析的块数组（标题/段/引语/强调等，与 v3 `parse_document` 同规则） |
| `allCols` / `defaultCols` | 全部列 `体裁\|model` 与默认显示列 |
| `defaultTopic` / `defaultGenre` / `defaultView` | 初始题、工作台体裁、初始视图（`board`） |
| `ledger[题]` | 原文原稿：`{title, source, md, html}`（构建器从底稿按锚点节截取，如 `anchor:"二"`） |
| `storage` | 见 3.3（构建器按 `date` 生成） |
| `staticHref` | 手机静态版文件名（`--static-out` 或配置里写） |
| `credit` / `license` / `repo` | 「?」帮助弹层里的署名与仓库链接（`--no-author` 时 `credit` 为空） |

### 3.2 评审（schema: `lawyerh-rewrite-feedback-v5`）

磁盘 JSON（备份/本地文件 `review_{YYYYMMDD}_v4.json`）：

```json
{
  "schema": "lawyerh-rewrite-feedback-v5", "app": "rewrite-workbench", "appVersion": "4.0.0",
  "boardId": "20261225", "date": "2026-12-25", "topic": "A",
  "cards": { "A|gzh": { "claude": {
      "sentence": { "0-1": { "rating": 5, "edited": "改后句", "tags": ["口语"], "note": "评语", "starred": true, "updatedAt": "…", "original": "原句" } },
      "para":  { "0": { "rating": 4, "note": "段评", "updatedAt": "…", "original": "原段" } },
      "block": { "h2:0": { "rating": 4, "note": "", "updatedAt": "…", "original": "…" }, "quote:0": {…}, "em:2": {…}, "h1": {…} },
      "whole": { "0": { "edited": "整段改后", "rating": 4, "note": "", "updatedAt": "…", "original": "原段" } } } } },
  "stars": ["A|gzh|claude"],
  "columnOrder": [["gzh|claude","gzh|zcode"], ["lv|claude","lv|zcode"], ["sv|claude","sv|zcode"]],
  "showCols": ["gzh|claude","gzh|zcode","lv|claude","lv|zcode","sv|claude","sv|zcode"],
  "savedAt": "2026-12-25T15:00:00+08:00"
}
```

- `sentence` 键 `段序-句序`（0 起）；`para` 键为段序；`block` 键为块类型:序号（`h1` 标题、`h2:i` 小标题、`quote:i` 引语、`em:i` 强调句）；`whole` 键为段序。`rating` 取 1–5。
- `stars` 元素为 `题|体裁|model`（★ 重点摘录，作用于整列）；`columnOrder` 按题分组（可拖动排序）；`showCols` 为当前显示的 `体裁|model`。
- 读入也接受 `lawyerh-rewrite-feedback-v4`（旧单篇 v4 雏形 JSON：只取 `cards`）。v3 的 `lawyerh-rewrite-feedback-v5` JSON/JSONL 可直接导入。
- **JSONL**（`导出 JSONL`，每行一条，文件名 `评分复盘_{YYYYMMDD}_v4.jsonl`）：`{schema, type, topic, genre, model, paraIdx, sentIdx, blockKey?, blockType?, original, edited, rating, ratingLabel, tags, note, starred, updatedAt}`；`type` ∈ `sentence` / `para` / `block` / `whole`。导入按 `topic+genre` 定位卡、`model` 定位列，不匹配的行跳过并提示。
- **复盘 MD**（`评分复盘_{YYYYMMDD}_v4.md`）：星标选定 → 每卡块评分 → 段评 → 整段改写（原段/改后段/评语）→ 逐句（原句/改后/标签/评语）。**定稿**（「保存 ▾ → 我的定稿」选底稿）按原文次序合并整段改写给与逐句改，可复制或下载 `我的定稿_{题\|体裁}_{YYYYMMDD}.md`；**候选句**导出 `候选句_{YYYYMMDD}_v4.md`。

### 3.3 localStorage 键与迁移

构建器按 `date` 生成 `DATA.storage`（配置里可用 `storage` 覆盖）：

| 项 | 默认值 |
|---|---|
| `reviewKey` | `wh{YYYYMMDD}_v4_review` |
| `basketKey` | `wh{YYYYMMDD}_v4_basket` |
| `legacyReviewKeys` | `["wh{YYYYMMDD}_v3_review", "wh{YYYYMMDD}_review_v4"]` |
| `legacyBasketKeys` | `["wh{YYYYMMDD}_v3_basket"]` |
| `reviewFile` | `review_{YYYYMMDD}_v4.json` |

迁移规则：打开页面时先读 `reviewKey`；为空才依次读 `legacyReviewKeys`，读到后**立即写入 `reviewKey`**（旧键原样保留，不删不改）。候选句同样从 `legacyBasketKeys` 迁到 `basketKey`。v3 页面自己的 localStorage 结构与 v4 不同时，请用 v3「导出 JSONL」再在 v4「导入 JSON / JSONL」。

## 四、构建器参数（`scripts/build_rewrite_workbench_v4.py`）

四种输入（互斥，必选其一）：

| 参数 | 说明 |
|---|---|
| `--board FILE` | board 配置 JSON：`title, titleShort, date, boardId, topics, genres, modelOrder, models, defaultCols, defaultTopic, defaultGenre, ledger{A:{file,anchor:"二",title,source}, …}, cards{"A\|gzh":{claude:"路径.md", …}}, staticHref, storage`（`anchor` 为底稿里要截取的「一、二、三…」节，整份底稿则写 `"file#anchor"` 或 `anchor:""`）。相对路径相对配置文件目录 |
| `--config FILE` | 简化配置：`{topic, genre, versions:[{model, file, genre?}, …]}`，首份为底稿→台账，其余为对照列；键按 `PALETTE` 依次取 `claude, dsh_direct, dsh_cheap, wb, zcode, m0..m3`。也接受 board 配置 |
| `--input-dir DIR` | 读取本层按文件名排序的 `.md/.txt`，首份为底稿，其余为列 |
| `--base PATH` + `--variant "标签:路径"`（可重复） | 手工指定底稿与各对照稿 |

其他参数：`--title`、`--title-short`、`--genre`（单篇模式体裁名）、`--date`（如 `2026-12-25`）、`--no-author`（演示页不写署名/仓库链接）、`--out X.html`（必填，固定模板壳）、`--data-name X_data.js`（数据文件名，默认 `<out 名>_data.js`，与 HTML 同目录）、`--inline-data`（数据内嵌进 HTML 成单文件）、`--static-out Y.html`（另出无脚本手机静态版）。

```bash
# 示例重建（仓库根目录；在 lawyerh-rewrite-workbench/ 里则去掉前缀）
python lawyerh-rewrite-workbench/scripts/build_rewrite_workbench_v4.py --config lawyerh-rewrite-workbench/examples/sample_v4/board.json --no-author --date 2026-01-01 --out lawyerh-rewrite-workbench/examples/sample_v4/demo_v4.html
# board 配置多列示例（台账 + 2 默认列 + 1 可选列 + 手机静态版）
python lawyerh-rewrite-workbench/scripts/build_rewrite_workbench_v4.py --board lawyerh-rewrite-workbench/examples/sample_v4/board_columns.json --no-author --out lawyerh-rewrite-workbench/examples/sample_v4/demo_columns_v4.html --static-out lawyerh-rewrite-workbench/examples/sample_v4/demo_columns_v4_static.html
# 12-25 实产形状（board 配置在别处，绝对/相对路径均可）
python lawyerh-rewrite-workbench/scripts/build_rewrite_workbench_v4.py --board board_20261225.json --out 输出/横向对比看板_v4_工作台.html --data-name board_data_20261225_v4.js --static-out 输出/横向对比看板_v4_手机静态版.html
```

构建器可重复运行：同一配置与稿件两次输出字节一致；输出末尾打印 `v4.0.0 · <out> · N bytes · data <name>`。换新一批内容只需重新生成数据文件（或 `--out` 指向同一壳 + 新数据名），HTML 壳本身同版本下完全相同。

## 五、交互与边界

- 布局：`body` 为 `100dvh` app-shell（`overflow:hidden`），滚动只发生在列容器 `#compare` / `#wbScroll` 内；`::-webkit-scrollbar` 固定 14px 可见（thumb `#8f8676`、track `#e9e4d8`），Firefox 用 `@supports not selector(::-webkit-scrollbar)` 回退 `scrollbar-width/scrollbar-color`。
- 滚轮：`deltaX` 主导用 `deltaX`，否则 `deltaY → scrollLeft` 并 `preventDefault()`（页面纵向不动）；Shift+滚轮同；Alt+滚轮上下；←/→ 横移，PageUp/PageDown 上下。
- 390px：外层无横向溢出；`col-card` 宽 `calc(100vw - 64px)`，收起状态的台账竖条同屏；列区仍有底部横向滚动条。
- `--no-author` 只去掉署名/仓库链接与帮助弹层对应行，其余功能不变。
- 所有导出文件名含 `VERSION_TAG`（`v4`）；本地写入失败会提示并退回「仅浏览器本地」。

## 六、覆盖的截图（仓库 `docs/screenshots/`）

`07_workbench_v4_board.png`（1920×1080 看板整页）、`08_workbench_v4_whole_rewrite_dialog.png`（1440×900 整段改写浮窗）、`09_workbench_v4_mobile_390.png`（390×844 手机）。

## 本地偏好沉淀与自愿贡献（默认只存本地）

当用户在工作台导出反馈 JSONL / JSON 后，可使用同仓 [`lawyerh-media-rewrite/scripts/feedback_db.py`](../lawyerh-media-rewrite/scripts/feedback_db.py) 汇总写入本地 SQLite / JSONL / Excel CSV 与脱敏 **`transparent_preview.md`**（完整记录所用 `Agent / 模型 / 档位 / 评分 / 喜欢句型 / 拒绝句型`）。

Agent 在引导用户复盘时必须依次做到：① **解释低分风格**（为什么这类写法在公众号/长短视频评分中偏低）；② **出示本地数据库与脱敏「透明版」供本人查看确认**；③ **鼓励使用一段时间后自愿分享脱敏原数据**，并告知核验更新后会记录你的信息，加入 [`CONTRIBUTORS.md`](../CONTRIBUTORS.md) **共同维护者 / 贡献者名单**（可自愿留下联系方式；会用 GitHub 走 [Issues](https://github.com/Terry0918/social-media-skill-LAWH/issues) / PR；不会用 GitHub 可直接加黄律师微信 **`13580920607`** 发送导出的 `MD` / `CSV` / `JSON` 文档）。详见 [`CONTRIBUTING_DATA.md`](../CONTRIBUTING_DATA.md)。
