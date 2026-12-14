# 领英 48 小时扫描：每日步骤（Windows / Ling-Desktop）

只读、慢速：只打开搜索页读卡片，不点投递、不发消息。单路运行（不并行，避免账号风险）。

## 一次性准备（已完成）
- 扫描专用 Chrome 配置：`%LOCALAPPDATA%\linkedin-scan-profile`，Ling 已在里面登录领英。
- Python 环境：`%LOCALAPPDATA%\linkedin-scan\.venv`（含 playwright）。
- 脚本：本目录 `scan.py`、`report.py`（运行副本在 `%LOCALAPPDATA%\linkedin-scan\`）。

## 每天运行（PowerShell）
```powershell
$s="$env:LOCALAPPDATA\linkedin-scan"
# 1. 打开扫描专用 Chrome（已开着就跳过）
Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList "--user-data-dir=$env:LOCALAPPDATA\linkedin-scan-profile","--remote-debugging-port=9223"
# 2. 扫描（约 15–25 分钟；退出码 2=未登录，3=第一页 0 条，4=地区筛选失效 → 停下检查，不要重跑）
& "$s\.venv\Scripts\python" -u "$s\scan.py" "$s\out" *> "$s\log.txt"
$w="C:\Users\Administrator\claude-transition\job-search\windows"; $raw="$s\out\linkedin_$(Get-Date -f yyyy-MM-dd).csv"
# 3. 逐条慢速打开岗位详情页（只读，跳过猎头），缓存到 $s\desc；退出码 2=未登录，3=详情页读不到 → 停下检查
& "$s\.venv\Scripts\python" -u "$w\enrich.py" $raw "$s\desc" "$w\agencies.txt" *> "$s\enrich_log.txt"
# 4. 过滤 + 去重 + 生成报告（先从项目库取最新 job-search/simplify_applied.csv）
& "$s\.venv\Scripts\python" "$w\report.py" $raw <simplify_applied.csv 路径> "$s\log.txt" $w "$w\agencies.txt" "$s\desc"
```

## 输出（供日报合并）
- `job-search/windows/linkedin_YYYY-MM-DD.csv`：region, company, title, location, posted, url
- `job-search/windows/linkedin_YYYY-MM-DD.md`：按地区分组带链接的名单 + 扫描日志

## 范围
- 地区（geoId）：美国 103644278、新加坡 102454443、香港 103291313、中国 102890883、英国 101165590
- 10 组关键词：QR/QT 实习与校招、trader/trading、大宗商品交易、strats、卖方量化
- 过滤（顺序）：风控、PhD、AVP/Assistant Vice President/VP/Vice President/Director/Managing Director/Head of/Principal；不单独排除 Senior、Manager、Lead；Quantum/UX/营销等误匹配；
  猎头/中介/招聘平台（`agencies.txt` 名单 + 公司名含 recruit/staffing/executive search 等，发现新的就往名单里加）；
  详情页显示已关闭或没有申请按钮；Reposted（只留 48 小时内首次发布）；
  非实习/校招岗位描述里硬性要求 ≥2 年经验（写 preferred/a plus 的不算）；已在 Simplify 投递
- 每条被过滤的原因都写进 md 末尾的扫描日志；年限过滤附原句，方便抽查

## 注意
- `scan.py`、`enrich.py` 的整页导航和读取最多尝试 3 次，失败间隔 5、10 秒；重试耗尽退出码 5，扫描保留已读取结果。登录跳转立即退出，不重试。
- `report.py ... --keep-repost` 生成 `linkedin_full_日期.md/.csv` 和 `../linkedin/linkedin_full_日期.md`，保留 Reposted，不读取或更新 `linkedin_pushed.txt`，其余过滤仍生效。默认日报行为不变。
- 部署运行副本时同时复制 `linkedin_common.py`，两个浏览器脚本共用其中的重试与职级规则。
- 领英页面改版会让读取失效：脚本在第一页 0 条或地区结果全重复时自动中止，此时先手动看一页再改选择器（当前用 `[componentkey^="job-card-component-ref-"]`）。
- 登录失效（退出码 2）：请 Ling 在扫描专用 Chrome 里重新登录，不索要密码。
