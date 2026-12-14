"""Post-process a LinkedIn scan: clean, dedupe vs simplify_applied.csv, write final CSV + Markdown report.
usage: report.py <raw_scan.csv> <simplify_applied.csv> <log.txt> <out_dir>"""
import csv, re, sys, pathlib, datetime
from linkedin_common import SENIORITY
import argparse
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("raw")
parser.add_argument("applied")
parser.add_argument("log")
parser.add_argument("out")
parser.add_argument("agencies", nargs="?")
parser.add_argument("desc", nargs="?")
parser.add_argument("--keep-repost", action="store_true")
args = parser.parse_args()
raw, applied, log, out = args.raw, args.applied, args.log, args.out
prefix = "linkedin_full" if args.keep_repost else "linkedin"
out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
day = (re.search(r"\d{4}-\d{2}-\d{2}", pathlib.Path(raw).name) or [datetime.date.today().isoformat()])[0]

BAD = [("误匹配: Quantum", r"quantum"), ("误匹配: UX 研究", r"\bUX\b"),
       ("误匹配: 商业/战略/营销", r"business strategy|strategy intelligence|strategy development|marketing"),
       ("可疑/非正规交易岗", r"remote - stock|sales and social|nights & weekends"),
       ("风控岗", r"\brisk\b"), ("高级职级（AVP/VP/Director/Head of/Principal）", SENIORITY)]
KEEP = re.compile(r"quant|trad(er|ing)|strat(s|egist)?\b|commodit|derivativ|systematic|market maker", re.I)

def norm(s): return re.sub(r"[^a-z0-9]+", " ", re.sub(r"\(.*?\)", " ", (s or "").lower())).strip()
def comp(s): return re.sub(r"\b(group|inc|llc|ltd|limited|plc|co|the|holdings|international|securities|capital)\b", "", norm(s)).strip()

with open(applied, encoding="utf-8-sig") as fh:
    appl = [(comp(r["Company Name"]), norm(r["Job Title"])) for r in csv.DictReader(fh)]
def applied_match(r):
    c, t = comp(r["company"]), norm(r["title"])
    for ac, at in appl:
        if c and ac and (c == ac or c.startswith(ac) or ac.startswith(c)) and (t == at or (len(t) > 12 and (t in at or at in t))):
            return True
    return False

HERE = pathlib.Path(__file__).parent
AG_FILE = pathlib.Path(args.agencies) if args.agencies else HERE / "agencies.txt"
DESC = pathlib.Path(args.desc) if args.desc else HERE / "desc"
AGENCIES = [a.strip().lower() for a in AG_FILE.read_text(encoding="utf-8").splitlines() if a.strip()]
AGENCY_RE = re.compile(r"recruit|staffing|headhunt|talent (partners|solutions)|search partners|executive search|resourcing", re.I)
def is_agency(r):
    c = r["company"].lower()
    return any(a in c for a in AGENCIES) or bool(AGENCY_RE.search(c))

NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "ten": 10}
YOE_RE = re.compile(r"(?<![\d.])(\d{1,2}|one|two|three|four|five|six|seven|eight|ten)\s*\+?\s*(?:(?:-|–|to)\s*(?:\d{1,2}|one|two|three|four|five|six|seven|eight|ten)\s*\+?\s*)?(?:years?|yrs?)\b[^.\n]{0,80}?experience"
                    r"|(?:minimum|at least|min\.?)\s+(?:of\s+)?(\d{1,2}|one|two|three|four|five)\s*\+?\s*(?:years?|yrs?)", re.I)
SOFT = re.compile(r"prefer|nice to have|a plus|desirable|ideally|bonus", re.I)
def yoe_required(r):
    """Return (min_years, sentence) if the description mandates >=2 years, else None."""
    if re.search(r"intern|graduate|campus|new grad|summer analyst|co-?op|placement", r["title"], re.I):
        return None
    fp = DESC / f"{r['id']}.txt"
    if not fp.exists(): return None
    t = fp.read_text(encoding="utf-8"); i = t.find("About the job"); t = t[i:] if i >= 0 else t
    for end in ("Set alert for similar jobs", "About the company", "People also viewed", "More jobs", "Show more"):
        j = t.find(end, 200)
        if j > 0: t = t[:j]
    for sent in re.split(r"(?<=[.;\n])", t):
        if SOFT.search(sent): continue
        for m in YOE_RE.finditer(sent):
            v = (m.group(1) or m.group(2)).lower(); n = NUM.get(v) or int(v)
            if 2 <= n <= 20: return n, sent.strip()[:160]
    return None

