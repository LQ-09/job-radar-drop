#!/usr/bin/env python3
"""Daily job scan for Ling: quant research / quant trading / commodity trading /
trading / sell-side strats, intern + entry-level, in US / UK / SG / HK / China.

Sources (structured, fetched from raw.githubusercontent.com):
  - SimplifyJobs/Summer2027-Internships  (listings.json)
  - SimplifyJobs/New-Grad-Positions      (listings.json)
  - northwesternfintech/2027QuantInternships (README tables)
Roles found by web search (Asia / China / banks) are added with `add`.

Usage:
  python3 fetch_jobs.py scan            # fetch, merge into jobs.csv, write daily/<date>.md
  python3 fetch_jobs.py add  --company X --title Y --location Z --url U [--region R] [--source web]
  python3 fetch_jobs.py status <id-prefix|url> <new|interested|applied|skip|oa|interview|rejected|offer|closed> [--note ...]
"""
import time, argparse, csv, datetime as dt, hashlib, json, os, re, sys, urllib.request, urllib.error
from zoneinfo import ZoneInfo
from urllib.parse import urlparse, parse_qs, urlencode

def local_day():
    return dt.datetime.now(ZoneInfo("Asia/Shanghai")).date()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ROOT = os.path.dirname(ROOT)
CSV_PATH = os.path.join(ROOT, "jobs.csv")
DAILY_DIR = os.path.join(ROOT, "daily")
FIELDS = ["id", "region", "company", "title", "type", "locations", "url", "source",
          "date_posted", "first_seen", "active", "flags", "status", "applied_date", "notes"]
# Ling: graduates Summer/Dec 2027; needs US sponsorship (CPT / STEM OPT), needs UK & SG work visa.
README = {"simplify_intern": "https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/dev/README.md",
          "simplify_newgrad": "https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/dev/README.md"}

SOURCES = {
    "simplify_intern": "https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/dev/.github/scripts/listings.json",
    "simplify_newgrad": "https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/dev/.github/scripts/listings.json",
    "nuft": "https://raw.githubusercontent.com/northwesternfintech/2027QuantInternships/main/README.md",
    "vansh_intern": "https://raw.githubusercontent.com/vanshb03/Summer2027-Internships/dev/README.md",
    "vansh_newgrad": "https://raw.githubusercontent.com/vanshb03/New-Grad-2027/dev/README.md",
    "speedyapply": "https://raw.githubusercontent.com/speedyapply/2027-SWE-College-Jobs/main/README.md",
    # quant-radar sweeps ~800 firms' ATS boards every 4h
    "quantradar": "https://raw.githubusercontent.com/mrzero0000boiii/quant-radar/main/data/jobs.json",
}

STRONG = re.compile(r"quant\w*\s+(research|researcher|trad|strat|analyst|investment)|\btrader\b|trading|"
                    r"commodit|\bstrats?\b|strategist|algorithm\w* develop|sales\s*(and|&)\s*trading|"
                    r"global markets|\bmarkets\b.*(analyst|programme|program|intern)|structur|derivativ|"
                    r"systematic|量化|交易|策略研究|商品", re.I)
HARD_EXCLUDE = re.compile(r"\bsenior\b|\bsr\.?\b|vice president|\bvp\b|director|\bmanager\b|principal|"
                          r"\blead\b|\bhead\b|sports|operations|\bops\b|actuar|audit|compliance|accounting|"
                          r"\btax\b|legal|recruit|\bhr\b|fpga|hardware|infrastructure|support|"
                          r"software|develop|engineer|quantum|insurance|valuation|data analyst|cricket|\bdevops\b|\bsre\b|data engineer|markets engineering|credit risk|"
                          r"risk model|technology|\bit\b", re.I)

US_STATE = re.compile(r",\s*(A[LKZR]|C[AOT]|D[EC]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|"
                      r"O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY])\b")
US_WORDS = re.compile(r"\b(NYC|SF|United States|USA|US|Remote in USA|New York|Chicago|Texas|Florida|"
                      r"Georgia|Virginia|Colorado|Carolina|Alabama|California|Illinois|Massachusetts|"
                      r"Connecticut|New Jersey|Pennsylvania)\b", re.I)
REGIONS = [
    ("SG", re.compile(r"singapore", re.I)),
    ("HK", re.compile(r"hong kong", re.I)),
    ("CN", re.compile(r"china|shanghai|beijing|shenzhen|hangzhou|guangzhou|上海|北京|深圳|杭州", re.I)),
    ("UK", re.compile(r"\buk\b|united kingdom|london|england|scotland|glasgow|edinburgh|leeds|manchester", re.I)),
]


def region_of(locs):
    tags = []
    for loc in locs:
        for tag, rx in REGIONS:
            if rx.search(loc) and tag not in tags:
                tags.append(tag)
        if (US_STATE.search(loc) or US_WORDS.search(loc)) and "US" not in tags and not re.search(r"canada", loc, re.I):
            tags.append("US")
    order = ["US", "UK", "SG", "HK", "CN"]
    return "/".join(sorted(tags, key=order.index))


