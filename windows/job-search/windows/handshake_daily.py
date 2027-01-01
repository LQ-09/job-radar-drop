"""Read-only Handshake 48h scan (new /job-search layout). Never clicks Apply.

Usage: python handshake_daily.py <output_directory>
Writes handshake_<date>.md (section body for the daily digest) and .csv.
Exit 2 = not logged in, 3 = layout not recognized.
"""
import csv
import datetime as dt
import pathlib
import random
import re
import sys
import time
from urllib.parse import quote

from handshake_scan import AGENCY, EXCLUDE, INCLUDE, applied_match, company_key, norm, yoe_required

HERE = pathlib.Path(__file__).resolve().parent
BASE = 'https://app.joinhandshake.com'
KEYWORDS = ('quantitative researcher', 'quantitative trader', 'trading', 'commodity trading',
            'quant strats', 'quantitative analyst', 'trading analyst')
MAX_PAGES = 3
AGE = re.compile(r'^(New|Just now|\d+\s*(?:m|min|h|hr|d)\s*ago|\d+[hd] ago|Today|Yesterday)$', re.I)
FRESH = re.compile(r'^(New|Just now|Today|Yesterday|\d+\s*(?:m|min|h|hr)\s*ago|[12]\s*d\s*ago)$', re.I)
REGION = [('US', r'\b(?:[A-Z]{2}|NY|United States|USA|Remote)\b'), ('UK', r'London|England|United Kingdom|\bUK\b|Scotland'),
          ('SG', r'Singapore'), ('HK', r'Hong Kong'), ('CN', r'China|Shanghai|Beijing|Shenzhen')]
EXTRA_EXCLUDE = re.compile(r'2028|\bsenior\b|\bsr\.?\b|\blead\b|AI trainer|software|engineer|SDET|developer|media|sales|operations|compliance|accounting', re.I)
TITLE_OK = re.compile(r'quant|trader\b|trading|\bstrats?\b|\bstrategist\b|commodit|structur|derivativ', re.I)
FIELDS = ['company', 'title', 'meta', 'location', 'age', 'region', 'url', 'query']

CARD_JS = """els => els.map(a => {
  let n = a, t = '';
  for (let i = 0; i < 6 && n; i++) { t = n.innerText || ''; if (/\\n(New|Just now|Today|Yesterday|\\d+\\s*\\w+ ago)\\s*$/i.test(t)) break; n = n.parentElement; }
  return {href: a.getAttribute('href'), text: t};
})"""


def pause():
    time.sleep(random.uniform(3, 6))


def logged_out(page):
    return bool(re.search(r'/access|/login|sign_in', page.url))


def parse_card(text):
    lines = [x.strip() for x in text.split('\n') if x.strip() and x.strip() != '∙']
    if len(lines) < 4 or not AGE.match(lines[-1]):
        return None
    return {'company': lines[0], 'title': lines[1], 'meta': lines[2] if len(lines) > 4 else '',
            'location': lines[-2], 'age': lines[-1]}


def region_of(location):
    return ','.join(k for k, p in REGION if re.search(p, location)) if location else ''


def exclusion(row, agencies, applied):
    title = row['title']
    if not INCLUDE.search(title) or not TITLE_OK.search(title):
        return 'unrelated title'
    if EXCLUDE.search(title) or EXTRA_EXCLUDE.search(title):
        return 'excluded title'
    if any(a in row['company'].lower() for a in agencies) or AGENCY.search(row['company']):
        return 'agency'
    if not row['region']:
        return 'outside target regions'
    if applied_match(row, applied):
        return 'already applied (Simplify)'
    return ''


