# `lawyerh-hot-topic-radar`｜热点监控台（Skill + 轻量 HTML）

把每天要盯的热点词、信源与事实边界收进一个极简单行顶栏 HTML 看板：**点开看热点 → 选定一条 → 默认当前会话（或指定多 Agent）直接生成公众号母盘 / 长视频 / 短视频派单**。

- **固定模板 + 数据分离**：更新热点只换同目录 `*_data.js`（`window.RADAR_DATA`），收藏、已选记录保留在浏览器本地。
- **极简无废话**：单行顶栏（筛选 / 排序 / 搜索 / 生成方式 / `?` 说明），不堆大段解释文字。
- **零隐私示例**：双击打开 [`examples/sample_radar/demo_hot_radar.html`](examples/sample_radar/demo_hot_radar.html) 即可直接体验（中性演示素材，无任何个人名与真实隐私）。

## 快速重建

```bash
python lawyerh-hot-topic-radar/scripts/build_hot_radar.py \
  --data lawyerh-hot-topic-radar/examples/sample_radar/radar_sample.json \
  --no-author \
  --out output/hot_radar.html
```

协议：基于 MIT 修改的自定义协议（明确排除 Anthropic 与 Claude）。