def page_status(r):
    """From the job's own header (text before 'About the job'): closed / reposted / None."""
    fp = DESC / f"{r['id']}.txt"
    if not fp.exists(): return None
    t = fp.read_text(encoding="utf-8"); i = t.find("About the job"); head = t[:i] if i >= 0 else t[:3000]
    if re.search(r"No longer accepting applications|This job is no longer available|job has expired", head, re.I): return "岗位已关闭"
    if not re.search(r"^\s*(Easy Apply|Apply|Apply on company website)\s*$", head, re.M): return "无申请按钮"
    if not args.keep_repost and re.search(r"\bReposted\b", head, re.I): return "Reposted（非新发布）"
    return None

PUSHED = out / "linkedin_pushed.txt"
pushed = set(PUSHED.read_text(encoding="utf-8").split()) if not args.keep_repost and PUSHED.exists() else set()
with open(raw, encoding="utf-8-sig") as fh:
    rows = list(csv.DictReader(fh))
yoe_note = {}
seen, final, dropped = set(), [], []
for r in rows:
    if r["id"] in seen: dropped.append((r, "重复条目")); continue
    if r["id"] in pushed: seen.add(r["id"]); dropped.append((r, "之前已推送过")); continue
    seen.add(r["id"])
    reason = next((n for n, p in BAD if re.search(p, r["title"], re.I)), None)
    if not reason and not KEEP.search(r["title"]): reason = "标题不含目标关键词"
    if not reason and is_agency(r): reason = "猎头/中介发布"
    if not reason: reason = page_status(r)
    if not reason:
        y = yoe_required(r)
        if y: reason = f"要求 {y[0]} 年以上经验"; yoe_note[r["id"]] = y[1]
    if not reason and applied_match(r): reason = "已在 Simplify 投递"
    (dropped.append((r, reason)) if reason else final.append(r))

if not args.keep_repost:
    with open(PUSHED, "a", encoding="utf-8") as fh: fh.writelines(r["id"] + "\n" for r in final)
cards = sum(int(m.group(1)) for m in re.finditer(r": (\d+) cards", pathlib.Path(log).read_text(encoding="utf-8", errors="ignore")))
fields = ["region", "company", "title", "location", "posted", "url"]
with open(out / f"{prefix}_{day}.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore"); w.writeheader()
    w.writerows(sorted(final, key=lambda r: (r["region"], r["company"])))

scope = "全量职位（含 Reposted）" if args.keep_repost else "48 小时新职位"
md = [f"# 领英 {scope} {day}", "", f"共 {len(final)} 条（已去重 Simplify 投递记录）", ""]
for reg in ["United States", "United Kingdom", "Singapore", "Hong Kong", "China"]:
    g = sorted([r for r in final if r["region"] == reg], key=lambda r: r["company"])
    md += [f"## {reg}（{len(g)}）", ""] + [f"- [{r['title']}]({r['url']}) · {r['company']} · {r['location']} · {r['posted']}" for r in g] + [""]
md += ["## 扫描日志", "", f"- 页面读到的卡片总数（含跨搜索重复）：{cards}",
       f"- 脚本初筛后保留：{len(rows)}（风控/PhD/高级职位、不相关标题在脚本内按标题直接过滤，仅计数）",
       f"- 最终列出：{len(final)}", ""]
from collections import Counter
cnt = Counter("要求 2 年以上经验" if x.startswith("要求 ") else x for _, x in dropped)
for reason, n in cnt.most_common():
    md.append(f"- {reason}：{n}")
    if reason in ("已在 Simplify 投递", "可疑/非正规交易岗", "风控岗", "猎头/中介发布"):
        md += [f"  - {r['title']} · {r['company']}" for r, x in dropped if x == reason]
    if reason == "要求 2 年以上经验":
        md += [f"  - {r['title']} · {r['company']}（{x}：“{yoe_note[r['id']]}”）" for r, x in dropped if x.startswith("要求 ")]
nodesc = sum(1 for r in final if not (DESC / f"{r['id']}.txt").exists())
md.append(f"- 未能读取详情、未检查年限：{nodesc}")
RC = {"United States": "US", "United Kingdom": "UK", "Singapore": "SG", "Hong Kong": "HK", "China": "CN"}
lk = out.parent / "linkedin"; lk.mkdir(exist_ok=True)
(lk / f"{prefix}_{day}.md").write_text("\n".join([f"# LinkedIn {scope} — {day} ({len(final)})", ""] + [
    f"{r['company']} | {r['title']} | {r['location']} | {RC.get(r['region'], r['region'])} | {r['url']}" for r in final]) + "\n", encoding="utf-8")
(out / f"{prefix}_{day}.md").write_text("\n".join(md), encoding="utf-8")
print(len(rows), len(final), dict(cnt))
