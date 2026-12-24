# 每日投资 · 科技 · 能源产业情报 V5.1

[打开简报](https://wangyinhao9162-a11y.github.io/daily-intelligence/) · [历史归档](https://wangyinhao9162-a11y.github.io/daily-intelligence/reports/) · [Actions 运行记录](https://github.com/wangyinhao9162-a11y/daily-intelligence/actions)

简报覆盖电网一张图与计算推演、虚拟电厂与综合能源、A 股与宏观、AI 与科技。网页版提供电网一张图与计算推演专题、能力复用矩阵、能源软件与虚拟电厂双测算、收盘数据（有交叉核对来源时）、分级机会和历史搜索。每个新刊同时归档 HTML、Markdown、JSON、信源记录和 SQLite 历史数据。

## 自动发布

- 每日按 `Asia/Shanghai` 时区 **07:23** 触发主流程，**08:17** 补跑。GitHub 排队及站点部署耗时会影响实际上线时间。
- 生产日报仅接受默认分支的定时或手动触发；工作流变更不再自动触发付费 API。PR 检查只使用 Mock。
- 日报生成、提交和线上核对串行执行。已有完整一期时直接核对 Pages。只有信源速览时，补跑会尝试补齐模型分析并沿用期号。
- 工作流维持现有从默认分支发布的 Pages 配置。它会核对线上日期和生成时间，发现旧版时请求 Pages 重建，持续未更新时在 Actions 中标记失败。
- Actions 的 **Daily Intelligence → Run workflow** 可立即补跑。选中 **重做今天已发布的简报** 可主动更新当天已完成的版本。

## 模型及信源

| 仓库配置 | 用途 |
| --- | --- |
| Secret `GEMINI_API_KEY` | Gemini API |
| Secret `DEEPSEEK_API_KEY` | DeepSeek API |
| Variable `REPORT_PROVIDER` | 首选生成后端，默认为 `deepseek`，也可设为 `deepseek` |
| Variable `GEMINI_MODEL` | 默认为 `gemini-3.8-flash` |
| Variable `DEEPSEEK_MODEL` | 默认为 `deepseek-flash` |

- 首选模型出错或未通过信源校验时尝试备用模型。两者不可用时，仍可发布带出处的 RSS 信源速览。信源暂时不可用时发布标明时效和证据缺口的独立研究及测算，补跑仍会重试采集。
- 候选从近 24 小时优先选择，必要时补充 72 小时窗口的资料。机会的 A/B 级需要匹配阶段的官方直链，聚合新闻保留入口及 C 级待核验状态。
- 通过 `config/sources.json` 调整 RSS 查询与官方政策列表，通过 `config/watchlist.json` 调整重点企业和区域。

## 本地运行

使用 Python 3.12，无需安装生产依赖。

```bash
python scripts/run_daily.py --rebuild-index
python scripts/validate_report.py
python -m unittest discover -s tests -v
python -m http.server 8000
```

## V5.0 工作台

- [产业情报工作台](https://wangyinhao9162-a11y.github.io/daily-intelligence/workbench.html) 提供省级地图、项目时间线、企业追踪、历史趋势和自动研判费用记录。
- [智能助手](https://wangyinhao9162-a11y.github.io/daily-intelligence/assistant.html) 支持本地历史检索及授权 Worker 问答。
- 可选 Secret `OPENAI_API_KEY` 用于 GPT 重点复核，缺少密钥时继续采集与生成。
- [实施、测试与生产配置](V5-DELIVERY.md) 包含来源采集、安全、费用账本和 Worker 部署说明。

## V5.1 自动审核

自动重点审核与最终研判使用 OpenAI API，须配置 `daily-models` Environment Secret。未配置时保留初筛并标注待审核。辅助聊天维持独立 Worker 及 $0.05 每日额度。自动审核中心位于 `review.html`，完整开发验收见 [V5.1 交付报告](V5.1-DELIVERY.md)。

安全加固、管理员待办及测试证据见 [API Key 安全加固](SECURITY-HARDENING.md)。交互助手默认关闭远程服务；管理员须先审核并固定 `assets/assistant.js` 中的 `WORKER_ENDPOINT`，用户不再能够输入自定义服务地址。
