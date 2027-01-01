## 2026-12-30 — Daily recovery
Start public scan first. On Windows Schannel credential failure use git -c http.sslBackend=openssl fetch origin with certificate checks enabled. Workday scans up to six tenants concurrently, serial within each tenant. Check source_health after exit. Merge reads repository-root Windows files and falls back to the latest prior date. Reconcile Gmail Sent into sent_history.json before finalizing. Raw feeds, rejected links and unsent drafts do not prove delivery. Never send the incomplete-scan placeholder. Retry unavailable browser sources separately, preserve dated historical inputs, and log gaps including manual searches. Do not advance the company rotation until checked.

The former public `mrzero0000boiii/quant-radar` JSON endpoint is retired (404). It is no longer a cloud scan source and is not retried; local Windows/custom radar exports remain the authoritative radar supplement and are merged separately. Web rotation must not be suppressed by stale `.radar_firms.json` coverage metadata.

# Ling 找工作流程 · 完整操作手册 (WORKFLOW.md)

> 目的：任何 agent（Codex、另一个 Claude 等）只读这个仓库就能复刻全部日常产出。
> **维护规则：流程、脚本、过滤规则、时间、来源有任何改动，必须在同一天更新本文件和仓库里的脚本副本。**
> 最后更新：2027-01-02

## 2027-01-02 历史输入日期及回执

- Windows fallback 数据逐文件解析实际日期，finalize 外部卡片保留原始 first_seen；邮件与过滤行把历史来源标为 historical YYYY-MM-DD，不冒充实时浏览器。
- 本次发现的实际 Gmail Sent 中存在仓库未记录的后续邮件，必须在最终审核前读回并补入 sent_history；按真实发件ID、岗位ID、公司标题地区去重。
- 审计查询应区分提交查询、归属结果、单独重试与官方职位正文核实，不能将查询本身计为完整轮换覆盖。

## 2027-01-01 正文审核与覆盖修复（最高优先级）

- `Strategist`、`Strat`、`Strats` 属量化/交易候选词；不能因为标题未出现 Quant/Trading/Markets 就排除。Associate 同样允许。真实职责、年限、学历、地点、日期、猎头、已投/已发仍需审核；交易岗日常管理交易簿风险不等于 Risk 岗。Workday 搜索加入 strategist/strats。
- scan 退出并完成 add、浏览器导入及合并后，先运行 `python -X utf8 cloud/job-search/scripts/finalize_daily.py --date YYYY-MM-DD --prepare-review`，再运行 `python -X utf8 cloud/job-search/scripts/fetch_review.py --date YYYY-MM-DD`。读取 `pending_review.json` 与 `daily/legacy_recovery_missing_<date>.json`，逐项补搜官网/ATS；对于可读正文可用 `fetch_review.py --date ... --show-url URL` 实际阅读，不得把 HTTP 成功等同审核成功。查不到时在对应原 URL 的 review 写 `decision=pending`、具体 `status`（HTTP/超时/登录/正文不可读/官方链接未找到/未尝试等）、`note`、实际尝试时间与证据 URL；不得编造尝试。只有正文和条件审核后才写 include/exclude。已核实但尚无真实发送凭据、未完成审核的岗位保留在跨日队列，缺链接的旧误排逐日补搜；优先处理旧 Strategist/Associate 误排和最新候选。已投/已发仍去重。
- `--prepare-review` 不改日报正文和 jobs.csv；完成实际审核后再执行正常 finalize。当日已有真实发送回执时加 `--supplement`，保留原日报和邮件，只生成未发送新增。没有核实新增且仍有待审核/覆盖缺口时不得发空报。最终报告分开统计实际排除与待正文核实，不宣称后者是不合适岗位。
- `next-batch --n 80` 现在只预览；完全查完并保存逐公司审计才执行同样参数加 `--advance`。未完成则保留游标。
- 浏览器清点以本次实际实例为准：只接受 type=iab。缺少实例/工具时，两站标注 blocked，成功页数 0，coverage_complete=false；不得启动 Windows Chrome 作为替代。若 iab 存在，分别验证登录、搜索条件与成功页数；超时后重连一次并分站重试。Gmail 48 小时提醒及官网补搜独立记录，不能计为浏览器成功。导入文件每组提供 `successful_pages`、`scanned_at`、`status`/`error`；未提供证据的旧文件不得声称完整覆盖。
- 大文件上传必须按完整原始字节计算 Git blob SHA 并核对服务返回 SHA；尤其 `filtered_log.csv` 应在上传前后严格 UTF-8 CSV 读取、核对行数和哈希。若不一致不得移动远端分支；从有效副本恢复，保留所有历史行。每次定时运行先检查最新 Git 分支，防止覆盖不同步的 Windows 更新。

