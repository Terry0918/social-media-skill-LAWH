# social-media-skill-LAWH

**LAWH（黄泰瑜 / 懂点技术的黄律师）** 个人中文写作、去 AI 味、自媒体改写与多 Agent 盲测开源项目集合。

## 三个独立子项目导航

| 子项目 | 定位 | 独立协议 |
|---|---|---|
| [`huang-media-rewrite-arena/`](huang-media-rewrite-arena/README.md) | **黄律文案 Skill**（公众号母盘 + 长视频 + 短视频 + 第 2 遍抛光）+ 引导式 5 步向导 + **五档打分 & 好/差段双向标注盲选看板** + **自动偏好数据库（JSONL）** + Round7 15 组 45 篇真实样本 | 自定义 MIT 修改版（见 [`LICENSE`](LICENSE)，排除 Anthropic/Claude） |
| [`written-rigor-zh/`](written-rigor-zh/README.md) | **严谨中文书面语与去 AI 味 Skill**（源自同作者 [Terry0918/written-rigor-zh](https://github.com/Terry0918/written-rigor-zh) `2f039ec`）——适合法律文书、报告、业务说明与公文审校 | 自定义 MIT 修改版（见 [`written-rigor-zh/LICENSE`](written-rigor-zh/LICENSE)，排除 Anthropic/Claude） |
| [`zhuque-ai-check/`](zhuque-ai-check/README.md) | **朱雀反 AI 检测独立模块**——与写作/盲测解耦，把任意 `runs/` 成稿打包为纯文本队列与回执 CSV，并汇总生成独立 HTML 对比看板（绝不绕过验证码/不伪造分数） | 自定义 MIT 修改版（见 [`LICENSE`](LICENSE)） |

## 交付总报告

- [社交媒体 Skill 与盲测开源交付总报告](reports/社交媒体Skill与盲测开源交付总报告.md)
- [Round7 15 组 45 篇对比报告](huang-media-rewrite-arena/examples/round7_campus_ai/reports/Round7_全模型15组45篇对比报告.md)
- [朱雀反 AI 检测 Round7 待测队列报告（45 篇待测）](zhuque-ai-check/reports/round7_batch/zhuque_report.md)

## 一分钟跑起来

```bash
git clone https://github.com/Terry0918/social-media-skill-LAWH.git
cd social-media-skill-LAWH

# 1) 体验「黄律文案擂台」五档盲选看板（含偏好库自动写入 JSONL）
python huang-media-rewrite-arena/scripts/preference_server.py \
  --dir huang-media-rewrite-arena/examples/round7_campus_ai \
  --db-dir huang-media-rewrite-arena/local_db \
  --port 8811
# 打开 http://127.0.0.1:8811/demo_round7_5tier.html

# 2) 用向导对你的新文章发起盲测
python huang-media-rewrite-arena/scripts/wizard.py

# 3) 独立打包待测稿件给朱雀反 AI 检测
python zhuque-ai-check/scripts/prepare_zhuque_batch.py \
  --runs-dir huang-media-rewrite-arena/examples/round7_campus_ai/runs \
  --out-dir zhuque-ai-check/reports/round7_batch
```

## 许可说明（重要）

本仓库内全部原创模块（`huang-media-rewrite-arena/`、`written-rigor-zh/`、`zhuque-ai-check/`）**统一使用基于 MIT 修改的自定义协议（含 Anthropic / Claude 排除条款，非标准 OSI MIT）**，详情见 [`LICENSE`](LICENSE) 与 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。外部第三方工具（如 `open-computer-use`）继续遵循各自上游原协议。
