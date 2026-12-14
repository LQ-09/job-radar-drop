"""
HK / Asia job boards: JobsDB HK, JobStreet SG (SEEK public search API) and
eFinancialCareers (HK, SG, UK, US). Logged-out public JSON endpoints only,
one request per keyword per board (8), 2 s apart.

Kept rows   -> data/boards_jobs.json  (history / seen store, keyed by URL)
Filter log  -> daily/boards_filtered.log  (one line per dropped row + reason)
daily_digest.py reads data/boards_jobs.json and appends a "Boards" section.
"""
from __future__ import annotations

import json
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
STORE = ROOT / "data" / "boards_jobs.json"
FLOG = ROOT / "daily" / "boards_filtered.log"
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "application/json"}
GAP = 2.0
MAX_AGE = timedelta(days=2, hours=12)

KEYWORDS = ["quant intern", "quantitative researcher graduate", "quant trader", "trading intern",
            "graduate trader", "commodity trader", "quant strategist", "structuring graduate"]

SEEK = [("JobsDB", "https://hk.jobsdb.com", "HK-Main", "en-HK"),
        ("JobStreet", "https://sg.jobstreet.com", "SG-Main", "en-SG")]
EFC = [("HK", "Hong Kong"), ("SG", "Singapore"), ("UK", "United Kingdom"), ("US", "United States")]

JUNIOR = re.compile(r"\b(intern(ship)?s?|graduate|grad|new grad|campus|junior|jr\.?|entry|analyst|"
                    r"trainee|summer|apprentice|placement|off-?cycle|early careers?)\b", re.I)
EARLY = re.compile(r"\b(intern(ship)?s?|graduate|new grad|campus|summer)\b", re.I)
SENIOR = re.compile(r"\b(senior|sr\.?|vp|vice president|director|md|managing director|lead|head|"
                    r"avp|principal|chief)\b", re.I)
DOMAIN = re.compile(r"(quant|\btrad(er|ers|ing)\b|commodit|\bstrats?\b|strategist|structuring|"
                    r"market[- ]?mak|systematic|derivativ|portfolio manag)", re.I)
OFF = re.compile(r"(developer|engineer|business analyst|\bm&a\b|trade finance|assistant|"
                 r"technolog|\bit\b|software)", re.I)
QT = re.compile(r"(quant|trad(er|ing))", re.I)
RATING_CO = re.compile(r"\b(fitch|moody|s&p|standard & poor)", re.I)


def reject_reason(title: str, company: str) -> str | None:
    t = title or ""
    if re.search(r"risk", t, re.I):
        return "risk in title"
    if re.search(r"part[- ]?time", t, re.I):
        return "part-time"
    if re.search(r"\b(credit )?ratings? analyst|credit rating", t, re.I):
        return "ratings analyst"
    if re.search(r"structured finance", t, re.I) and RATING_CO.search(company or ""):
        return "structured finance at rating agency"
    if RATING_CO.search(company or "") and not QT.search(t):
        return "rating agency, non-quant"
    if re.search(r"data analyst", t, re.I) and not QT.search(t):
        return "data analyst w/o quant/trading"
    if re.search(r"\bsales\b", t, re.I) and not re.search(r"trad|struct|quant", t, re.I):
        return "sales-only"
    if not EARLY.search(t) and SENIOR.search(t):
        return "senior title"
    if not JUNIOR.search(t):
        return "not junior/entry"
    if OFF.search(t) and not re.search(r"\btrad(er|ing)\b|quant research", t, re.I):
        return "off-domain (tech/BA/IB)"
    if not DOMAIN.search(t):
        return "off-domain"
    return None


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def fetch_seek(name, base, site, locale, log):
    out = []
    for i, kw in enumerate(KEYWORDS):
        if i:
            time.sleep(GAP)
        r = requests.get(f"{base}/api/jobsearch/v5/search", headers=H, timeout=25, params={
            "siteKey": site, "keywords": kw, "page": 1, "pageSize": 50, "dateRange": 3,
            "sortmode": "ListedDate", "locale": locale})
        r.raise_for_status()
        for x in r.json().get("data", []):
            out.append({"source": name, "title": x.get("title", ""),
                        "company": x.get("companyName") or (x.get("advertiser") or {}).get("description", ""),
                        "location": ", ".join(l.get("label", "") for l in x.get("locations", [])) or name,
                        "posted": x.get("listingDate"), "url": f"{base}/job/{x['id']}"})
    return out


