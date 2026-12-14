"""Read-only, slow LinkedIn job scan via an already-logged-in Chrome on CDP port 9223.
Never clicks apply/message; only loads search result pages and reads job cards."""
import csv, random, re, sys, time, urllib.parse, datetime, pathlib
from playwright.sync_api import sync_playwright
from linkedin_common import EXCLUDE, LoginRequired, read_page

POSITIONAL = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
OUT = pathlib.Path(POSITIONAL[0] if POSITIONAL else ".")
OUT.mkdir(parents=True, exist_ok=True)

KEYWORDS = [
    "quantitative researcher intern", "quantitative researcher graduate",
    "quantitative trader intern", "quantitative trader graduate",
    "trader graduate", "trading intern",
    "commodity trading graduate", "commodity trader intern",
    "quant strats analyst", "quantitative analyst sell side",
]
LOCATIONS = {"United States":"103644278","Singapore":"102454443","Hong Kong":"103291313","China":"102890883","United Kingdom":"101165590"}
INCLUDE = re.compile(r"quant|trad(er|ing)|strat|commodit|derivativ|systematic|market maker", re.I)

rows, seen = [], set()
stamp = datetime.date.today().isoformat()
f = OUT / (f"linkedin_full_{stamp}.csv" if "--all" in sys.argv else f"linkedin_{stamp}.csv")
def dump():
    with open(f, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=["title", "company", "location", "posted", "region", "query", "url", "id"])
        w.writeheader(); w.writerows(rows)
with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://127.0.0.1:9223")
    ctx = browser.contexts[0]
    page = ctx.new_page()
    try:
        read_page(page, "https://www.linkedin.com/feed/", lambda page: time.sleep(4))
    except Exception as e:
        dump(); page.close()
        print("ABORT", e)
        sys.exit(2 if isinstance(e, LoginRequired) else 5)
    if "login" in page.url or "authwall" in page.url:
        print("NOT_LOGGED_IN"); sys.exit(2)
    for loc in [l for l in LOCATIONS if len(POSITIONAL) < 2 or l in POSITIONAL[1].split(",")]:
        for kw in (KEYWORDS[:1] if "--one" in sys.argv else KEYWORDS):  # KEYWORDS_LIMIT
            for start in ((0, 25, 50, 75, 100) if "--all" in sys.argv else (0, 25)):
                url = ("https://www.linkedin.com/jobs/search/?" + urllib.parse.urlencode(
                    {"keywords": kw, "geoId": LOCATIONS[loc], **({} if "--all" in sys.argv else {"f_TPR": "r172800"}), "f_E": "1,2", "start": start}))
                def extract(page):
                    time.sleep(random.uniform(3, 5))
                    for _ in range(4):  # scroll list to load lazy cards
                        page.evaluate("""() => { const c = document.querySelectorAll('[componentkey^="job-card-component-ref-"]'); if (c.length) c[c.length-1].scrollIntoView(); }"""); time.sleep(random.uniform(1, 2))
                    return page.evaluate("""() => {
                    const idOf = a => (a.href.match(/(?:view\\/|currentJobId=)(\\d+)/)||[])[1];
                    const out = {};
                    for (const el of document.querySelectorAll('[role=button][componentkey^="job-card-component-ref-"]')) {
                        const id = el.getAttribute('componentkey').replace('job-card-component-ref-',''); if (!id || out[id]) continue;
                        const lines = el.innerText.split('\\n').map(s => s.trim()).filter(s => s && s !== '·' && !/^Selected,/.test(s)).map(s => s.replace(/\\s*\\(Verified job\\)$/,'')).filter((s,i,a) => i===0 || s!==a[i-1]);
                        out[id] = {id, title: (lines[0]||'').replace(/\\s*\\(Verified job\\)$/,''), company: lines[1]||'', location: lines[2]||'',
                                   posted: lines.find(s => /ago$/.test(s)) || ''};
                    }
                    return Object.values(out);
                }""")
                try:
                    cards = read_page(page, url, extract)
                except Exception as e:
                    dump()
                    page.close()
                    print("ABORT", kw, loc, e)
                    sys.exit(2 if isinstance(e, LoginRequired) else 5)
                if start == 0 and not cards:
                    body = page.evaluate("() => document.body.innerText") or ""
                    # A genuinely empty search says so; anything else means the page layout changed -> stop.
                    if re.search(r"No matching jobs|\b0 results\b|no jobs found|We couldn.t find", body, re.I) or (kw != KEYWORDS[0] and re.search(r"Past 2 days|Date posted", body)):
                        print(f"{loc} | {kw} | start=0: 0 results (empty search)", flush=True); break
                    print("ABORT: first page returned 0 cards", loc, kw, page.url); dump(); page.close(); sys.exit(3)
                n = 0
                fresh = sum(1 for c in cards if c["id"] and c["id"] not in seen)
                if start == 0 and kw == KEYWORDS[0] and fresh == 0:
                    print("ABORT: region shows only already-seen jobs (location filter not applied)", loc, page.url); dump(); page.close(); sys.exit(4)
                for c in cards:
                    if not c["id"] or c["id"] in seen or not c["title"]:
                        continue
                    seen.add(c["id"])
                    if EXCLUDE.search(c["title"]) or not INCLUDE.search(c["title"]):
                        continue
                    c.update(url=f"https://www.linkedin.com/jobs/view/{c['id']}/", query=kw, region=loc)
                    rows.append(c); n += 1
                dump(); print(f"{loc} | {kw} | start={start}: {len(cards)} cards, {n} kept", flush=True)
                if len(cards) < 24:
                    break
                time.sleep(random.uniform(2, 4))
    page.close()

stamp = datetime.date.today().isoformat()
f = OUT / (f"linkedin_full_{stamp}.csv" if "--all" in sys.argv else f"linkedin_{stamp}.csv")
with open(f, "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=["title", "company", "location", "posted", "region", "query", "url", "id"])
    w.writeheader(); w.writerows(rows)
print("DONE", len(rows), f)