DROPPED = []  # (source, company, title, location, reason) filtered out during the current scan


def drop(source, company, title, loc, reason):
    DROPPED.append((source, company, title, loc, reason))


S2028 = re.compile(r"\b2028\b|summer\s*'?28\b", re.I)


def title_reason(title):
    """Why role_ok() rejects a title ("" if it passes)."""
    if re.search(r'\bavp\b|assistant vice president|\bmd\b|\bsenior\b|\bsr\b|\bmanager\b|\blead\b|\bhead\b|\bprincipal\b|\bvp\b|vice president|director', title, re.I):
        return 'Associate以上或资深岗位'
    if S2028.search(title) and re.search(r'summer|intern|暑期', title, re.I):
        return "2028暑期项目(Ling不要)"
    if phd_only(title):
        return "PhD-only(Ling不考虑)"
    if re.search(r"\brisk\b", title, re.I):
        return "risk类(Ling不考虑)"
    if re.search(r"strategist", title, re.I) and not re.search(r"quant|trading|markets", title, re.I):
        return "Strategist但非量化/交易"
    if role_ok(title):
        return ""
    if HARD_EXCLUDE.search(title):
        return "排除词(工程/运营/senior等)"
    return "标题不属于目标岗位类型"


PHD_ONLY = re.compile(r"\bph\.?d\b|postdoc|doctora", re.I)
PHD_OK = re.compile(r"master|\bms\b|m\.s\.|bachelor|\bbs\b|undergrad|\bug\b|\bm1\b|msc|b\.s\.", re.I)


def phd_only(title):
    """Title says PhD/postdoc and does not also allow master's/bachelor's candidates."""
    return bool(PHD_ONLY.search(title)) and not PHD_OK.search(title)


def role_ok(title):
    if re.search(r'\bavp\b|assistant vice president|\bmd\b', title, re.I):
        return False
    if S2028.search(title) and re.search(r"summer|intern|暑期", title, re.I):  # Ling 2026-12-01: no Summer 2028 roles
        return False
    if phd_only(title):  # Ling: skip roles that are PhD-only
        return False
    if re.search(r"\brisk\b", title, re.I):  # Ling: no risk roles at all
        return False
    if re.search(r"strategist", title, re.I) and not re.search(r"quant|trading|markets", title, re.I):
        return False
    if re.search(r"algorithm\w* developer", title, re.I) and re.search(r"quant|trading", title, re.I):
        return True  # e.g. HRT "Algorithm Developer (Quant Research & Trading)"
    return bool(STRONG.search(title)) and not HARD_EXCLUDE.search(title)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "job-scan"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8")


def canonical_url(url):
    p = urlparse(url)
    if p.hostname in ('www.google.com', 'google.com') and p.path == '/url':
        url = parse_qs(p.query).get('q', parse_qs(p.query).get('url', ['']))[0]
        p = urlparse(url)
    tracking = {'gh_src', 'source', 'src', 'utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term', 'trackingId', 'iis', 'mode', 'ats'}
    query = {k: v for k, v in sorted(parse_qs(p.query).items()) if k not in tracking}
    fragment = p.fragment if ('/job/' in p.fragment or '/careers/' in p.fragment or 'position' in p.fragment) else ''
    return p._replace(query=urlencode(query, doseq=True), fragment=fragment).geturl().rstrip('/')


def mk_id(*parts):
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:10]


def readme_flags(md):
    """Simplify README marks roles with 🛂 (no sponsorship) / 🇺🇸 (citizenship) / 🎓 (adv. degree)."""
    flags = {}
    for row in re.findall(r"<tr>(.*?)</tr>", md, re.S):
        m = re.search(r"simplify\.jobs/p/([0-9a-f]{8})", row)
        if not m:
            continue
        f = [lab for mark, lab in (("🛂", "no-sponsor"), ("🇺🇸", "US-citizen"), ("🎓", "adv-degree")) if mark in row]
        if f:
            flags[m.group(1)] = f
    return flags


def from_simplify(raw, kind, flagmap):
    out = []
    for x in json.loads(raw):
        if not x.get("active") or not x.get("is_visible", True):
            continue
        title = x.get("title", "")
        cat = x.get("category") or ""
        if phd_only(title) or re.search(r"\brisk\b", title, re.I) or (not role_ok(title) and not ("Quant" in cat and re.search(r"quant", title, re.I) and not HARD_EXCLUDE.search(title))):
            drop("simplify", x.get("company_name", ""), title, "; ".join(x.get("locations", [])), title_reason(title))
            continue
        reg = region_of(x.get("locations", []))
        if not reg:
            drop("simplify", x.get("company_name", ""), title, "; ".join(x.get("locations", [])), "地区不在US/UK/SG/HK/CN")
            continue
        posted = dt.datetime.fromtimestamp(x.get("date_posted", 0), dt.timezone.utc).date().isoformat()
        flags = list(flagmap.get(x["id"][:8], []))
        if re.search(r"\bph\.?d\b", title, re.I):
            flags.append("PhD")
        out.append({"id": "s-" + x["id"][:8], "flags": " ".join(flags), "region": reg, "company": x.get("company_name", ""),
                    "title": title, "type": kind, "locations": "; ".join(x.get("locations", [])),
                    "url": x.get("url", ""), "source": "simplify", "date_posted": posted})
    return out


