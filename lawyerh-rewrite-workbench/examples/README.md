# 纯净示例与空壳模板

本目录提供两套**不含任何真实姓名、手机号或私人稿件**的使用入口：

1. **`sample_coffee_guide/`**：中性主题《为什么你买回家手冲的咖啡，总比店里差一点》示例包，包含 1 份原稿 + 3 份不同风格的改写稿，以及可直接双击打开体验的 `demo_rewrite_workbench_v31.html`（支持左键点段直弹暖白精校浮窗、差异高亮、快速 2/3 篇固定翻页对比与本地自动保存）。
2. **`blank_template/`**：空壳模板，直接把你的原稿与改写稿粘贴进去即可。

**v4.0.0 新增**（固定模板 + 数据文件，命令见 [SKILL.md](../SKILL.md)）：

3. **`sample_v4/`**：薄荷示例 `demo_v4.html` + `demo_v4_data.js`（简化配置 `board.json`：topic + versions，底稿→台账、2 列）；另有 board 配置多列示例 `demo_columns_v4.html` + `demo_columns_v4_data.js` + 手机静态版 `demo_columns_v4_static.html`（`board_columns.json`：题 × 体裁 × 模型、台账、默认列 2 / 可选 1 列）。重建命令：
   `python scripts/build_rewrite_workbench_v4.py --config examples/sample_v4/board.json --no-author --date 2026-01-01 --out examples/sample_v4/demo_v4.html`
   `python scripts/build_rewrite_workbench_v4.py --board examples/sample_v4/board_columns.json --no-author --out examples/sample_v4/demo_columns_v4.html --static-out examples/sample_v4/demo_columns_v4_static.html`
4. **`blank_v4/`**：v4 空白模板（`00_底稿.md`、`01_改写版.md`、`board.json`），复制到独立目录替换稿件后构建。

v3 的 `sample_coffee_guide/`、`blank_template/` 与 `build_rewrite_workbench.py` 保持原样。

## 重新生成命令

```bash
python ../scripts/build_rewrite_workbench.py \
  --base "原稿底稿:sample_coffee_guide/00_原稿_底稿.md" \
  --variant "改写A·顺滑口语版:sample_coffee_guide/01_改写A_顺滑口语版.md" \
  --variant "改写B·结构重排版:sample_coffee_guide/02_改写B_结构重排版.md" \
  --variant "改写C·精简快读版:sample_coffee_guide/03_改写C_精简快读版.md" \
  --title "改写对比工作台 · 纯净示例演示" \
  --subtitle "中性示例素材 · 支持点段直弹浮窗逐句精校与快速2/3篇固定对比" \
  --store-key "sample-coffee-workbench-v31" \
  --no-author \
  --out sample_coffee_guide/demo_rewrite_workbench_v31.html
```
