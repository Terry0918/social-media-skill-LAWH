# `lawyerh-hot-topic-radar`｜标准热点监控工作台 v2.0（固定前端 + 本地持久化）

告别“每次让 AI 生成一个一次性非标准 HTML”。本模块是一个**固定结构、长期稳定**的标准本地工作台：

- **固定前端壳（`app/`）**：`index.html` + `style.css` + `app.js` 永不随内容重生成。
- **单行标准顶栏**：只留 `热点监控台` + 主视图（**`热点池 / 预备题 / 监控频道`**）+ `新增热点 / 导入 JSON / ?`；文章标题、摘要、钩子、出处与操作全部规整落在下方标准内容区。
- **自选监控频道（不限 AI）**：在「监控频道」自由添加、停用或删除任意行业/主题与关键词（如 AI合规、商业财经、出海电商、科技开源），热点池实时联动筛选。
- **完整流转闭环**：热点池浏览筛选 → **`加入预备题`** → 在预备题勾选体裁（公众号母盘 / 长视频 / 短视频）与执行方式（默认 **`当前会话`**，可选多 Agent）→ 复制派单提示词或落盘 **`dispatches.jsonl`**。

## 一键启动（标准在线持久化模式）

```bash
python lawyerh-hot-topic-radar/scripts/radar_server.py \
  --data-dir ./my_radar_data \
  --port 8822
# 打开 http://127.0.0.1:8822/
```

（若直接双击打开 `app/index.html`，会自动回退到纯离线示例数据并使用浏览器 `localStorage`。）

## 目录说明

- `app/`：固定前端应用壳（标准 UI 与交互）
- `scripts/radar_server.py`：零依赖 Python 标准库本地持久化服务（`channels.json` / `items.json` / `dispatches.jsonl`）
- `scripts/build_hot_radar.py`：可选静态快照导出器
- `examples/sample_radar/`：中性零隐私示例数据（无任何个人名与手机号）

协议：基于 MIT 修改的自定义协议（明确排除 Anthropic 与 Claude）。