def from_nuft(md):
    out = []
    for block in re.split(r"\n## ", md)[1:]:
        firm = block.split("\n", 1)[0].strip()
        m = re.search(r"\*\*Locations\*\*:\s*(.*)", block)
        locs = m.group(1).strip() if m else ""
        for role, links in re.findall(r"^\|(QR|QT|QR Fellowship)\|(.*)\|$", block, re.M):
            for label, url in re.findall(r"\[✅\s*([^\]]*)\]\((http[^)]+)\)", links):
                reg = region_of(re.split(r"[;,]\s*", locs)) or "US"
                title = {"QR": "Quantitative Research Intern", "QT": "Quantitative Trading Intern"}.get(role, role)
                if label.strip():
                    title += f" ({label.strip()})"
                out.append({"id": "n-" + mk_id(url), "region": reg, "company": firm, "title": title,
                            "type": "intern", "locations": locs, "url": url, "source": "nuft",
                            "date_posted": ""})
    return out


def _clean(cell):
    cell = re.sub(r"<br\s*/?>|</br>", "; ", cell, flags=re.I)
    cell = re.sub(r"<summary>.*?</summary>", "", cell, flags=re.S)
    return re.sub(r"<[^>]+>|\*\*", "", cell).strip()


def from_mdtable(md, kind, source):
    """Generic parser for markdown job tables: | Company | Role | Location | Apply | ..."""
    out, last = [], ""
    for line in md.splitlines():
        if not line.startswith("|") or line.startswith("|-") or line.startswith("| Company"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        company = _clean(cells[0])
        company = last if company in ("↳", "") else company
        last = company
        title, locs = _clean(cells[1]), _clean(cells[2])
        m = re.search(r'href="(http[^"]+)"', " ".join(cells[3:]))
        clean_title = re.sub(r"[🛂🇺🇸🎓🔥]", "", title)
        if not m or "🔒" in line:
            continue
        if not role_ok(clean_title):
            drop(source, company, clean_title, locs, title_reason(clean_title))
            continue
        reg = region_of(re.split(r";\s*", locs))
        if not reg:
            drop(source, company, clean_title, locs, "地区不在US/UK/SG/HK/CN")
            continue
        url = re.sub(r"[?&]utm_source=[^&]*|[?&]ref=[^&]*", "", m.group(1))
        flags = " ".join(lab for mark, lab in (("🛂", "no-sponsor"), ("🇺🇸", "US-citizen"), ("🎓", "adv-degree")) if mark in line)
        out.append({"id": source[0] + "-" + mk_id(url), "region": reg, "company": company,
                    "title": re.sub(r"\s*[🛂🇺🇸🎓🔥]", "", title), "type": kind, "locations": locs,
                    "url": url, "source": source, "date_posted": "", "flags": flags})
    return out


def load():
    if not os.path.exists(CSV_PATH):
        return {}
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def save(rows):
    tmp = CSV_PATH + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in sorted(rows.values(), key=lambda r: (r["first_seen"], r["date_posted"]), reverse=True):
            w.writerow({k: r.get(k, "") for k in FIELDS})
    os.replace(tmp, CSV_PATH)


QR_CATS = {"quant-research", "quant-trading", "sales-trading", "strats-risk"}
QR_REGIONS = {"us": "US", "uk": "UK"}
QR_NOISE = re.compile(r"investment banking|private equity|banking,|capital markets|restructuring|CDD|security analyst|"
                      r"product analyst|talent|diversity|issue management|recovery specialist|equity analys|research analyst - |PhD|Postdoc|settlement|custody", re.I)


def from_quantradar(raw):
    out = []
    for x in json.loads(raw)["jobs"].values():
        if x.get("closed_at") or x.get("excluded") or x.get("level") not in ("intern", "entry", "newgrad"):
            continue
        title = x.get("title", "")
        if phd_only(title):
            drop("quantradar", x.get("firm", ""), title, x.get("location", ""), "PhD-only(Ling不考虑)")
            continue
        if QR_NOISE.search(title) or re.search(r"\brisk\b", title, re.I):
            drop("quantradar", x.get("firm", ""), title, x.get("location", ""),
                 title_reason(title) if re.search(r"\brisk\b", title, re.I) else "投行/PE/行政等噪声岗位")
            continue
        if not role_ok(title) and not (x.get("category") in QR_CATS and not HARD_EXCLUDE.search(title) and not phd_only(title)):
            drop("quantradar", x.get("firm", ""), title, x.get("location", ""), title_reason(title))
            continue
        loc = x.get("location", "")
        reg = region_of([loc]) if loc else ""
        if not reg:
            reg = next((QR_REGIONS[r] for r in x.get("regions", []) if r in QR_REGIONS), "")
        if not reg:
            drop("quantradar", x.get("firm", ""), title, loc, "地区不在US/UK/SG/HK/CN")
            continue
        out.append({"id": "q-" + x["id"][:10], "region": reg, "company": x.get("firm", ""), "title": title,
                    "type": "intern" if x["level"] == "intern" else "new grad", "locations": loc,
                    "url": x.get("url", ""), "source": "quantradar", "date_posted": (x.get("first_seen") or "")[:10]})
    return out


ATS_PATHS = [os.path.join(PROJECT_ROOT, n) for n in ('ats_boards.json', 'ats_boards_v2.json')]
ATS_URL = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs",
    "greenhouse_eu": "https://boards-api.greenhouse.io/v1/boards/{}/jobs",
    "greenhouse_anz": "https://boards-api.greenhouse.io/v1/boards/{}/jobs",
    "lever": "https://api.lever.co/v0/postings/{}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}",
    "workable": "https://apply.workable.com/api/v1/widget/accounts/{}",
}