## 2026-12-29 职级与时间更新（优先于所有旧约定）

- LinkedIn/Handshake 改用 ChatGPT 内置浏览器 iab，visibility=false，不依赖 Windows Chrome 或 CDP 9223。每次定时运行先验证实际会话与搜索结果，跨运行登录状态不能假定持久有效。原 Windows 原生 quant-radar 仍可提供已同步结果。
- 浏览器结果接入见 `cloud/job-search/browser/README.md`；先导出实际可见卡片，再运行 `ingest_browser.py`，之后 merge/finalize 直接读取 `browser/browser_<date>.json`。未完成全量搜索必须标记 coverage_complete=false。
- Handshake 当前为按钮式卡片，不能依赖 a[href] 判定有无岗位。LinkedIn 卡片去掉 Verified job 标签后再去重，避免公司字段错位。Administrative 不得因包含字母片段 strat 被识别为 strats。
- 审核可记录 `official_apply_url`；最终 CSV 仅输出实际官网/ATS链接，不把 LinkedIn/Handshake 链接当官方入口，保留 opportunityId 等身份参数。测试不发邮件，不写虚假发送回执。

- Associate、Summer Associate、Quant Associate 均允许；排除更高职级 AVP/Assistant Vice President、VP/Vice President、Director/MD、Head、Principal，以及既有 senior/经验门槛。其他岗位类型、risk、PhD-only、已投/已发规则保持生效。
- 重新核对旧规则仅因 Associate 被排除的候选；旧 skip 或 review 不能直接作为永久排除结论，必须重新读正文。
- ChatGPT 每日任务改为北京时间 Asia/Shanghai 凌晨 03:00 左右，flexible_schedule；目的是避开用户晚间使用时段，不保证平台 5 小时额度重置时间。日报和 Python local_day() 统一使用北京时间。
- Windows 原生 Python 扫描时间暂时保持不变；凌晨汇总先取最近一次已完成的 Windows 日报/LinkedIn 输出和 LAST_RUN.txt，注明实际源日期及时间并去重。不要因为当天 Windows 扫描尚未运行而漏读前一日最近结果。必要时在 cloud/ 下按汇总日期准备输入副本，并注明原始文件名；不得把旧数据写成当天新扫描。
- 本地 quant-radar 是主要扫描来源，公共 GitHub 数据源只作补充；公共源 404 与本地运行结果分别报告。

## 2026-12-28 修复与执行约定（与下文冲突时以本节为准）

