# 每日投资·科技·能源产业情报研究系统 V4.0

基于 Antigravity Agent 构建的个人产业情报研究与可视化分析系统，聚焦四大核心领域：
1. **A股市场、投资机会及宏观政策**
2. **AI、科技、互联网及开源生态**
3. **电网一张图、计算推演及电网数字化**（核心业务）
4. **虚拟电厂、综合能源及新型电力系统**（未来拓展）

## 目录结构
- `config/`：系统配置、信源清单、重点企业/机构监测名单、专项研究主题
- `data/`：SQLite 历史情报数据库 (`intelligence.db`) 及分类 JSON 备份
- `reports/`：每日生成的交互式 HTML 报告、Markdown、JSON、来源记录及历史归档首页 (`reports/index.html`)
- `templates/`：本地依赖 (`vendor/echarts.min.js`) 与报告模板
- `scripts/`：数据库初始化、归档、校验与自动化脚本
- `logs/`：每日执行与浏览器验收日志

## 运行与校验
```bash
python3 scripts/init_and_archive.py
python3 scripts/validate_report.py 2026-12-01
```
