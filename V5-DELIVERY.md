# Daily Intelligence V5.0 阶段交付与生产检查

## 架构审查
原有 Python 标准库 RSS/政策索引采集、生成器、SQLite 四张表、日报 JSON/Markdown/HTML、GitHub Pages 和两次定时任务均保留。已有来源筛选、来源编号约束、机会阶段验证、同日恢复及模拟器复用。

## 实施内容
- DeepSeek 优先，Gemini 可配置回退；可选 GPT 重点证据复核，S/A/B/C/D 信源等级与 A/B/C/D 审核等级独立。
- 静态工作台：7/30/90 日历史、企业关键词、地域与阶段过滤、归档新闻统计、项目时间线。
- 助手：本地检索、快捷问题、连接授权 Worker 后多轮问答、复制与清空、重试、费用与 Token 显示。
- 森林绿与暖象牙 CSS、深浅色、移动端适配；历史原始日报文件留存。
- Worker 使用单人 Bearer 访问令牌、来源限制、Durable Object 事务预约每日费用、请求/输出上限和调用次数限制。默认关闭，待生产 Secret。

## 文件与数据
`scripts/evidence.py`、`scripts/openai_review.py`、`scripts/workbench.py`、`scripts/run_daily.py`、`scripts/render_site.py`；`config/models.json`、`config/settings.json`；`assets/workbench.css`、`assets/workbench.js`、`assets/assistant.js`、`assets/briefing.js`；`workbench.html`、`assistant.html`、生成的首页与归档；`reports/workbench.json`；`worker/`；测试。SQLite 在下一次归档时添加三个非破坏性索引，旧数据与数据库文件未迁移。

## 模型与价格
官方文档核对日期 2026-12-24。GPT 使用 gpt-6.1-terra，官方上下文 105 万，价格 $1/$0.05/$5 每百万输入/缓存/输出 Token。DeepSeek 使用 deepseek-flash，按高峰费率 $0.30/$0.006/$1.20。价格表 config/models.json。GPT 调用需要实际账户权限。
- https://developers.openai.com/api/docs/models/gpt-6.1-terra
- https://api-docs.deepseek.com/quick_start/pricing/

## Worker 部署
在具有 Cloudflare 权限的账户中进入 worker 目录，使用 Wrangler 登录后执行 npx wrangler deploy；通过 npx wrangler secret put OPENAI_API_KEY 与 npx wrangler secret put ACCESS_TOKEN 配置服务端密钥，访问令牌应为高熵随机值。管理员在 `assets/assistant.js` 中固定已核验的 Worker HTTPS 地址（`WORKER_ENDPOINT`），用户仅输入访问令牌；默认空地址关闭远程功能。GPT 对话上限 $0.05/日，20 次；自动复核单次预约上限 $0.05。目前自动复核尚未配置 GitHub Secret 或持久化每日额度，因此不启用。原有定时任务保留。

## 验收
本地 Python 12 项、Worker Mock 3 项、现有浏览器回归和新增工作台及助手测试均通过（1440、390、320px Chromium）。无真实付费接口调用。生产密钥、Cloudflare Worker 实际授权、生产 GPT 联通及 Safari 真机待确认。原始日报与 SQLite 文件未改动。

## 后续完整方案差距
项目身份合并目前按规范化名称，跨阶段名称变化仍待人工匹配；区域视图为分组筛选，尚无省级地理底图。原文全文抓取、新闻增量缓存、独立媒体交叉验证、模型结果缓存、DeepSeek 持久费用控制与 GPT 自动研判日账本仍需补充，企业档案基于新闻关联，尚无独立企业介绍与经营数据。当前实现为可验证的工作台基础版本，完整 V5 全量验收尚未达成。

## 五项补齐与验收（2026-12-24）
- 正文抓取：`scripts/article_evidence.py` 从允许的 HTTPS 信源提取正文，有限重定向、大小与超时控制，捕获标题一致性、时间戳、SHA-256，完整正文仅进入本地缓存；日报保留短摘录及原始链接。Google 聚合无法解析、付费墙、PDF、脚本渲染未取得正文时显示状态。生产 Actions 临时运行环境的完整本地缓存不会跨运行持久化。
- 独立证据：检查不同配置出版方的正文逐字摘录与事件标题，保留第二信源链接和依据。同集团来源排除，重复措辞只视为交叉线索，模型冲突仍待人工。无法取得正文或独立证据时保守降级。
- 费用账本：`scripts/model_ledger.py` 为 DeepSeek/Gemini/GPT 自动研判在 SQLite 建立事务预约、用量、费率、成本、失败状态和每日额度。真实账单以供应商结算为准，DeepSeek 使用高峰标准费率保守估算；Gemini 费率按官方 2027-01-01 生效变更自动切换。Cloudflare Durable Object 独立记录 GPT 交互，同样记录预留、失败、成功、Token、费率与费用，且提供授权账本读取。未取得 usage 的请求保留预留额度。Actions 正常提交数据库时持久化自动研判记录，异常终止前尚未提交的 SQLite 记录可能无法跨 runner 恢复。生产 GPT 需配置 Secret。
- 项目状态：项目名称去除明确阶段后缀，具备明确业主与地区时跨阶段关联，保留历史证据；无明确身份或存在名称歧义时保留独立线索。未知地区不映射。
- 产业地图：34 个省级区域的轻量示意地图（非边界地图），真实归档项目数量与省份、产业、阶段筛选联动，点击后可访问项目原始信源及历史阶段。没有可靠坐标时不标注具体位置。
- 本地验收：18 项 Python 测试、3 项 Worker Mock、现有模拟器、原有日报与新版地图/助手浏览器回归通过。SQLite 完整性 ok，原库 24 期、119 新闻、47 机会、62 跟踪记录原样保留。未调用真实付费 API。
- 生产剩余授权：Cloudflare Worker 部署、OpenAI Secret 配置、真实账户联通及费用对账。外部网站的可访问性与证据覆盖率会随实际采集变化，不能承诺所有聚合线索均能获得全文。

官方 Gemini 价格表：https://ai.google.dev/gemini-api/docs/pricing
