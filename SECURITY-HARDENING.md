# V5.1 API Key 安全加固（2026-12-24）

基线：`codex/v51-automatic-review`，commit `56df38369f98bd1625cd2f694a8056935013504b`。本次仅代码及 Mock 测试；未配置生产密钥、未部署、未合并。

| 风险 | 代码位置 | 防护与测试 |
| --- | --- | --- |
| H-01 | `.github/workflows/daily.yml` L19–114 | generate 独立只读 Job、禁用 checkout 凭据持久化、模型 Secret 仅注入生成和预扫描步骤；publish 独立 Job，无模型 Secret，恢复并核验固定清单。生产只定时/手动触发，分支保护默认分支。实际 GitHub 权限及发布仍需管理员确认。 |
| H-02 | `scripts/secure_http.py` L5–11；`scripts/collect_news.py` L215；`scripts/openai_review.py` L7、89；`worker/index.js` L67 | 所有鉴权模型请求禁止任何重定向，包括同域。回归测试以本机两个 HTTP 服务模拟 301、302、303、307、308，目标收到 0 次请求；Worker Mock 验证 redirect:error 及仅调用一次。 |
| H-03 | `assets/assistant.js` L4–17、47、64；`assistant.html` | 移除自定义 URL，默认不配置远程服务；管理员编辑固定可信 HTTPS 端点。两个 Node VM 测试验证未配置不发送请求、配置后无视任意输入且拒绝重定向。 |
| H-04 | `scripts/publication_gate.py` L10–64；`.github/workflows/daily.yml` L57–73、94–109 | 在上传 artifact 之前检查实际环境凭据（原始、常见编码）和密钥特征，检查 SQLite 原始字节；发布侧再次检查固定 8 文件，拒绝未预期内容和符号链接，失败阻断。测试使用模拟凭据、二进制 DB 内容、Base64、超范围文件及符号链接。 |

## 本地验证

- Python unittest 27/27；Worker Mock 5/5；助手安全 Mock 2/2；现有模拟器测试通过。
- 本期真实归档 `validate_report.py 2026-12-24` 通过；发布 8 文件 stage/restore 均通过；原 SQLite integrity_check = ok。
- 5 个 Actions 完整 SHA 均与官方 action 仓库的真实 commit 一致，GitHub 返回 verified=true。未实际运行生产工作流。
- 本地 Playwright 回归未完成：运行环境缺 Chromium 浏览器二进制。CI 保留浏览器回归步骤。
- 真实付费 API 调用 0 次，历史数据未作为本次修改提交。

## 管理员上线前操作（本 PR 不执行）

1. GitHub Settings → Environments，建立 `daily-models`，将部署分支限制为 `main`。创建分别命名的 OPENAI_API_KEY、DEEPSEEK_API_KEY、GEMINI_API_KEY（如使用该备用模型）；确认 Environment 密钥可用后再从仓库级移除同名凭据。仓库级同名 Secret 仍可能被其他工作流引用，迁移前不应启用 GPT。
2. 若需要人工审批，在 Environment 配置 Required reviewers；这会使每次定时运行等待批准，不能同时承诺全自动无人值守。建议首次试运行采用审批，稳定后由管理员选择保留审批或仅使用受保护 main + 严格变更审核。查看账户套餐支持情况。未批准前不要运行生产。
3. Settings → Rules/Branches，保护 main，审查 `.github/workflows/` 和 `scripts/` 变更；确保定时报告允许通过限定发布身份写入，避免意外阻止原有日报更新。GitHub Actions 默认权限设置为只读；审查机器人、协作者及安装的 Apps；限制可运行 Actions。启用两步验证。
4. Settings → Code security，确认 Secret Scanning 与 Push Protection 实际启用；检查历史告警。若确认泄露，单独批准撤销/轮换。此 PR 无读取管理员设置的权限，不声称已启用。
5. OpenAI 使用独立项目受限 Key，设置账单告警和合理限额；应用内预算不能替代账户侧防护，无真实密钥试跑前不宣称生产防护已验收。
6. 远程助手非自动审核必需。仅当确实需要时部署可信 Worker，由管理员在 `assets/assistant.js` 固定完整 HTTPS 地址，并审核 Worker 来源、授权、访问令牌有效期/轮换方案；现有 Worker 单一长期令牌机制不等于短期身份认证。未配置时继续使用本地检索，不要求用户向任意地址发送令牌。
7. 合并前运行无密钥 PR CI，核对所有测试；确认 V5.1 PR 与 main 的差异。仅在用户批准后合并并手动触发一次受控生产验证（将产生模型费用）。

## 剩余边界

- 只读模型 Job 可访问自己的模型 Secret；恶意已获授权代码仍可能主动外传。必须配合 main 保护、审查与安装权限管理。扫描不能识别任意混淆/拆分的密钥，亦不能替代 GitHub Secret Scanning。
- Artifact 是公共仓库中可能可访问的内容，因此只允许经密钥扫描且本来要发布的八个文件；既有 Pages 历史文件未改动，仓库既有公开范围需管理员另行评估。
- 生产 Job 将不再因 workflow push 自动消费 API，定时及手动触发保留；并发变更时快进 push 失败而不是自动 rebase 上生产。
- 旧有 SQLite 费用账本若 Job 在持久化前异常终止，其预约记录可能丢失；需生产前确认预算风险，不能把应用额度视为供应商绝对硬上限。