- Python 日期显式使用 `America/New_York`，不依赖执行主机默认时区；Windows 运行 Python 一律加 `-X utf8`。
- Git 证书错误使用环境提供的 CA bundle（`http.sslCAInfo` 指向 `SSL_CERT_FILE`），不关闭 TLS 验证；仓库写回可用已连接 GitHub API，分支更新须核对最新 head，保留并发 Windows 提交。
- 直接在仓库 `cloud/` 工作时，无需 `/mnt/project-files`；`cloud/sync_from_project.sh` 在外部项目目录不存在时安全跳过复制。外部镜像根可用 `JOB_RADAR_PROJECT_ROOT` 指定。
- 去重保留 Unicode；Moka 的 `#/job/<UUID>`、Balyasny 的 `jobReq`、UBS 的 `jobid` 等参数属于岗位身份。只移除跟踪参数；不能将同一招聘入口下的不同岗位折叠。Moka 换招聘入口而 UUID 不变时仍按同岗位已投处理。
- 2028 届全职 new grad 不因年份自动删除；硬性年份排除针对 Summer 2028/2028 实习。正文若只接受 2028 届及之后毕业生，则另记“毕业窗口不符”，不能误记 Summer 2028。
- `merge_external.py` 同时读取当天 review，避免已确认的正文排除仍出现在中间合并日报。
- 最终汇总对 Windows 与云端统一执行岗位类型过滤；中文量化/交易/策略研究参与目标识别。正文未确认的候选保留审计记录并暂缓，不把搜索不到解释成无岗位。
- 每日网页查询须保存轮换 80 家、完整人工名单与失败公司查询记录；可在 scan 期间查询和准备 review，**必须等待 scan 退出后再 add 或改 jobs.csv**。不要为手工添加再跑完整 scan。
- Javelin Workable slug 从失效的 `javelin` 改为官网核实的 `javelin-global-commodities`；修复后的单站重试结果单独记入当天日志。
- ATS/Workday 对 404 等永久 HTTP 错误不反复重试，429/5xx 继续退避；stdout 逐公司写进度。
- `fetch_jobs.py scan` 新版额外写 `cloud/job-search/daily/source_health_<date>.json`，保留完整源错误及 Workday 站点失败信息。代码变更前启动的旧进程仍执行旧版；本次若只剩旧 stdout 的汇总警告，要注明具体逐站状态未完整保留，不能据此虚构站点成功。
- 同日邮件已存在时，`daily/new_<date>.md`保留当天全量并标明已发部分；补发正文另存`daily/email_<date>_catchup.txt`，不得重发已发岗位。
- Gmail Sent 是发送去重真源。读取可见历史纯文本正文，恢复 `sent_history.json` 缺失的真实 message ID/日期/CSV；准备好的正文不算已发送。发信前再次查询当天标题，已有当天邮件只补尚未发送的新行。
- 当天 Windows `new_<date>.md` 内的 LinkedIn/Handshake 状态也必须核对；LinkedIn checkpoint 不重试绕过。独立 `linkedin_<date>.md` 缺失与嵌入源已阻断分别记录。

## 2026-12-27 接手更新（与下文冲突时以本节为准）