def _ats_jobs(kind, data):
    """Yield (id, title, location, url, date) from one ATS JSON payload."""
    if kind.startswith("greenhouse"):
        for j in data.get("jobs", []):
            yield str(j["id"]), j.get("title", ""), (j.get("location") or {}).get("name", ""), j.get("absolute_url", ""), (j.get("first_published") or "")[:10]
    elif kind == "lever":
        for j in data:
            yield j["id"], j.get("text", ""), (j.get("categories") or {}).get("location", "") or "", j.get("hostedUrl", ""), ""
    elif kind == "ashby":
        for j in data.get("jobs", []):
            yield j["id"], j.get("title", ""), j.get("location", "") or "", j.get("jobUrl", ""), (j.get("publishedAt") or "")[:10]
    elif kind == "workable":
        for j in data.get("jobs", []):
            loc = ", ".join(x for x in (j.get("city"), j.get("state"), j.get("country")) if x)
            yield j.get("shortcode", ""), j.get("title", ""), loc, j.get("url", ""), (j.get("published_on") or "")[:10]


def from_ats(errors):
    """Direct company ATS boards (Simplify-applied firms the list sources don't cover). Same title/region filters."""
    out = []
    cfg = {}
    for path in ATS_PATHS:
        try:
            for k, v in json.load(open(path, encoding='utf-8')).items():
                if k in ATS_URL:
                    cfg.setdefault(k, {}).update(v)
        except Exception as e:
            errors.append(f"{os.path.basename(path)}: {e}")
    for kind, boards in cfg.items():
        if kind not in ATS_URL:
            continue
        for company, slug in boards.items():
            print(f"ats_start={company}", flush=True)
            data = None
            for attempt in range(3):  # 429/502 are transient
                try:
                    data = json.loads(fetch(ATS_URL[kind].format(slug)))
                    break
                except Exception as e:
                    err = e
                    if isinstance(e, urllib.error.HTTPError) and e.code not in (429, 500, 502, 503, 504):
                        break
                    time.sleep(2 * (attempt + 1))
            time.sleep(0.3)
            if data is None:
                errors.append(f"ats {company}: {err}")
                continue
            for jid, title, loc, url, posted in _ats_jobs(kind, data):
                why = title_reason(title)
                if not why and re.search(r"mid[- ]level|experienced|lateral", title, re.I):
                    why = "排除词(工程/运营/senior等)"
                if why:
                    drop("ats", company, title, loc, why)
                    continue
                reg = region_of([loc]) if loc else ""
                if not reg:
                    drop("ats", company, title, loc, "地区不在US/UK/SG/HK/CN")
                    continue
                out.append({"id": "a-" + mk_id(kind, slug, jid), "region": reg, "company": company, "title": title,
                            "type": "intern" if re.search(r"intern", title, re.I) else "new grad", "locations": loc,
                            "url": url, "source": "ats", "date_posted": posted})
    return out


WORKDAY_PATH = os.path.join(PROJECT_ROOT, 'workday_boards.json')
WD_QUERIES = ["intern", "graduate", "quant", "trader"]  # server-side keyword search; keeps requests few (Workday rate-limits hard)


