# Codex 任务：领英过去 48 小时新岗位（只读）

用 Ling 已登录领英的 Chrome。只看，不发消息、不投递、不点 Connect/Easy Apply、不改任何设置。慢速：每次翻页/打开之间停几秒，总共不超过约 40 个页面。

## 搜索
网址模板（f_TPR=r172800 = 过去 48 小时）：
https://www.linkedin.com/jobs/search/?keywords=<关键词>&location=<地区>&f_TPR=r172800

关键词：quantitative researcher, quant trader, quantitative trader, trader intern, quant intern, commodity trader, quant strategist
地区：United States, United Kingdom, Singapore, Hong Kong SAR, China
每个组合看第 1 页即可（结果多再看第 2 页）。

## 保留
实习（含 off-cycle）、new grad / entry / junior / campus / analyst 级别的：量化研究、量化交易、交易、商品交易、卖方 quant strats。

## 排除
- 任何 risk 岗（risk analyst、risk management、quant risk 等）
- 只招 PhD 的岗位
- 资深岗：VP、Director、Senior、Lead、Principal、Head（实习除外）
- repost（重新发布的旧岗位）、猎头/招聘中介发的岗位、要求 2 年以上工作经验的、已关闭不再接收申请的
- 不要因签证/sponsorship 字样排除

## 去重
同一个 job id 只记一次。若能读到 ~/Documents/Codex/linkedin-scan-prototype/seen.txt，跳过里面已有的链接，并把新链接追加进去。

## 输出
写到 ~/Documents/Codex/linkedin-scan-prototype/linkedin_<YYYY-MM-DD>.md，一个岗位一行，格式：公司 | 岗位 | 地点 | 地区(US/UK/SG/HK/CN) | 链接（去掉 tracking 参数）。末尾写一行：看了多少页、原始多少条、保留多少条、有没有遇到验证码/限制。
遇到验证码或"异常活动"提示就立即停止，并在文件里写明。
