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
# 3. 去重 + 生成报告（先从项目库取最新 job-search/simplify_applied.csv）
& "$s\.venv\Scripts\python" "$s\report.py" "$s\out\linkedin_$(Get-Date -f yyyy-MM-dd).csv" <simplify_applied.csv 路径> "$s\log.txt" "C:\Users\Administrator\claude-transition\job-search\windows"
```

## 输出（供日报合并）
- `job-search/windows/linkedin_YYYY-MM-DD.csv`：region, company, title, location, posted, url
- `job-search/windows/linkedin_YYYY-MM-DD.md`：按地区分组带链接的名单 + 扫描日志

## 范围
- 地区（geoId）：美国 103644278、新加坡 102454443、香港 103291313、中国 102890883、英国 101165590
- 10 组关键词：QR/QT 实习与校招、trader/trading、大宗商品交易、strats、卖方量化
- 过滤：风控、PhD、senior/VP/director/lead 等；Quantum/UX/营销等误匹配；已在 Simplify 投递

## 注意
- 领英页面改版会让读取失效：脚本在第一页 0 条或地区结果全重复时自动中止，此时先手动看一页再改选择器（当前用 `[componentkey^="job-card-component-ref-"]`）。
- 登录失效（退出码 2）：请 Ling 在扫描专用 Chrome 里重新登录，不索要密码。
