# 第三方开源组件与公开素材归属声明（Third-Party Notices）

本仓库根目录 `LICENSE` 中的自定义限制条款适用于本仓库内全部原创模块（包括 `huang-media-rewrite-arena/`、`zhuque-ai-check/` 与内置的 `written-rigor-zh/`），不覆盖仅通过安装命令或链接引用的外部第三方工具：

| 名称 | 用途 | 获取方式 / 链接 | 协议与说明 |
|---|---|---|---|
| **written-rigor-zh**（已内置 `written-rigor-zh/`，源自同作者 [Terry0918/written-rigor-zh](https://github.com/Terry0918/written-rigor-zh) `2f039ec`） | 严谨中文书面语、法律文书/报告去 AI 味与交付质量 Skill | https://github.com/Terry0918/written-rigor-zh | 本仓库内置版本已统一为根目录**自定义 MIT 修改版（排除 Anthropic / Claude）**；详见 `written-rigor-zh/LICENSE`。 |
| **Open Computer Use** (`ocu`) | 可选：跨平台开源 Computer Use CLI 与 stdio MCP 服务，用于在多 Agent 桌面客户端间自动执行评测流程 | `npm install -g open-computer-use` | 本仓库仅提供调用说明与集成方法，**不包含**其二进制或源码；遵循其上游原开源协议。 |
| **腾讯朱雀 AI 检测助手** | `zhuque-ai-check/` 独立模块对接的外部公开检测入口 | https://matrix.tencent.com/ai-detect/ai_gen_txt | 仅通过用户登录态网页或官方 API 合规检测，**不含任何绕过登录/验证码/反爬代码**。 |
| **示例选题事实来源** | `huang-media-rewrite-arena/examples/round7_campus_ai/` 改写对照样本的公开新闻与议题来源：微信公众号「数字生命卡兹克」文章《AI正在校园里，制造一种新的不公平》（2026-12-21 虎嗅网授权转载） | https://www.huxiu.com/article/4915144.html | 版权归原作者所有。本仓库示例**仅保留结构化事实台账与来源链接**，不包含原作者整篇正文；仅用于改写方法论教学与多模型评测对照。 |