def scan(out):
    from playwright.sync_api import sync_playwright
    agencies = [a.strip().lower() for a in (HERE / 'agencies.txt').read_text(encoding='utf-8').splitlines()
                if a.strip() and not a.startswith('#')]
    applied = []
    sp = HERE.parent / 'simplify_applied.csv'
    if sp.exists():
        with sp.open(encoding='utf-8-sig', newline='') as h:
            applied = [(company_key(r.get('Company Name', '')), norm(r.get('Job Title', ''))) for r in csv.DictReader(h)]
    rows, dropped, log, seen = [], [], [], set()
    with sync_playwright() as p:
        context = p.chromium.connect_over_cdp('http://127.0.0.1:9223').contexts[0]
        page = context.new_page()
        try:
            for kw in KEYWORDS:
                for number in range(1, MAX_PAGES + 1):
                    page.goto(f'{BASE}/job-search?query={quote(kw)}&per_page=25&sort=posted_date_desc&page={number}',
                              wait_until='domcontentloaded', timeout=45000)
                    pause()
                    if logged_out(page):
                        return 2, rows, dropped, log + ['NOT_LOGGED_IN']
                    cards = page.locator('a[href^="/job-search/"]').evaluate_all(CARD_JS)
                    parsed = [(c['href'], parse_card(c['text'])) for c in cards if re.match(r'/job-search/\d+', c['href'] or '')]
                    parsed = [(h, c) for h, c in parsed if c]
                    log.append(f'{kw} p{number}: {len(parsed)} cards')
                    if number == 1 and kw == KEYWORDS[0] and not parsed:
                        return 3, rows, dropped, log + ['ABORT: first page returned 0 cards']
                    fresh_on_page = 0
                    for href, card in parsed:
                        jid = re.match(r'/job-search/(\d+)', href).group(1)
                        if not FRESH.match(card['age']):
                            continue
                        fresh_on_page += 1
                        if jid in seen:
                            continue
                        seen.add(jid)
                        row = dict(card, region=region_of(card['location']), url=f'{BASE}/job-search/{jid}', query=kw)
                        reason = exclusion(row, agencies, applied)
                        if not reason and not re.search(r'intern|graduate|entry|new grad|analyst|associate|junior|trainee|off-cycle', row['title'] + ' ' + row['meta'], re.I):
                            reason = 'entry level unverified'
                        if not reason:
                            page2 = context.new_page()
                            try:
                                page2.goto(row['url'], wait_until='domcontentloaded', timeout=45000)
                                pause()
                                body = page2.locator('body').inner_text()
                                i = body.find(row['title'], body.find('Apply'))
                                desc = body[i:] if i > 0 else body
                                need = yoe_required(row['title'], desc)
                                if need:
                                    reason = f'requires {need[0]} years'
                                elif re.search(r'ph\.?d\.? (?:is )?required|must (?:have|hold) a ph\.?d', desc, re.I):
                                    reason = 'PhD-only'
                            finally:
                                page2.close()
                        (dropped if reason else rows).append((row, reason) if reason else row)
                    if fresh_on_page == 0:
                        break
        finally:
            page.close()
    return 0, rows, dropped, log


def write(out, stamp, code, rows, dropped, log):
    out.mkdir(parents=True, exist_ok=True)
    with (out / f'handshake_{stamp}.csv').open('w', encoding='utf-8-sig', newline='') as h:
        w = csv.DictWriter(h, fieldnames=FIELDS, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    status = {0: 'OK', 2: 'NOT LOGGED IN: log in to Handshake in the scan Chrome window', 3: 'LAYOUT NOT RECOGNIZED'}[code]
    md = [f'Status: {status} | new in 48h after filters: {len(rows)} | dropped: {len(dropped)}', '']
    if rows:
        md += ['| Company | Title | Type | Location | Posted |', '|---|---|---|---|---|']
        md += [f"| {r['company']} | [{r['title']}]({r['url']}) | {r['meta']} | {r['location']} | {r['age']} |".replace('\n', ' ')
               for r in rows]
    md += ['', '<details><summary>scan log</summary>', '', *['- ' + x for x in log],
           *[f"- dropped: {r['company']} / {r['title']}: {why}" for r, why in dropped], '', '</details>']
    (out / f'handshake_{stamp}.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    print(md[0], flush=True)


def main():
    out = pathlib.Path(sys.argv[1])
    stamp = dt.date.today().isoformat()
    try:
        code, rows, dropped, log = scan(out)
    except Exception as exc:
        code, rows, dropped, log = 3, [], [], [f'ABORT: {type(exc).__name__}: {exc}']
    write(out, stamp, code, rows, dropped, log)
    return code


if __name__ == '__main__':
    sys.exit(main())