def _wd_post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"User-Agent": "job-scan", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def from_workday(errors):
    """Workday cxs JSON boards from workday_boards.json. Slow on purpose: one request every ~3s, retry on 429."""
    out, seen = [], set()
    try:
        boards = json.load(open(WORKDAY_PATH, encoding='utf-8'))["boards"]
    except Exception as e:
        errors.append(f"workday_boards.json: {e}")
        return out
    from concurrent.futures import ThreadPoolExecutor
    groups = {}
    for b in boards:
        groups.setdefault(b["tenant"], []).append(b)
    with ThreadPoolExecutor(max_workers=6) as pool:
        for rows, failures in pool.map(_tenant_scan, groups.values()):
            out.extend(rows)
            errors.extend(failures)
    return out


def _tenant_scan(boards):
    out, seen, errors = [], set(), []
    for b in boards:
        key = (b["tenant"], b["site"])
        if key in seen:
            continue
        seen.add(key)
        print(f"workday_start={b['firm']} site={b['site']}", flush=True)
        base = f"https://{b['tenant']}.{b['wd']}.myworkdayjobs.com"
        api = f"{base}/wday/cxs/{b['tenant']}/{b['site']}/jobs"
        failed = False
        for q in WD_QUERIES:
            if failed:
                break
            for offset in (0, 20, 40):
                data = None
                for attempt in range(3):
                    try:
                        time.sleep(3 * (attempt + 1))
                        data = _wd_post(api, {"limit": 20, "offset": offset, "searchText": q})
                        break
                    except Exception as e:
                        err = e
                        if "Tunnel connection failed" in str(e) or (isinstance(e, urllib.error.HTTPError) and e.code not in (429, 500, 502, 503, 504)):
                            break
                if data is None:
                    errors.append(f"workday {b['firm']}: {err}")
                    if "Tunnel connection failed" in str(err):  # domain not allowed in the cloud network policy: skip every board
                        errors.append("workday 域名被云环境网络策略拦截(*.myworkdayjobs.com)，本次整体跳过")
                        return out, errors
                    failed = True
                    break
                posts = data.get("jobPostings", [])
                for j in posts:
                    title, loc = j.get("title", ""), j.get("locationsText", "")
                    path = j.get("externalPath", "")
                    why = title_reason(title)
                    if not why and re.search(r"mid[- ]level|experienced|lateral", title, re.I):
                        why = "排除词(工程/运营/senior等)"
                    if why:
                        drop("workday", b["firm"], title, loc, why)
                        continue
                    reg = region_of([loc]) if loc else ""
                    if not reg:
                        drop("workday", b["firm"], title, loc, "地区不在US/UK/SG/HK/CN")
                        continue
                    out.append({"id": "w-" + mk_id(b["tenant"], b["site"], path), "region": reg, "company": b["firm"], "title": title,
                                "type": "intern" if re.search(r"intern", title, re.I) else "new grad", "locations": loc,
                                "url": f"{base}/en-US/{b['site']}{path}", "source": "workday", "date_posted": ""})
                if offset + 20 >= data.get("total", 0) or not posts:
                    break
    return out, errors


