# `social-media-skill-LAWH` 开源交付总报告

- 更新时间：2026-12-22（Asia/Shanghai）
- 公开仓库：https://github.com/Terry0918/social-media-skill-LAWH
- 定位：**LAWH（黄泰瑜 / 懂点技术的黄律师）** 中文写作、去 AI 味、个人 IP 自媒体改写、多 Agent 五档盲测与反 AI 检测汇总工具集合。

---

## 一、仓库三大独立模块与协议边界

| 子项目 | 核心能力 | 协议 |
|---|---|---|
| **`huang-media-rewrite-arena/`** | 黄律文案 Skill（公众号母盘 + 长视频 + 短视频 + 第 2 遍抛光）、5 步引导向导 `wizard.py`、五档盲选看板（`最好 5 → 差 1`）+ 好/差段双向标注 + 8 个差段标签、自动偏好数据库接收器 `preference_server.py`（`local_db/preference_db.jsonl`）、Round6 22 条好段偏好种子 `data/preference_seed.jsonl`、Round7 15 组 45 篇真实样本 | 自定义 MIT 修改版（根 `LICENSE`，排除 Anthropic/Claude） |
| **`written-rigor-zh/`** | 快照自独立开源仓库 [Terry0918/written-rigor-zh](https://github.com/Terry0918/written-rigor-zh)（commit `2f039ec`）——严谨中文书面语、法律文书/业务报告去 AI 味与交付质量 Skill | **标准 MIT License**（保留 `written-rigor-zh/LICENSE`） |
| **`zhuque-ai-check/`** | **独立解耦**的腾讯朱雀反 AI 检测工具链：把任意 `runs/` 导出为干净纯文本队列 + SHA-256 + 回执 CSV，再汇总生成独立 HTML/MD 检测对比报告（不含绕过登录/验证码代码） | 自定义 MIT 修改版（根 `LICENSE`） |

第三方依赖说明：`open-computer-use`（`ocu`）仅写调用说明与安装命令（`npm install -g open-computer-use`），不打包其二进制/源码，详见 [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md)。

---

## 二、Round7 真实横评客观摘要（15 组 × 3 篇 = 45 篇）

- **公开示例来源**：微信公众号「数字生命卡兹克」2026-12-21 文章（虎嗅网转载链接见 `examples/round7_campus_ai/input/V3_事实台账_公开示例版.md`；仓库不搬运原作者全文）。
- **核心发现**：
  - 14/14 个挂载「黄律文案 Skill」的组均实现：**禁用词 0、冒充亲历 0、来源归属 ✓、回忆口径 ✓、二选一互动 CTA ✓**；
  - 同底模（`minimax-cn/DeepSeek-Flash`）无 Skill 对照组 `wb_bare_cheap_first` 是唯一命中 `不是…而是…`、缺二选一 CTA、且对话感（`你×8`）全场最低的组；
  - 45 篇 SHA-256 全部唯一；完整指标表见 [`Round7_全模型15组45篇对比报告.md`](../huang-media-rewrite-arena/examples/round7_campus_ai/reports/Round7_全模型15组45篇对比报告.md)。
- **偏好库沉淀**：已将 Round6 导出的 22 条好段落脱敏转换为标准 JSONL 种子（`huang-media-rewrite-arena/data/preference_seed.jsonl`），并验证 `preference_server.py` 可实时把新打分与好/差段自动写入 `local_db/preference_db.jsonl`。

---

## 三、朱雀反 AI 检测模块实测状态（诚实披露）

- **官网可达性实测（2026-12-22）**：`https://matrix.tencent.com/ai-detect/ai_gen_txt` 页面公开可打开，提供文本检测及「使用API」入口，页面存在「登录」按钮（无公开免登 `textarea`）。
- **合规处理**：本模块不绕过登录或验证码，不探测私有接口。
- **当前进度**：已完成 Round7 全部 **45 篇**纯净文本待测队列打包（`zhuque-ai-check/reports/round7_batch/texts/` + `queue.json` + `zhuque_results_template.csv`），并生成独立汇总报告（`zhuque_report.html` / `zhuque_report.md`）。**当前实测回填数：`0/45`（全部诚实标注为 `未测`）**。后续在朱雀官网登录态或官方 API 检测完填入 CSV，重跑 `report_zhuque_results.py` 即可生成带真实 AI 率/人类率的对比报告。

---

## 四、已完成的工程验证清单

- `huang-media-rewrite-arena/examples/round7_campus_ai/demo_round7_5tier.html`：`ego-browser` 端到端实测揭晓前零泄露、五档打分 + 好/差段双向标注 + 原因标签、自动 POST 写入 `local_db/preference_db.jsonl`、手动揭晓出 15 组综合均分看板、390px 移动端 `sw=390 / cw=390` 零溢出。
- `demo_round7_5tier_share.html`：零密文、零揭晓代码、零模型名泄露断言通过。
- `zhuque-ai-check/`：`prepare_zhuque_batch.py`（45 篇）与 `report_zhuque_results.py`（`tested=0/45`）实测通过。
- 安全扫描：推送前全仓扫描零 API Key / Token / 凭据泄露。