- 只搜集岗位，不投递。ChatGPT 每日任务在 `America/New_York` 01:00 运行，周末照常；Windows 原有扫描保持不变。
- 额外硬性过滤适用于全部来源：排除 Associate 及以上、senior、要求至少 2 年相关经验、中介猎头；PhD-only、risk、Summer 2028、Reposted、已关闭、Simplify 已投同样排除。签证不用于过滤。
- 使用现有 Simplify 10/24 快照，不索要更新。保留中文公司/岗位字符参与去重，不能把中文归一化为空字符串。
- Python 3.11+，Windows 使用 `python -X utf8`；ATS/Workday 配置路径已改为相对 `cloud/`，不再需要 `/mnt/project-files` 符号链接。
- `scan` 完整结束后才允许 `add`。手工补搜后运行 `report`、`merge_external.py` 和最终汇总，不再为了手工添加重复跑一次完整网络扫描。
- 每天必须搜索 Millennium、Citadel、Two Sigma、DE Shaw、Balyasny，`manual_watch.md`、轮换 80 家及抓取失败公司的补搜不得把搜索不到解释成无岗位。
- 将正文核对结论写入 `cloud/job-search/daily/review_<date>.json`：以岗位 URL 为键，值为 `decision` (`include`/`exclude`)、`note`、`official` (是否核实官网)、可选 `job_id`/`posted_date`/`deadline`。不编造发布时间和截止日期；ATS updated_at 不是首次发布时间。
- 完成扫描、合并和正文核对后运行 `python -X utf8 cloud/job-search/scripts/finalize_daily.py --date YYYY-MM-DD`。生成根目录 `daily/new_<date>.md`、`daily/email_<date>.txt`、候选审计 JSON；所有最终过滤追加到 `cloud/job-search/filtered_log.csv`。风险/学历/资历等过滤必须逐条记，非目标大类在日报只给数量。
- 最终汇总合并 Windows 与云端岗位，按地区列全部新岗位；同时对照仓库以往日报及 `sent_history.json` 去重。现有 `new_<date>.md` 根文件保留为 Windows 原始输入，最终清单写 `daily/`。
- 发信前查 Gmail sent：收件人 `qiling3456@gmail.com`，标题 `[Daily Jobs] YYYY-MM-DD`。已有当天消息时不重发相同岗位；如有确切尚未发送的新增可补发仅含新行的 CSV。发送后将实际 Gmail message ID、日期和纯文本 CSV 保存到 `sent_history.json`，不要把准备好的邮件当成发送成功。
- 邮件只能为一个 `text/plain` MIME 部件，正文纯 CSV（无说明/附件/HTML），十列及枚举遵守第 5 节；没有新岗位为 `No new jobs`。官方链接只填直接官网/官方 ATS，不能填写 Google 跳转、LinkedIn 或第三方聚合链接。
- 来源失败保留失败状态和覆盖缺口，尤其 Handshake `LAYOUT NOT RECOGNIZED` 不是“成功扫描 0 条”。自动重试不能绕过验证码或异常活动检查。
- 当前 Windows 源 2026-12-27 已到；Handshake 布局识别失败。Git CLI 网络读取可用 OpenSSL 后端，但沙箱内 Windows Credential Manager 写入失败，推送改用已连接 GitHub API，不改认证或降低 TLS 校验。
- 数据、流程与修复当天提交 `main`；Windows 原目录写入权限与执行环境不同，不把仓库镜像修复声称为已部署到原计划任务。后续运行仍须核对源健康状态。

---

## 0. 一句话概览

每天美东 ~0:15 Windows 机器扫描（quant-radar 641 家公司 ATS、LinkedIn 48h、Handshake、香港招聘网站），结果 git push 到本仓库；美东 1:00 云端跑 `fetch_jobs.py`（Simplify/NUFT/vansh 等公开列表 + ATS 直连 + 网页搜索），拉取本仓库的 Windows 结果合并，去掉 Ling 已投过的（Simplify 导出），按规则过滤，生成当日中文清单 + 扫描日志，并给 `qiling3456@gmail.com` 发一封机器可读的邮件。**只找岗位，不投递。**

## 1. 目标与身份（过滤依据）

- 2027 年夏或 12 月毕业。要 **2027 实习（含 off-cycle）** 和 **2027/28 全职 new grad / entry / junior / campus**。
- 岗位族：quant research、quant trading、trader / trading、commodity trading、卖方 quant strats（structuring、derivatives、global markets 项目可）。
- 地区：US、UK、Singapore、Hong Kong、中国内地（邮件 region 字段还允许 EU）。
- 签证：US 需 sponsorship（有 CPT/STEM OPT），UK/SG 需工签。**不因 sponsorship 字样筛掉岗位**；只有明确要求美国公民的标 skip。

## 2. 过滤规则（全部必须执行，被过滤的要进日志）

