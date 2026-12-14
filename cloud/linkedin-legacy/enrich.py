"""Read-only: open each job detail page (slowly), cache description text, so report.py can check YOE.
usage: enrich.py <raw_scan.csv> <cache_dir> [agencies.txt]"""
import csv, sys, time, random, pathlib, re
from playwright.sync_api import sync_playwright
raw, cache = sys.argv[1], pathlib.Path(sys.argv[2]); cache.mkdir(parents=True, exist_ok=True)
agencies = [a.strip().lower() for a in open(sys.argv[3], encoding="utf-8")] if len(sys.argv) > 3 else []
rows = list(csv.DictReader(open(raw, encoding="utf-8-sig")))
todo = [r for r in rows if not (cache / f"{r['id']}.txt").exists()
        and not any(a and a in r["company"].lower() for a in agencies)]
print("to fetch", len(todo), flush=True)
with sync_playwright() as p:
    pg = p.chromium.connect_over_cdp("http://127.0.0.1:9223").contexts[0].new_page()
    empty = 0
    for i, r in enumerate(todo):
        try:
            pg.goto(f"https://www.linkedin.com/jobs/view/{r['id']}/", wait_until="domcontentloaded", timeout=45000)
            time.sleep(random.uniform(3, 5))
            for sel in ["button:has-text('See more')", "button:has-text('more')"]:
                b = pg.locator(sel).first
                if b.count() and b.is_visible():  # only expands description text
                    b.click(timeout=3000); time.sleep(1); break
        except Exception as e:
            print("ERR", r["id"], e); continue
        txt = pg.evaluate("() => document.body.innerText")
        if "login" in pg.url or "authwall" in pg.url:
            print("ABORT: not logged in"); sys.exit(2)
        if len(txt) < 500:
            empty += 1
            if empty >= 3: print("ABORT: detail pages empty"); sys.exit(3)
        (cache / f"{r['id']}.txt").write_text(txt, encoding="utf-8")
        print(i + 1, r["id"], len(txt), flush=True)
    pg.close()
print("DONE")