def scan(args):
    today = local_day().isoformat()
    rows = {} if args.fresh else load()
    found, errors, warnings, down_sources = [], [], [], set()
    source_health = {}
    for name, url in SOURCES.items():
        print(f"source_start={name}", flush=True)
        source_start = len(found)
        try:
            raw = fetch(url)
            if name == "quantradar":
                found += from_quantradar(raw)
                json.dump(sorted(json.loads(raw)["meta"]["firms"]), open(os.path.join(ROOT, ".radar_firms.json"), "w"))
            elif name == "nuft":
                found += from_nuft(raw)
            elif name.startswith(("vansh", "speedy")):
                found += from_mdtable(raw, "new grad" if "newgrad" in name else "intern", name.split("_")[0])
            else:
                try:
                    flagmap = readme_flags(fetch(README[name]))
                except Exception as e:
                    flagmap = {}
                    errors.append(f"{name} readme: {e}")
                found += from_simplify(raw, "intern" if name.endswith("intern") else "new grad", flagmap)
            source_health[name] = {"status": "ok", "candidates": len(found) - source_start}
        except Exception as e:  # keep going if one source is down
            source_health[name] = {"status": "failed", "error": str(e)}
            if name == "quantradar":
                down_sources.add("quantradar")  # optional third-party feed: don't block closure marking for the rest
                warnings.append(f"quantradar 数据源不可用({e})，本次跳过")
            else:
                errors.append(f"{name}: {e}")
    found += from_ats(errors_ats := [])
    warnings += ["ATS: " + e for e in errors_ats]
    found += from_workday(errors_wd := [])
    warnings += ["Workday: " + e for e in errors_wd[:3]] + ([f"Workday 另有 {len(errors_wd)-3} 个站点失败"] if len(errors_wd) > 3 else [])
    os.makedirs(DAILY_DIR, exist_ok=True)
    with open(os.path.join(DAILY_DIR, f"source_health_{today}.json"), "w", encoding="utf-8") as health_file:
        json.dump({"sources": source_health, "ats_errors": errors_ats, "workday_errors": errors_wd, "warnings": warnings, "errors": errors}, health_file, ensure_ascii=False, indent=2)
    # de-dup same posting listed by several sources
    seen_urls = {r["url"] for r in rows.values()}
    by_key = {}
    for r in rows.values():
        by_key.setdefault(row_key(r), r)
    new, live_ids = [], set()
    for j in found:
        live_ids.add(j["id"])
        old = by_key.get(row_key(j))
        if j["id"] not in rows and old is not None:  # same posting already tracked under another id/url
            old["active"] = "yes"
            live_ids.add(old["id"])
            drop(j["source"], j["company"], j["title"], j["locations"], "重复(库里已有同公司同岗位同地点)")
            continue
        if j["id"] in rows:
            rows[j["id"]]["active"] = "yes"
            continue
        if j["url"] in seen_urls:
            drop(j["source"], j["company"], j["title"], j["locations"], "重复(同链接已被其他来源收录)")
            continue
        seen_urls.add(j["url"])
        j.setdefault("flags", "PhD" if "PhD" in j["title"] else "")
        # Ling applies regardless of sponsorship; only citizenship-required roles are skipped
        st = "skip" if "US-citizen" in j["flags"] else "new"
        j.update(first_seen=today, active="yes", status=st, applied_date="", notes="")
        rows[j["id"]] = j
        new.append(j)
    if not errors:  # only mark closures when every source answered
        for r in rows.values():
            if r["source"] in ("simplify", "nuft", "vansh", "speedyapply", "quantradar") and r["source"] not in down_sources and r["id"] not in live_ids:
                if r["active"] == "yes":
                    drop(r["source"], r["company"], r["title"], r["locations"], "来源列表本次没有它，标记为下架(active→no)")
                r["active"] = "no"
    applied = load_applied()
    for r in rows.values():
        if r["status"] == "new" and applied_match(r, applied):
            r["status"], r["notes"] = "applied", (r["notes"] + " Simplify已投").strip()
            if r["first_seen"] == today:
                drop(r["source"], r["company"], r["title"], r["locations"], "已在Simplify投过")
    save(rows)
    log_drops(today)
    write_report(today, [r for r in rows.values() if r["first_seen"] == today], rows, errors)
    print(f"new={len(new)} total={len(rows)} errors={errors} warnings={warnings}")


LOG_PATH = os.path.join(ROOT, "filtered_log.csv")


