---
name: lawyerh-hot-topic-radar
description: 热点监控台 Skill 与极简 HTML 工作台｜lawyerh-hot-topic-radar（黄泰瑜 / 懂点技术的黄律师 / LAWH 出品）。汇总并展示正在监控的实时热点，通过固定模板 HTML 让用户快速选定热点、勾选体裁（公众号母盘/长视频/短视频）与生成引擎（默认当前会话，可选指定多 Agent），一键生成派单提示词并交由本地 Agent 或多 Agent 盲测流水线出稿。
license: Custom MIT with Anthropic/Claude Restriction
metadata:
  author: "黄泰瑜（懂点技术的黄律师 / LAWH / Terry0918）"
  repo: "https://github.com/Terry0918/social-media-skill-LAWH"
  version: "2.0.0"
  language: "zh-CN"
---

# `lawyerh-hot-topic-radar`｜标准热点监控工作台 v2.0（固定前端 + 本地持久化）

> **定位**：彻底告别“每次让 AI 生成一个非标准一次性 HTML”。本模块提供固定不变的 **`app/` 前端壳 + 零依赖 `scripts/radar_server.py` 本地 JSON 持久化服务**：支持**自由定义任意行业监控频道与关键词（不限 AI）**，按标准流程 **`热点池 → 预备题 → 派单生成（默认当前会话 / 可选多 Agent）`** 稳定长期运行，再衔接 `lawyerh-media-rewrite` 与 `lawyerh-rewrite-workbench` v4。

## 一、推荐启动方式（标准在线持久化工作台）

```bash
python lawyerh-hot-topic-radar/scripts/radar_server.py \
  --data-dir ./my_radar_data \
  --port 8822
# 打开 http://127.0.0.1:8822/
```

- 数据目录（建议置于仓库外）自动维护：`channels.json`（自选频道与关键词）、`items.json`（热点池与状态机）、`dispatches.jsonl`（派单记录，供编排器/Agent 直接消费）。
- 无后端直接双击打开 `app/index.html` 时，自动回退为离线示例数据并保存在浏览器 `localStorage`。
- 如需导出单份静态只读快照，仍可使用兼容脚本 `scripts/build_hot_radar.py`。

## 二、标准工作流（4 步闭环）

1. **采集 / 更新热点数据（`radar_data.json`）**
   - 按用户的监控词表（如 AI 合规、芯片/算力、开源工具、行业争议案例）拉取最新公开信源，整理成标准 JSON（字段见下文 Schema）。
   - **铁律**：每条热点必须写明**信源出处 + 发布时间 + 核心事实 + 待核边界**；抓不到的热度/播放量留 `null`，禁止编造数字或 fill 0。
2. **渲染极简 HTML 热点台（只换数据文件）**
   ```bash
   python lawyerh-hot-topic-radar/scripts/build_hot_radar.py \
     --data <你的热点.json> \
     --no-author \
     --out output/hot_radar.html
   ```
   - 页面采用固定壳 + 独立 `window.RADAR_DATA`（同目录 `*_data.js`），更新下一批热点只需换数据，UI 与收藏/已选状态不受影响。
3. **用户选点 → 生成派单（默认当前会话）**
   - 用户点击某条热点卡片的「**选定生成**」按钮，勾选要产出的体裁（`公众号母盘` / `长视频口播` / `短视频口播`），选择生成方式（默认 **`当前会话`**，也可切换 `ZCode · 便宜优先` / `Gemini` / `Claude Code` / `WorkBuddy` / `多 Agent 并发盲测`）。
   - 点击「复制派单提示词」发回当前会话，或点击「导出选中 JSON」交由编排脚本自动起稿。
4. **衔接改写与横向对比**
   - 单稿/多体裁派生走 **`lawyerh-media-rewrite`**（先母盘 → 再长视频 → 再短视频无损压缩）；
   - 多 Agent 横向精校走 **`lawyerh-rewrite-workbench` v4**（`build_rewrite_workbench_v4.py`）；
   - 匿名五档盲选走 **`lawyerh-media-arena`**。

## 二、标准热点数据 Schema（`radar_data.json`）

```json
{
  "title": "热点监控台",
  "updated_at": "2026-12-25 18:00",
  "watchlist": ["AI合规", "大模型发布", "开源协作", "算力芯片"],
  "items": [
    {
      "id": "H-01",
      "category": "AI合规",
      "heat": 92,
      "heat_label": "高热",
      "title": "示例热点标题（写清具体冲突与数字）",
      "summary": "2 句内交代核心事实、关键数据与多方观点。",
      "hook": "开场 2 秒就能抓人的反差问句或判断。",
      "source": "公开报道 / 官方公告名",
      "source_url": "https://example.com/news",
      "published_at": "2026-12-25 15:30",
      "facts": ["已核实事实 1", "已核实事实 2"],
      "pending": ["待官方确认项（照写待核）"],
      "status": "待选"
    }
  ]
}
```

## 三、常见提醒

- **日常监控不打扰**：每天定时更新 `radar_data.json` 并刷新本地 HTML（或发送提醒），只推高匹配度 3–8 条，不堆噪音垃圾讯息。
- **零隐私公开示例**：仓库 `examples/sample_radar/` 仅包含中性占位示例，严禁把私人账号数据、真实客户信息或内部链接提交到公开仓库。
- **协议**：基于 MIT 修改的自定义协议（明确排除 Anthropic 与 Claude），对外复用请保留作者署名与仓库出处。