| 规则 | 来源/日期 | 实现 |
|---|---|---|
| 排除所有 risk 岗（risk analyst / risk management / quant risk / credit risk） | Ling 2026-10-21 | `fetch_jobs.py role_ok/HARD_EXCLUDE`、`merge_external.py RISK` |
| 排除只招 PhD 的岗位（标题含 PhD/Postdoc/博士 且没有 Master/Bachelor/MS） | 2026-10-26 | `phd_only()`；正文才写 PhD only 的靠正文核对（第 5 步） |
| 排除所有 **Summer 2028** 项目，不列不发，日志记 "2028暑期项目(Ling不要)" | 2026-12-01 | `S2028` 正则（fetch_jobs + merge_external keep()） |
| 排除 Ling 已投过的（Simplify 导出 `simplify_applied.csv`，公司+岗位名或链接匹配），日志记"已在 Simplify 投过" | 2026-10-25 | `load_applied()/applied_match()` |
| 资深岗：senior / VP / director / manager / principal / lead / head（实习除外） | 初始 | `HARD_EXCLUDE` |
| 非目标：软件/工程/开发/运营/合规/审计/会计/税/HR/IT/基础设施/数据分析/估值/保险等 | 初始 | `HARD_EXCLUDE`, `NON_TARGET` |
| LinkedIn/Handshake 额外：去掉 Reposted（只要 48h 内真首发）、猎头/中介（`agencies.txt`）、要求 2 年以上经验、已关闭不收申请、Simplify 已投 | 2026-11-07 / 12-12 | Windows 端脚本 |
| 不提醒 Ling 重新导出 Simplify CSV；静默用现有快照（10/24 起） | 2026-11-02 | 流程约定 |
| 跨来源去重：同公司同岗位只列一次；不重复前几天发过的 | — | `row_key`、jobs.csv `first_seen` |

## 3. 机器与职责

### 3.1 Windows（Ling-Desktop）— 需要登录态 / 中国或亚洲网站的扫描
- 目录：`C:\Users\Administrator\claude-transition\quant-radar`（quant-radar 基于 github mrzero0000boiii/quant-radar，无 license，仅个人用）。
- 计划任务（隐藏窗口运行，有运行锁，超时 3h，开唤醒）：美东 ~0:15 执行 `run_daily.bat`，依次：
  1. quant-radar：641 家公司的 Greenhouse/Lever/Ashby/Workday 等 ATS 扫描 → `daily/new_<date>.md`（分节 `## US/UK/SG/HK/CN/Boards`，行格式 `- company | title | location | url`）。
  2. `boards_hk.py`：JobsDB HK、JobStreet SG、eFinancialCareers HK/SG/UK/US（公开 JSON API，每板 8 请求、间隔 2s），去重库 `data/boards_jobs.json`，过滤日志 `daily/boards_filtered.log`，写入 new_<date>.md 的 "Boards: JobsDB / JobStreet / eFC" 节。
  3. LinkedIn 48h：专用已登录 Chrome（CDP 端口 9223），只读、慢速。`scan.py`（搜索页卡片）→ `enrich.py`（仅对初筛通过的打开详情页，查经验年限/是否关闭）→ `report.py`（清洗、去重 vs Simplify、写 `linkedin_<date>.md`）。参考副本见 `cloud/linkedin-legacy/`，原始任务说明见 `cloud/job-search/linkedin/CODEX_LINKEDIN_TASK.md`。遇到验证码/"异常活动"立刻停止并写明。
  4. Handshake（Ling 的 GT 账号，已登录、只读），同样过滤，写 new_<date>.md 的 "Handshake" 节。
  5. `quant-radar/drop/push_daily.ps1`：把最近 7 天的 `new_*.md`、`linkedin_*.md` 和 `LAST_RUN.txt` git push 到本仓库 `main`。
- Windows 不能扫到的：Millennium / Citadel / Two Sigma / DE Shaw / Balyasny（由云端网页搜索补）；内地 Moka/飞书招聘页加密，未破解，内地量化只给链接。
- Windows 端脚本完整副本：目标放在本仓库 `windows/`（待 Windows 会话导出；见第 9 节 TODO）。

### 3.2 云端每日任务（Claude 计划任务"每日岗位搜集"，`CRON_TZ=America/New_York 0 1 * * *`）
工作目录是 Claude 项目共享文件夹 `/mnt/project-files/`，本仓库 `cloud/` 就是它的镜像：