def log_drops(today):
    """Append newly filtered postings (not logged before) to filtered_log.csv. First run is tagged 'baseline'."""
    first = not os.path.exists(LOG_PATH)
    seen = set()
    if not first:
        with open(LOG_PATH, newline="", encoding="utf-8") as f:
            seen = {tuple(r) for r in csv.reader(f)}
    new = []
    for d in dict.fromkeys(DROPPED):
        if (today,) + d not in seen:
            new.append((today,) + d)
    with open(LOG_PATH, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if first:
            w.writerow(["date", "source", "company", "title", "location", "reason"])
        w.writerows(new)


def write_report(today, new, rows, errors):
    os.makedirs(DAILY_DIR, exist_ok=True)
    path = os.path.join(DAILY_DIR, f"{today}.md")
    lines = [f"# 新岗位 {today}", "", f"今天新增 {len(new)} 个（来源: Simplify 列表、NUFT 量化实习列表、网页搜索）。", ""]
    if errors:
        lines += ["**抓取出错:** " + "; ".join(errors), ""]
    for reg in ["US", "UK", "SG", "HK", "CN"]:
        items = [j for j in new if reg == j["region"].split("/")[0] and j["status"] != "skip"]
        if not items:
            continue
        lines += [f"## {reg}（{len(items)}）", "", "| 公司 | 岗位 | 类型 | 地点 | 发布 | 备注 | 链接 | id |", "|---|---|---|---|---|---|---|---|"]
        for j in sorted(items, key=lambda j: j["date_posted"], reverse=True):
            lines.append(f"| {j['company']} | {j['title']} | {j['type']} | {j['locations'][:40]} | "
                         f"{j['date_posted'] or '-'} | {j.get('flags', '')} | [申请]({j['url']}) | {j['id']} |")
        lines.append("")
    skipped = [j for j in new if j["status"] == "skip"]
    if skipped:
        lines += [f"已自动跳过 {len(skipped)} 个（要求美国公民）。", ""]
    applied = [r for r in rows.values() if r["status"] in ("applied", "oa", "interview", "offer")]
    lines += [f"已投递/进行中: {len(applied)} 个。总追踪: {len(rows)} 个。", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def report(args):
    """Build daily/今日新增_<date>.md straight from jobs.csv + filtered_log.csv, with a 扫描日志 section."""
    d = args.date
    store = load()
    allrows = store.values()
    for r in allrows:  # Ling 2026-12-01: drop Summer 2028 roles (title or URL says 2028, no 2027)
        if r["status"] == "new" and S2028.search(r["title"] + " " + r["url"]) \
                and re.search(r"summer|intern|暑期", r["title"] + " " + r["url"], re.I):
            r["status"], r["notes"] = "skip", "2028暑期项目(Ling不要)"
    save(store)
    rows = [r for r in allrows if r["first_seen"] == d]
    prev = (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()
    ppath = os.path.join(DAILY_DIR, f"今日新增_{prev}.md")
    late = []
    if os.path.exists(ppath):  # rows first seen yesterday that yesterday's list never showed
        old = open(ppath, encoding="utf-8").read()
        late = [r for r in allrows if r["first_seen"] == prev and r["status"] == "new" and r["url"] not in old]
    shown = [r for r in rows + late if r["status"] == "new" and r["active"] == "yes"]
    skipped = [r for r in rows if r["status"] != "new" or r["active"] != "yes"]
    names = {"US": "美国", "UK": "英国", "SG": "新加坡", "HK": "香港", "CN": "内地"}
    out = [f"# 今日新增岗位 {d}（共 {len(shown)} 个）", ""]
    for reg, nm in names.items():
        items = sorted((r for r in shown if r["region"].split("/")[0] == reg), key=lambda r: r["company"])
        if items:
            out += [f"## {nm}（{len(items)}）", ""]
            out += [f"- **{r['company']}**: [{r['title']}]({r['url']}) · {r['locations'] or r['region']}" + ("（昨日补列）" if r in late else "") for r in items]
            out.append("")
    out += ["## 扫描日志", "",
            f"- 今天进库的新岗位共 {len(rows)} 个，加上昨天漏列补上的 {len(late)} 个，列在上面的共 {len(shown)} 个。",
            "- 已用你导出的 Simplify 投递记录（simplify_applied.csv，公司+岗位名或链接匹配）核对，投过的不列入上面的清单。"]
    if skipped:
        out += [f"- 进库但没列出的 {len(skipped)} 个（状态不是 new，例如要求美国公民、已标记无法投递或已下架）："]
        out += [f"  - {r['company']} | {r['title']} | " + ("已在Simplify投过，不再发" if "Simplify已投" in r["notes"] else f"状态 {r['status']} {r['notes']}").rstrip() for r in skipped]
    drops = []
    if os.path.exists(LOG_PATH):
        with open(LOG_PATH, newline="", encoding="utf-8") as f:
            drops = [r for r in csv.DictReader(f) if r["date"] == d]
    cnt = {}
    for r in drops:
        cnt[r["reason"]] = cnt.get(r["reason"], 0) + 1
    out += ["", f"- 今天被过滤掉的岗位共 {len(drops)} 条，按原因："]
    out += [f"  - {k}: {v} 条" for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])]
    detail = [r for r in drops if r["reason"] not in ("标题不属于目标岗位类型", "排除词(工程/运营/senior等)")]
    if detail:
        out += ["", "被过滤的岗位明细（不含「标题不属于目标类型」和「排除词」这两类，它们数量太大，只给条数）：", ""]
        out += [f"- {r['company']} | {r['title']} | {r['location'][:40]} | 原因：{r['reason']}" for r in detail[:300]]
        if len(detail) > 300:
            out.append(f"- …另有 {len(detail) - 300} 条")
    path = os.path.join(DAILY_DIR, f"今日新增_{d}.md")
    open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(path, len(shown), "listed", len(drops), "filtered")


def add(args):
    rows = load()
    today = local_day().isoformat()
    if any(r["url"] == args.url for r in rows.values()):
        print("exists"); return
    jid = "w-" + mk_id(args.url)
    rows[jid] = {"id": jid, "region": args.region or region_of([args.location]) or "?",
                 "company": args.company, "title": args.title, "type": args.type,
                 "locations": args.location, "url": args.url, "source": args.source,
                 "date_posted": args.posted or "", "first_seen": today, "active": "yes",
                 "status": "new", "applied_date": "", "notes": args.note or ""}
    save(rows)
    print(jid)


def status(args):
    rows = load()
    hits = [r for r in rows.values() if r["id"].startswith(args.key) or r["url"] == args.key]
    if len(hits) != 1:
        sys.exit(f"{len(hits)} matches for {args.key}")
    r = hits[0]
    r["status"] = args.status
    if args.status == "applied" and not r["applied_date"]:
        r["applied_date"] = local_day().isoformat()
    if args.note:
        r["notes"] = (r["notes"] + " | " if r["notes"] else "") + args.note
    save(rows)
    print(r["id"], r["company"], r["title"], "->", args.status)


def row_key(r):
    """Same posting under a different URL/source: company + title + first location, normalized."""
    n = lambda x: re.sub(r"[^\w]", "", re.sub(r"\(.*?\)", "", (x or "").lower()), flags=re.UNICODE)
    loc = re.split(r"[;,]", r.get("locations", ""))[0]
    loc = re.sub(r"^\s*(nyc|new york city|ny)\s*$", "new york", loc.lower())
    return n(re.sub(r"\b(inc|llc|ltd|lp|group|capital|management|trading)\b", "", r.get("company", "").lower())) + "|" + n(r.get("title")) + "|" + n(loc)


APPLIED_CSV = os.path.join(ROOT, "simplify_applied.csv")


def _co(x):
    if re.search(r'graviton', x or '', re.I):
        return 'graviton'
    if re.search(r'qube research|^qrt$', x or '', re.I):
        return 'quberesearchtechnologies'
    if re.search(r'verition', x or '', re.I):
        return 'verition'
    if re.search(r'balyasny|^bam$', x or '', re.I):
        return 'balyasny'
    x = re.sub(r"\(.*?\)", "", (x or "").lower())
    x = re.sub(r"\b(inc|llc|ltd|lp|llp|group|capital|management|trading|securities|chase|the|company|co|plc|holdings?|international|global)\b", " ", x)
    x = x.replace("jp morgan", "jpmorgan")
    return re.sub(r"[^\w]", "", x, flags=re.UNICODE)


def _ti(x):
    return re.sub(r"[^\w]", "", re.sub(r"\(.*?\)", "", (x or "").lower()), flags=re.UNICODE)


def load_applied():
    """Simplify tracker export (Ling's CSV). Returns (urls, [(company_key, title_key)])."""
    urls, pairs = set(), []
    if os.path.exists(APPLIED_CSV):
        with open(APPLIED_CSV, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                urls.add(canonical_url(r.get("Job URL") or ""))
                kind = 'intern' if re.search(r'intern|实习', (r.get('job_type') or '') + ' ' + (r.get('Job Title') or ''), re.I) else 'full'
                pairs.append((_co(r.get("Company Name")), _ti(r.get("Job Title")), kind))
    return urls, pairs


def applied_match(r, applied):
    urls, pairs = applied
    if canonical_url(r.get("url") or "") in urls:
        return True
    # Moka changes recruitment roots while preserving the exact job UUID.
    uuid_rx = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
    job_tokens = set(re.findall(uuid_rx, r.get("url", "").lower()))
    if job_tokens and any(job_tokens & set(re.findall(uuid_rx, u.lower())) for u in urls):
        return True
    c, t = _co(r.get("company")), _ti(r.get("title"))
    kind = 'intern' if re.search(r'intern|实习', (r.get('type') or '') + ' ' + (r.get('title') or ''), re.I) else 'full'
    return any(c and c == pc and kind == pk and (t == pt or (len(t) > 12 and len(pt) > 12 and (t in pt or pt in t))) for pc, pt, pk in pairs)


def _firm_key(name):
    name = re.sub(r"\(.*?\)", "", name.lower())
    name = re.sub(r"\b(llc|lp|ltd|inc|group|capital|management|trading|securities|partners|technologies|"
                  r"advisors|strategic|investments?|financial|co|the|us|uk)\b|[^\w ]", " ", name)
    return " ".join(name.split())


def next_batch(args):
    """Print the next slice of companies.json to web-search today (rotates through the whole universe)."""
    uni = json.load(open(os.path.join(ROOT, "companies.json"), encoding='utf-8'))
    uni.pop("_note", None)
    items = [(cat, reg, c) for cat, regs in uni.items() for reg, cs in regs.items() for c in cs]
    # quant-radar already sweeps these firms' boards every 4h, so only web-search the rest
    rp = os.path.join(ROOT, ".radar_firms.json")
    if os.path.exists(rp):
        covered = [_firm_key(f) for f in json.load(open(rp))]
        items = [it for it in items if not any(k and _firm_key(it[2]).startswith(k) for k in covered)]
    state_path = os.path.join(ROOT, ".rotation.json")
    pos = json.load(open(state_path))["pos"] if os.path.exists(state_path) else 0
    batch = [items[(pos + i) % len(items)] for i in range(min(args.n, len(items)))]
    json.dump({"pos": (pos + len(batch)) % len(items)}, open(state_path, "w"))
    for cat, reg, c in batch:
        print(f"{reg}\t{cat}\t{c}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sc = sub.add_parser("scan")
    sc.add_argument("--fresh", action="store_true", help="rebuild jobs.csv from scratch (drops statuses!)")
    a = sub.add_parser("add")
    for k in ("company", "title", "location", "url"):
        a.add_argument("--" + k, required=True)
    a.add_argument("--region"); a.add_argument("--type", default="intern")
    a.add_argument("--source", default="web"); a.add_argument("--posted"); a.add_argument("--note")
    rp = sub.add_parser("report")
    rp.add_argument("--date", default=local_day().isoformat())
    nb = sub.add_parser("next-batch")
    nb.add_argument("--n", type=int, default=60)
    s = sub.add_parser("status")
    s.add_argument("key"); s.add_argument("status"); s.add_argument("--note")
    args = p.parse_args()
    {"scan": scan, "add": add, "status": status, "next-batch": next_batch, "report": report}[args.cmd](args)
