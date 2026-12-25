# `lawyerh-rewrite-workbench`

> **作者**：黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）  
> **仓库**：https://github.com/Terry0918/social-media-skill-LAWH

## v4.0.0 · 固定模板 + 数据文件的多列改写工作台

[双击体验示例](examples/sample_v4/demo_v4.html)（与 `demo_v4_data.js` 放同一目录） · [空白模板](examples/blank_v4/) · [用法、数据格式与迁移](SKILL.md) · [版本记录](CHANGELOG.md) · [更新说明](../docs/releases/v4.0.0.md)

![改写对比工作台 v4 看板](../docs/screenshots/07_workbench_v4_board.png)

**打开即用。** 用 Chrome 或 Edge 双击 HTML。最左是只读的「原文原稿 · 事实台账」（可收起）；右侧并排多列改写稿：

- **横向滚动**：列区底部滚动条常显可拖；鼠标滚轮直接横滚（Shift+滚轮同样，页面纵向不动）；Alt+滚轮上下；键盘 ←/→、PageUp/PageDown；触摸板/触屏横滑；列头 ◀ ▶ 翻列，按住 ⠿ 拖动排序。
- **评审**：标题 / 小标题 / 引语 / 强调句 / 段头段尾五档评分（很好 5 ～ 差 1，再点取消，悬停按 1–5）；单击句子逐句改（改后句、标签、评语、★ 重点摘录、加入候选句、还原原句、上一句/下一句）；段尾「→ 整段」打开整段改写浮窗；「我的定稿」按所选底稿合并整段改写给与逐句改。
- **列与视图**：顶栏「列 ▾」里切换体裁、一键「业主序 / 该体裁全部列 / 全部列」、勾选显示列并拖动排序；「看板 / 工作台 / 总览」三种视图；「复制全文 / 复制本列 / 复制本篇」；「候选句」篮子。
- **保存**：评分、批注、星标、列顺序与列勾选自动写入浏览器本地（`localStorage`），也可在「保存 ▾」里选一个本地 JSON 自动写盘；「备份 JSON / 导出 JSONL / 复盘 MD / 导入 JSON / JSONL / 清空评分」都在这个菜单。

### 架构：模板固定，内容分离

| 层 | 是什么 | 换新一批文章时 |
|---|---|---|
| 模板 | `scripts/v4/`（`page.html` + `style.css` + `model.js` + `storage.js` + `workbench.js`），构建时内联进 HTML 壳 | **不动**。壳 HTML 只有标题与数据文件名不同 |
| 数据 | 一个 `*_data.js`：`window.BOARD_DATA = {...}`（题目、体裁、模型、台账原稿、每篇稿件解析后的块） | **只换这个文件**（或 `?data=另一个.js`） |
| 评审 | `localStorage` 的 `wh{YYYYMMDD}_v4_review` / `_basket`，可选本地 JSON `review_{YYYYMMDD}_v4.json` | **保留**。键按批次日期与「题\|体裁\|模型」定位，换数据后旧评审仍在 |

首次打开若 `wh{YYYYMMDD}_v4_review` 为空、而 v3 的 `wh{YYYYMMDD}_v3_review` 或旧 v4 雏形的 `wh{YYYYMMDD}_review_v4` 有内容，会自动读入并写入 v4 键（旧键不改）。

### 生成自己的工作台

Python 3.10+，只用标准库。在本目录执行。示例中的 `--no-author` 用于不带个人署名的演示页，常规使用请保留署名。

```bash
# 1）简化配置（topic + versions）：首份为底稿/台账，其余为列
python scripts/build_rewrite_workbench_v4.py --config examples/sample_v4/board.json --no-author --date 2026-01-01 --out output/demo_v4.html

# 2）board 配置（多题 × 多体裁 × 多模型 + 原文台账），12-25 实产即用这种
python scripts/build_rewrite_workbench_v4.py --board board_20261225.json --out output/看板_v4.html --data-name board_data_20261225_v4.js --static-out output/看板_v4_手机静态版.html

# 3）旧式命令行：目录 / 底稿+对照
python scripts/build_rewrite_workbench_v4.py --input-dir drafts --title "本轮对照" --out output/board.html
python scripts/build_rewrite_workbench_v4.py --base "底稿:drafts/base.md" --variant "改写A:drafts/a.md" --variant "改写B:drafts/b.md" --out output/compare.html
```

输出 = 模板壳 `<out>.html` + 数据文件（默认 `<out 名>_data.js`，`--data-name` 可改；`--inline-data` 则内嵌成单文件）；`--static-out` 另写一份无脚本的手机静态版，主页面 `<noscript>` 会给出链接。把 [空白模板](examples/blank_v4/) 复制到独立目录，替换稿件与 `board.json` 再构建。全部参数与数据字段见 [SKILL.md](SKILL.md)。

![整段改写浮窗](../docs/screenshots/08_workbench_v4_whole_rewrite_dialog.png)

![手机 390×844](../docs/screenshots/09_workbench_v4_mobile_390.png)

协议沿用 [Custom MIT with Anthropic/Claude Restriction](../LICENSE)。

## v3 原版说明

[旧版命令与示例](examples/README.md) 继续使用 `scripts/build_rewrite_workbench.py`；v3 生成的两份 HTML 与脚本保持原样，不受 v4 影响。

Excel 式**冻结首列横向改写对比工作台** Skill：
- 最左列永久固定**原始底稿**（`position: sticky; left: 0`）
- 右侧多栏支持**水平滚动条 + 鼠标拖拽横向滑动**（无论多少家改写、还是长短视频跨体裁改写）
- **逐段对齐 + 差异高亮**（一致 / 改动 / 新增 / 已删）
- **每段支持标「喜欢 / 微调 / 删掉」并留评论**，一键导出 `JSONL` 和复盘 `Markdown`