```
/mnt/project-files/                 == cloud/
  ats_boards.json, ats_boards_v2.json   # Greenhouse/Lever/Ashby 直连公司表
  workday_boards.json                   # Workday cxs 直连表（限流，3s/请求，429 重试）
  agencies.txt                          # 猎头/中介黑名单
  linkedin_<date>.md, new_<date>.md     # 从本仓库拷来的 Windows 结果
  job-search/
    scripts/fetch_jobs.py               # 主脚本
    scripts/merge_external.py           # 合并 Windows 结果
    jobs.csv                            # 岗位库（缓存，含 first_seen/status）
    simplify_applied.csv                # Ling 的 Simplify 投递导出（去重真源）
    companies.json, .rotation.json      # 网页搜索轮换名单 + 进度
    .radar_firms.json                   # quant-radar 已覆盖公司（轮换时跳过）
    manual_watch.md                     # 每天必须网页搜索的公司
    filtered_log.csv                    # 过滤日志（不入库，运行生成）
    daily/今日新增_<date>.md, 今日新增_<date>_合并.md, email_<date>.txt
```
在别的环境复刻：在仓库根执行 `python3 -X utf8 cloud/job-search/scripts/fetch_jobs.py scan`；Python 3.11+，只用标准库。配置与数据路径相对 `cloud/`，不需要符号链接。

## 4. 每日步骤（云端，按顺序）

0. 记录开始时间 `date -u +%FT%TZ`。
1. **拉 Windows 结果**：`git clone/pull https://github.com/LQ-09/job-radar-drop.git /tmp/radar_drop/repo`，把当天 `new_<date>.md`、`linkedin_<date>.md` 拷到 `/mnt/project-files/`（缺才拷）。两处都没有 → 报告 "今天 Windows 文件没到" 并附 `LAST_RUN.txt` 内容，文件到了之后补发（catch-up 行进下一天邮件，不重复）。
2. `python3 job-search/scripts/fetch_jobs.py scan`（10–20 分钟，后台跑，等结束）。来源：SimplifyJobs Summer2027-Internships 与 New-Grad-Positions 的 listings.json、NUFT 2027QuantInternships、vanshb03 实习/new grad、speedyapply、quant-radar 公开 jobs.json、ATS 直连、Workday 直连。**scan 结束时会覆盖 jobs.csv，所以 scan 运行期间不能 `add`**（可先做网页搜索、记下结果）。
3. **网页搜索**（不能跳过）：
   - `fetch_jobs.py next-batch --n 80` 取今天轮到的 80 家公司，搜 2027 intern / off-cycle / graduate / new grad（QR、QT、trader、commodity、strats）。
   - `manual_watch.md` 里的公司每天全搜一遍；另外搜新加坡、香港、内地量化校招。
   - 找到的用 `fetch_jobs.py add --company X --title Y --location Z --url U [--region R] [--type intern|fulltime] [--posted D]` 加入。PhD only 的不加。
   - scan 完整退出后再 add；运行 `report`、`merge_external.py`、`finalize_daily.py` 做最终 Simplify 与历史发送去重。不要重复完整 scan。
4. **正文核对**：对今天要列出的每个岗位打开官方链接，查学历/资格。不符合（PhD only、只招本科 rising junior 等）→ `fetch_jobs.py status <链接或id前缀> skip --note "原因(正文核对)"`。打不开的写"正文未核对"。
5. `fetch_jobs.py report` → `daily/今日新增_<date>.md`（按地区的完整清单 + 末尾「扫描日志」）。
6. `python3 job-search/scripts/merge_external.py --date <date>` → `daily/今日新增_<date>_合并.md`（LinkedIn 48h、radar、Boards、Handshake 节；与 scan 结果同公司同岗位只列一次；每条去重 vs Simplify，丢弃都有原因）。
7. **邮件**（见第 5 节）。
8. 在 Claude 项目聊天发中文摘要：新增数量、全部新增岗位（按地区、带链接）、排除了多少已投、哪些正文已核对、Workday 429 读不全的站点、记录结束时间与耗时（看不到 token 就写"本会话看不到 token 用量，未估算"）。
9. 跑 `cloud/sync_from_project.sh` 并 push，保持本仓库副本最新（见第 8 节）。

