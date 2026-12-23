# 朱雀反 AI 检测独立模块（`zhuque-ai-check`）

> 本模块与 `huang-media-rewrite-arena/` **完全解耦**，可单独对任意稿件目录做「朱雀 AI 检测助手（腾讯）」待测队列打包、结果回执汇总和 HTML 对比报告生成。

## 一、为什么单独拆成独立模块

- **写作/盲测**衡量的是“读者愿不愿意看、像不像黄律师说话”；
- **朱雀反 AI 检测**衡量的是“外部检测器判 AI 特征有多重”；
- 两者目标不同，分开管理避免为了讨好检测器而把正常好文章改碎。

## 二、合规与使用边界（重要）

1. 本模块**不包含任何绕过登录、破解验证码或探测未公开私有接口的代码**。
2. 朱雀官方入口：`https://matrix.tencent.com/ai-detect/ai_gen_txt`（网页版登录态检测，或使用朱雀官方提供的 API）。
3. **本仓库示例中的 45 篇 Round7 稿件目前已完成「待测队列与回执模板打包」，真实朱雀检测分数暂为空（`未测`）**，待使用者登录官网或接官方 API 实测回填。绝不伪造任何检测分数！

## 三、三步跑通流程

```bash
# 1. 把任意 runs/ 目录下的成稿打包为干净纯文本待测队列 + 空白回执 CSV 模板
python zhuque-ai-check/scripts/prepare_zhuque_batch.py \
  --runs-dir huang-media-rewrite-arena/examples/round7_campus_ai/runs \
  --out-dir zhuque-ai-check/reports/round7_batch

# 2. 在朱雀官网（手动粘贴或使用你自己的官方 API）逐篇检测，把真实结果填回 results.csv
#    字段：ai_prob, human_prob, suspected_prob, verdict, detected_at, source_note

# 3. 一键生成独立的朱雀反 AI 检测汇总 HTML 看板 + Markdown 报告
python zhuque-ai-check/scripts/report_zhuque_results.py \
  --csv zhuque-ai-check/reports/round7_batch/zhuque_results_template.csv \
  --out-html zhuque-ai-check/reports/round7_batch/zhuque_report.html \
  --out-md zhuque-ai-check/reports/round7_batch/zhuque_report.md
```

## 四、目录结构

- `scripts/prepare_zhuque_batch.py`：提取纯净正文、去 Markdown `#` 标题、计字数、算 SHA-256、生成逐篇 `.txt` + `queue.json` + 空白 `zhuque_results_template.csv`。
- `scripts/report_zhuque_results.py`：读取回填后的 CSV（`未测` 与真实数值严格区分），生成独立 HTML 对比表与 Markdown 报告。
- `templates/zhuque_results_template.csv`：空字段参考模板。
