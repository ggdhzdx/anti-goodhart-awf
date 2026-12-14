# Cross-Domain Plain-Language Mechanism Report Blueprint (`author-plain-mechanism-brief@1.0.0-rc.24`)

## 1. Zero-Churn Execution Pipeline (`写前自动对账 + 最多 2 轮熔断`)

1. **第 0 步——动笔前 30 秒代码/原稿硬核对账 + 生成脚本内联本地门禁（零子代理空耗）**：
   - 先写 `reconciliation_ledger.json`，自动核验实验克级收率分子量（`MW * mmol * yield * 1e-3 == reported_g`，秒抓原稿分子编号笔误）、量纲换算公式（如反应–扩散厚度 `1e6 * sqrt((D * 1e-4)/(k * C))`、室温异构体玻尔兹曼比例）以及模拟源码主控方程的源汇项（`audit_prewriting_reconciliation_ledger`）。
   - 在 DOCX 生成脚本末尾直接内联 `audit_docx.py` 与本地 `plain_brief_gates.py` 预检，确保 `v1.docx` 一次性零格式/缩写/图注引导词报错。
2. **第 1 步——前两页平实人话定调 + 四区低认知负荷架构**：
   - **第 1 区（第 1 页《内容提要》，80–1200 字）**：零求解器词、零统计检验黑话、零 AI 提纲腔（禁 `一句话结论：`、`要同时顾住哪`、`A + B` 电报拼词）。
   - **第 2 区（第 1..M 节机理与设计主线，单段 <=650 字，总计 <=10500 字）**：物理实体作主语做具体动作；一证一图紧跟对应论点，逐图讲清“图里看到什么趋势 + 为什么能证明结论”。
   - **第 3 区（独立《计算方法与指标定义说明》章节）**：集中交代模拟盒、量子化学泛函基组、抽样与估计量定义。
   - **第 4 区（文末逐条编号《适用范围与后续验证边界》 + 《附录》）**：集中放置原生 OMML 独立公式与《未予准入正文的探索性计算与排除原因备案》。
3. **第 2 步——最多 2 轮封顶审查、外部通道单次超时熔断与本地 1 秒收尾（`verify_bounded_delta_closeout`）**：
   - 严格区分 **`BLOCKER`（数据/公式/结构/单变量逻辑硬伤）** 与 **`STYLE_OR_GLOSS`（免责语气词/缩写补注）**；
   - 外部通道一旦发生 `UPSTREAM_PRECOMMIT_300S_ABORT`、`OUTER_SAFETY_REFUSAL` 或 `CLI_TIMEOUT`，单次即开路熔断并透明披露，严禁跨轮盲目重试；
   - 一旦某轮 `blocker_count == 0`（或已达硬上限 `2` 轮），**严禁为了修辞免责词再重跑子代理**；微调措辞生成定稿后，直接通过 `--baseline-audited-docx` + `--convergence-ledger` 在本地 1 秒内验证标题不变、数字集合不变且 20 重本地门禁零退化即刻收工！

## 2. Anti-Goodhart Gate Summary (`1.0.0-rc.24` / `SciWord@1.0.0-rc.37`)

| Gate / Reviewer | Failure Mode Blocked | Hard Verification Mechanism |
| :--- | :--- | :--- |
| **`audit_prewriting_reconciliation_ledger`** | Leaving gram-yield molecular weight typos, $\sqrt{1000}$ unit slips, or missing PDE sink terms for late LLM rounds to catch. | Deterministic math/stoichiometry & `.py` source-token verification at Step 0. |
| **`audit_external_channel_circuit_breaker`** | Wasting `3 × 5+` min retrying an external web/CLI channel that already hit `300s` precommit abort or outer keyword filter. | Enforces single-strike circuit opening + mandatory `disclosed_to_user=True`. |
| **`verify_bounded_delta_closeout`** | Running 5–7 full LLM rounds over hedging wording (`表明` vs `相容`) or edit-induced acronym deletion ("whack-a-mole"). | Hard caps full LLM rounds at `<= 2`, blocks post-zero-blocker LLM rounds, and verifies numeric/heading invariance locally in `< 1s`. |
| **`audit_natural_human_prose_and_anti_ai_tics`** | AI self-Q&A (`一句话结论`), `①②③` counting templates, translationese, defensive parentheses, and `+` splicing. | Regex + phrase blacklist across Zone 1–2 prose and tables. |
| **`audit_split_figures_and_standalone_methods`** | `(a)(b)(c)(d)` composite dumps, bare figures without visual/causal cues, or protocol soup in storyline sections. | Verifies standalone figures, visual + causal cues, and standalone `计算方法` chapter. |
| **`audit_evidence_admissibility_and_quarantine`** | Keeping unoptimized/noisy/superseded runs via disclaimer laundering (`仅作定性旁证`). | Strips `EXCLUDED` tokens from main body/figures and enforces Appendix quarantine. |