周末照常运行。

## 5. 每日报告和邮件格式

**中文清单**（`今日新增_<date>.md`）：全部当天新增岗位，按 美国/英国/新加坡/香港/内地 分组，每行公司、岗位、地点、链接；不是精选；带「昨日补列」；末尾「扫描日志」：抓取总数、列出数、每个被过滤岗位及原因（大类只给数量）。"下架" 只代表来源列表这次没有，未核实。

**邮件**（Ling 2026-11-22，给机器人 grokbot 读）：
- 收件人 `qiling3456@gmail.com`；标题 `[Daily Jobs] YYYY-MM-DD`。
- 正文只有纯文本 CSV，表头：
  `company,title,location,region,type,job_id,official_apply_url,source,posted_date,deadline`
  - region ∈ HK/US/UK/EU/SG/CN；type ∈ internship/full-time。
  - official_apply_url 只能是雇主官网或官方 ATS（Workday/Greenhouse/Lever/Ashby…），否则留空；不放 LinkedIn/第三方。
- 只列当天新增，不重复；无附件、无说明。没有新岗位就正文写 `No new jobs`。
- 同时存 `daily/email_<date>.txt`（补发用 `email_<date>_catchup.txt`）。发送工具：Gmail 连接器（Claude 中由项目协调会话发送）。

## 6. 失败处理

| 现象 | 处理 |
|---|---|
| 当天 Windows 文件没到 | 看 `LAST_RUN.txt`；报告里明说；到了补发。常见原因：电脑离线、有人关掉控制台窗口（现已隐藏运行）、Windows 会话失效。 |
| scan 期间 add 丢失 | 只在 scan 结束后 add（11/23 丢过 17 条）。 |
| Workday 429 | 脚本自动慢速重试；读不全的站点在摘要说明。 |
| LinkedIn 验证码/异常 | 立即停止该源，写明，不重试。 |
| 云端访问不了公司官网 | 用网页搜索找同岗位页面；仍不行写"正文未核对"。 |
| 发现任何故障 | 主动排查并修复，不等 Ling 问（Ling 2026-11-20）。 |

## 7. 不做的事（Ling 的规则）

- 不投递（2026-10-21 起），不建议自动投递，除非 Ling 主动要求。
- 不做 LinkedIn networking（2026-10-23 取消）。
- 不发 CSV 给 Ling 看；不提醒更新 Simplify 导出。
- 不向 Ling 要审批；需要权限前先用中文说明用途。LinkedIn/Handshake 只读、慢速，绝不索要密码。

## 8. 同步规则（必须遵守）

任何流程变化（脚本、过滤规则、来源、时间、邮件格式、机器分工）：
1. 改动当天更新本 `WORKFLOW.md`（顶部"最后更新"日期 + 相关章节）。
2. 云端改动后运行 `cloud/sync_from_project.sh`，commit 并 push；Windows 改动后把脚本复制到 `windows/` 并 push。
3. 数据文件（jobs.csv、simplify_applied.csv、companies.json）随每日运行同步，保证复刻时有最新去重基准。

## 9. 简历（相关但不在每日流程里）

- 上传用文件：Mac `~/Desktop/Intern/2027/{全职,实习}/{QR,QT}/LingQi_Resume.pdf` / `LingQi_Resume_CN.pdf`；2028 版在 `~/Desktop/Intern/2028/{QR,QT}/{全职,实习}/{US,UK,APAC,CN}`。上传名一律 `LingQi_Resume.pdf`，一页。全职版投 new grad，实习版投实习/off-cycle。按地区选联系方式版本（US / UK / APAC=HK+SG / CN）。简历不在本仓库。

## 10. TODO

- [x] 仓库已有 Windows 端镜像与 `windows/README.md`；镜像存在不代表当天原计划任务健康，仍需逐次核对源状态。
