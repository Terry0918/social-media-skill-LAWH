# 第三方开源组件与公开素材归属声明（Third-Party Notices）

本仓库根目录 `LICENSE` 中的自定义限制条款（基于 MIT 修改，明确排除 Anthropic 与 Claude）适用于本仓库内全部原创模块（包括 `lawyerh-hot-topic-radar/`、`lawyerh-media-rewrite/`、`lawyerh-rewrite-workbench/`、`lawyerh-media-arena/`、`lawyerh-zhuque-check/` 与 `lawyerh-written-rigor-zh/`），**不覆盖**仅通过安装命令、思路借鉴或链接引用的外部第三方工具与公开来源：

## 一、开源精神激励与法律科技致敬

| 名称 | 作者 / 组织 | 链接 | 协议与说明 |
|---|---|---|---|
| **法穿 SI Copilot** (`FachuanHybridSystem`) | 黄崧律师（`Lawyer-ray`） | https://github.com/Lawyer-ray/FachuanHybridSystem ｜ https://github.com/Lawyer-ray | 开源精神激励与方向启迪；本仓库**未包含**其源码或二进制。遵循其上游仓库许可说明（GitHub 元数据标示 `Other`）。 |

## 二、同作者基础项目与第三方工具依赖

| 名称 | 用途 | 获取方式 / 链接 | 协议与说明 |
|---|---|---|---|
| **written-rigor-zh**（已内置 `lawyerh-written-rigor-zh/legacy-v1/written-rigor-zh/`，源自同作者 [Terry0918/written-rigor-zh](https://github.com/Terry0918/written-rigor-zh)） | 严谨中文书面语、公文/法律文书/报告去 AI 味与交付质量 Skill | https://github.com/Terry0918/written-rigor-zh | 本仓库内置版本已统一为根目录**自定义 MIT 修改版（排除 Anthropic / Claude）**；详见 `lawyerh-written-rigor-zh/legacy-v1/written-rigor-zh/LICENSE`。 |
| **Open Computer Use** (`ocu`) | 可选：跨平台开源 Computer Use CLI 与 stdio MCP 服务，用于在多 Agent 桌面客户端间自动执行评测流程 | https://github.com/iFurySt/open-computer-use ｜ `npm install -g open-computer-use` | 本仓库仅提供调用说明与集成方法，**不包含**其二进制或源码；遵循上游 **MIT** 许可。 |
| **Pillow** (`PIL`) | 可选：`lawyerh-media-arena/scripts/export_long_image.py` 导出 `1080px` 竖屏榜单长图 | `pip install Pillow` | 仅运行时可选导入，**未打包**其源码或二进制；遵循其上游开源协议。 |
| **腾讯朱雀 AI 检测助手** | `lawyerh-zhuque-check/` 独立模块对接的外部公开检测入口 | https://matrix.tencent.com/ai-detect/ai_gen_txt | 仅通过用户登录态网页或官方 API 合规检测，**不含任何绕过登录/验证码/反爬代码**。 |

## 三、写作方法论与校对规范参考开源项目（11 项）

以下项目仅在 `lawyerh-written-rigor-zh/legacy-v1/written-rigor-zh/references/sources.md` 中作为**方法思路与核对工艺参考**，**未复制第三方代码、提示词或语料库**；详尽核对日期、适用限制与许可文件链接见该 `sources.md`：

| # | 项目 | 链接 | 上游许可（按 `sources.md` 核对） | 采用的思路 |
|---|---|---|---|---|
| 1 | `wocessade/gongwen-writing-skill` | https://github.com/wocessade/gongwen-writing-skill | MIT | 先选文种，再起草与核版 |
| 2 | `maoningwood/gongwen` | https://github.com/maoningwood/gongwen | MIT | 打开成品核查中文字体与实际排版 |
| 3 | `blader/humanizer` | https://github.com/blader/humanizer | MIT | 分类对读原句和改句，识别虚假对立、限定叠加和意义夸大 |
| 4 | `ai-zixun/humanizer-zh` | https://github.com/ai-zixun/humanizer-zh | MIT | 段落层面复核翻译腔、机械结尾和套话 |
| 5 | `syydaniel/renwei` | https://github.com/syydaniel/renwei | MIT | 初稿回读主张与因果链、套话与压缩分析、前后对照、本地表达库与防改过头 |
| 6 | `geekjourneyx/md2wechat-skill` | https://github.com/geekjourneyx/md2wechat-skill | 自定义 Source Available | 比较编辑强度与对照方式，独立定义轻校/标准/深改三档（无移植） |
| 7 | `Youchu-lawhub/gutachten-civil-case` | https://github.com/Youchu-lawhub/gutachten-civil-case | Apache 2.0 | 将请求拆解为可查明的成立条件与异议 |
| 8 | `K-Dense-AI/scientific-agent-skills` | https://github.com/K-Dense-AI/scientific-agent-skills | MIT | 核查主张与原始证据是否相称、校对引文 |
| 9 | `AiverAiva/zhlinter` | https://github.com/AiverAiva/zhlinter | MIT | 按语境区分中英文标点、单位、符号和专名 |
| 10 | `KKKKhazix/khazix-skills` | https://github.com/KKKKhazix/khazix-skills | MIT | 原文与修改稿对照、分层自查与“读到卡顿回改” |
| 11 | `KKKKhazix/human-writing` | https://github.com/KKKKhazix/human-writing | MIT | 主干先出现、动作顺势承接、长定语拆开、朗读回看 |

## 四、公开示例事实来源

| 名称 | 用途 | 链接 | 版权说明 |
|---|---|---|---|
| **微信公众号「数字生命卡兹克」《AI正在校园里，制造一种新的不公平》**（2026-12-21 虎嗅网授权转载） | `lawyerh-media-arena/examples/round7_campus_ai/` 改写对照样本的公开议题来源 | https://www.huxiu.com/article/4915144.html | 版权归原作者所有。本仓库示例**仅保留结构化事实台账与来源链接**，不包含原作者整篇正文；仅用于改写方法论教学与多模型评测对照。 |
