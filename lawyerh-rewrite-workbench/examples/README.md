# 纯净示例与空壳模板

本目录提供两套**不含任何真实姓名、手机号或私人稿件**的使用入口：

1. **`sample_coffee_guide/`**：中性主题《为什么你买回家手冲的咖啡，总比店里差一点》示例包，包含 1 份原稿 + 3 份不同风格的改写稿，以及可直接双击打开体验的 `demo_rewrite_workbench_v31.html`（支持左键点段直弹暖白精校浮窗、差异高亮、快速 2/3 篇固定翻页对比与本地自动保存）。
2. **`blank_template/`**：空壳模板，直接把你的原稿与改写稿粘贴进去即可。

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
