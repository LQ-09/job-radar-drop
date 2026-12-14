"""Post-process a LinkedIn scan: clean, dedupe vs simplify_applied.csv, write final CSV + Markdown report.
usage: report.py <raw_scan.csv> <simplify_applied.csv> <log.txt> <out_dir>"""
import csv, re, sys, pathlib, datetime
raw, applied, log, out = sys.argv[1:5]
out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
day = datetime.date.today().isoformat()

BAD = [("误匹配: Quantum", r"quantum"), ("误匹配: UX 研究", r"\bUX\b"),
       ("误匹配: 商业/战略/营销", r"business strategy|strategy intelligence|strategy development|marketing"),
       ("可疑/非正规交易岗", r"remote - stock|sales and social|nights & weekends"),
       ("风控岗", r"\brisk\b")]
KEEP = re.compile(r"quant|trad(er|ing)|strat(s|egist)?\b|commodit|derivativ|systematic|market maker", re.I)

def norm(s): return re.sub(r"[^a-z0-9]+", " ", re.sub(r"\(.*?\)", " ", (s or "").lower())).strip()
def comp(s): return re.sub(r"\b(group|inc|llc|ltd|limited|plc|co|the|holdings|international|securities|capital)\b", "", norm(s)).strip()

appl = [(comp(r["Company Name"]), norm(r["Job Title"])) for r in csv.DictReader(open(applied, encoding="utf-8-sig"))]
def applied_match(r):
    c, t = comp(r["company"]), norm(r["title"])
    for ac, at in appl:
        if c and ac and (c == ac or c.startswith(ac) or ac.startswith(c)) and (t == at or (len(t) > 12 and (t in at or at in t))):
            return True
    return False

rows = list(csv.DictReader(open(raw, encoding="utf-8-sig")))
seen, final, dropped = set(), [], []
for r in rows:
    if r["id"] in seen: dropped.append((r, "重复条目")); continue
    seen.add(r["id"])
    reason = next((n for n, p in BAD if re.search(p, r["title"], re.I)), None)
    if not reason and not KEEP.search(r["title"]): reason = "标题不含目标关键词"
    if not reason and applied_match(r): reason = "已在 Simplify 投递"
    (dropped.append((r, reason)) if reason else final.append(r))

cards = sum(int(m.group(1)) for m in re.finditer(r": (\d+) cards", open(log, encoding="utf-8", errors="ignore").read()))
fields = ["region", "company", "title", "location", "posted", "url"]
with open(out / f"linkedin_{day}.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore"); w.writeheader()
    w.writerows(sorted(final, key=lambda r: (r["region"], r["company"])))

md = [f"# 领英 48 小时新职位 {day}", "", f"共 {len(final)} 条（已去重 Simplify 投递记录）", ""]
for reg in ["United States", "United Kingdom", "Singapore", "Hong Kong", "China"]:
    g = sorted([r for r in final if r["region"] == reg], key=lambda r: r["company"])
    md += [f"## {reg}（{len(g)}）", ""] + [f"- [{r['title']}]({r['url']}) · {r['company']} · {r['location']} · {r['posted']}" for r in g] + [""]
md += ["## 扫描日志", "", f"- 页面读到的卡片总数（含跨搜索重复）：{cards}",
       f"- 脚本初筛后保留：{len(rows)}（风控/PhD/高级职位、不相关标题在脚本内按标题直接过滤，仅计数）",
       f"- 最终列出：{len(final)}", ""]
from collections import Counter
cnt = Counter(x for _, x in dropped)
for reason, n in cnt.most_common():
    md.append(f"- {reason}：{n}")
    if reason in ("已在 Simplify 投递", "可疑/非正规交易岗", "风控岗"):
        md += [f"  - {r['title']} · {r['company']}" for r, x in dropped if x == reason]
(out / f"linkedin_{day}.md").write_text("\n".join(md), encoding="utf-8")
print(len(rows), len(final), dict(cnt))