def fetch_efc(cc, loc, log):
    out = []
    for i, kw in enumerate(KEYWORDS):
        if i:
            time.sleep(GAP)
        r = requests.get("https://job-search-api.efinancialcareers.com/v1/efc/jobs/search", headers=H,
                         timeout=25, params={"q": kw, "location": loc, "page": 1, "pageSize": 50,
                                             "language": "en"})
        r.raise_for_status()
        for x in r.json().get("data", []):
            jl = x.get("jobLocation") or {}
            out.append({"source": f"eFC-{cc}", "title": x.get("title", ""),
                        "company": x.get("companyName") or x.get("clientBrandName", ""),
                        "location": jl.get("displayName", loc), "posted": x.get("postedDate"),
                        "url": "https://www.efinancialcareers.com" + x.get("detailsPageUrl", "")})
    return out


def main() -> int:
    now = datetime.now(timezone.utc)
    store = json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {}
    seen_urls = set(store)
    seen_keys = {(norm(v["company"]), norm(v["title"])) for v in store.values()}
    try:  # also dedup against the main ATS sweep
        jobs = json.loads((ROOT / "data" / "jobs.json").read_text(encoding="utf-8"))["jobs"]
        for j in (jobs.values() if isinstance(jobs, dict) else jobs):
            seen_urls.add(j.get("url"))
            seen_keys.add((norm(j.get("firm")), norm(j.get("title"))))
    except Exception:
        pass

    boards = [(n, lambda a=(n, b, s, l): fetch_seek(*a, None)) for n, b, s, l in SEEK]
    boards += [(f"eFC-{cc}", lambda a=(cc, loc): fetch_efc(*a, None)) for cc, loc in EFC]
    raw, status = [], {}
    for i, (name, fn) in enumerate(boards):
        if i:
            time.sleep(GAP)
        try:
            rows = fn()
            status[name] = f"ok {len(rows)}"
            raw += rows
        except Exception as e:
            status[name] = f"FAIL {type(e).__name__}: {str(e)[:120]}"

    # in-run dedup
    uniq, keys = {}, set()
    for r in raw:
        k = (norm(r["company"]), norm(r["title"]))
        if r["url"] in uniq or k in keys:
            continue
        uniq[r["url"]] = r
        keys.add(k)

    kept, flog = [], []
    for r in uniq.values():
        reason = None
        try:
            p = datetime.fromisoformat((r["posted"] or "").replace("Z", "+00:00"))
            if now - p > MAX_AGE:
                reason = "older than 2 days"
        except ValueError:
            pass
        reason = reason or reject_reason(r["title"], r["company"])
        if not reason and (r["url"] in seen_urls or (norm(r["company"]), norm(r["title"])) in seen_keys):
            reason = "already seen"
        if reason:
            if reason not in ("older than 2 days", "already seen"):
                flog.append(f"{now:%Y-%m-%d %H:%M} | {r['source']} | {reason} | {r['company']} | {r['title']} | {r['url']}")
            continue
        r["first_seen"] = now.isoformat()
        store[r["url"]] = r
        kept.append(r)

    STORE.write_text(json.dumps(store, ensure_ascii=False, indent=1), encoding="utf-8")
    FLOG.parent.mkdir(exist_ok=True)
    with FLOG.open("a", encoding="utf-8") as f:
        f.writelines(l + "\n" for l in flog)
    print("boards:", json.dumps(status, ensure_ascii=False))
    print(f"boards: raw={len(raw)} deduped={len(uniq)} kept={len(kept)} filtered_logged={len(flog)}")
    for r in kept:
        print(f"  [{r['source']}] {r['company']} | {r['title']} | {r['location']} | {r['url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
