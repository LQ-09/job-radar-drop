"""Read-only: open each job detail page (slowly), cache description text, so report.py can check YOE.
usage: enrich.py <raw_scan.csv> <cache_dir> [agencies.txt]"""
import csv, sys, time, random, pathlib, re
from playwright.sync_api import sync_playwright
from linkedin_common import LoginRequired, read_page
raw, cache = sys.argv[1], pathlib.Path(sys.argv[2]); cache.mkdir(parents=True, exist_ok=True)
agencies = pathlib.Path(sys.argv[3]).read_text(encoding="utf-8").lower().splitlines() if len(sys.argv) > 3 else []
agencies = [a.strip() for a in agencies]
with open(raw, encoding="utf-8-sig") as fh:
    rows = list(csv.DictReader(fh))
todo = [r for r in rows if not (cache / f"{r['id']}.txt").exists()
        and not any(a and a in r["company"].lower() for a in agencies)]
print("to fetch", len(todo), flush=True)
with sync_playwright() as p:
    pg = p.chromium.connect_over_cdp("http://127.0.0.1:9223").contexts[0].new_page()
    empty = 0
    for i, r in enumerate(todo):
        def extract(pg):
            time.sleep(random.uniform(3, 5))
            for sel in ["button:has-text('See more')", "button:has-text('more')"]:
                b = pg.locator(sel).first
                if b.count() and b.is_visible():  # only expands description text
                    b.click(timeout=3000); time.sleep(1); break
            return pg.evaluate("() => document.body.innerText")
        try:
            txt = read_page(pg, f"https://www.linkedin.com/jobs/view/{r['id']}/", extract)
        except Exception as e:
            pg.close()
            print("ABORT", r["id"], e)
            sys.exit(2 if isinstance(e, LoginRequired) else 5)
        if "login" in pg.url or "authwall" in pg.url:
            print("ABORT: not logged in"); sys.exit(2)
        if len(txt) < 500:
            empty += 1
            if empty >= 3: print("ABORT: detail pages empty"); pg.close(); sys.exit(3)
            continue
        empty = 0
        (cache / f"{r['id']}.txt").write_text(txt, encoding="utf-8")
        print(i + 1, r["id"], len(txt), flush=True)
    pg.close()
print("DONE")
