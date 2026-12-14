# 岗位搜集与投递

- `jobs.csv`：总追踪表（每个岗位一行，状态列：new / interested / applied / skip / oa / interview / rejected / offer / closed）。
- `daily/YYYY-MM-DD.md`：当天新增岗位，按地区（US / UK / SG / HK / CN）分组。
- `scripts/fetch_jobs.py`：抓取与合并脚本。

## 每日流程（每天早上自动运行）
1. `python3 scripts/fetch_jobs.py scan`：抓取 SimplifyJobs 实习和 New Grad 列表、NUFT 量化实习列表，按岗位和地区过滤，合并进 `jobs.csv`，生成当日报告。
2. 用网页搜索补充 Simplify 覆盖不到的地方（新加坡、香港、中国大陆、卖方 strats、大宗商品贸易商），用 `add` 加入追踪表。
3. 在帖子里发一段当日摘要（新增数量和精选岗位）。

## 过滤规则
- 岗位：quant research / quant trading / trader / commodity trading / strats / structuring / derivatives / global markets 项目；排除开发、工程、运营、风控建模、senior / VP 等。
- 地区：美国、英国、新加坡、香港、中国大陆。
- Ling：2027 年夏季或 12 月毕业；美国需要 sponsorship（有 CPT / STEM OPT），英国和新加坡需要工签。不因 sponsorship 筛岗位，照常投递；只有要求美国公民的岗位标为 skip。`no-sponsor` 只作标注。
- 备注列：`adv-degree` 表示要求硕士及以上，`PhD` 表示 PhD 岗位。

## 常用命令
```
python3 scripts/fetch_jobs.py status s-a4c430da applied --note "via Simplify"
python3 scripts/fetch_jobs.py add --company X --title Y --location Singapore --url https://...
```
