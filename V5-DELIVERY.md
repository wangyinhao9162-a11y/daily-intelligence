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
在具有 Cloudflare 权限的账户中进入 worker 目录，使用 Wrangler 登录后执行 npx wrangler deploy；通过 npx wrangler secret put OPENAI_API_KEY 与 npx wrangler secret put ACCESS_TOKEN 配置服务端密钥，访问令牌应为高熵随机值。助手页输入 Worker HTTPS 地址及访问令牌。GPT 对话上限 $0.05/日，20 次；自动复核单次预约上限 $0.05。目前自动复核尚未配置 GitHub Secret 或持久化每日额度，因此不启用。原有定时任务保留。

## 验收
本地 Python 12 项、Worker Mock 3 项、现有浏览器回归和新增工作台及助手测试均通过（1440、390、320px Chromium）。无真实付费接口调用。生产密钥、Cloudflare Worker 实际授权、生产 GPT 联通及 Safari 真机待确认。原始日报与 SQLite 文件未改动。

## 后续完整方案差距
项目身份合并目前按规范化名称，跨阶段名称变化仍待人工匹配；区域视图为分组筛选，尚无省级地理底图。原文全文抓取、新闻增量缓存、独立媒体交叉验证、模型结果缓存、DeepSeek 持久费用控制与 GPT 自动研判日账本仍需补充，企业档案基于新闻关联，尚无独立企业介绍与经营数据。当前实现为可验证的工作台基础版本，完整 V5 全量验收尚未达成。
