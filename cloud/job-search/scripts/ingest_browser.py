"""Import visible-page records exported through ChatGPT's in-app browser.

No browser, CDP, cookie or credential access. Input: {sources: [{source,
query, rows: [...]}]}. A bounded test must set coverage_complete=false.
"""
import argparse
import csv
import json
import re
from pathlib import Path
import fetch_jobs as F
import merge_external as M

ROOT = Path(F.ROOT)


def fresh(age):
    age = re.sub(r'^posted\s+', '', age.strip(), flags=re.I)
    if re.fullmatch(r'new|just now|today|yesterday', age, re.I):
        return True
    match = re.fullmatch(r'(\d+)\s*(minutes?|mins?|m|hours?|hrs?|h|days?|d)\s*ago', age, re.I)
    if not match:
        return False
    scale = 24 if match[2].lower().startswith('d') else (1 / 60 if match[2].lower().startswith('m') else 1)
    return int(match[1]) * scale <= 48


def normalize(row, source):
    row = dict(row)
    if source == 'LinkedIn' and 'lines' in row:
        lines = []
        for line in row['lines']:
            for value in line.splitlines():
                value = re.sub(r'\s*\(Verified job\)$', '', value.strip())
                if value and value != '·' and not value.startswith('Selected,') and (not lines or value != lines[-1]):
                    lines.append(value)
        if len(lines) < 3:
            raise ValueError('LinkedIn card has fewer than three visible fields')
        row.update(title=lines[0], company=lines[1], location=lines[2],
                   posted=next((v for v in lines if re.search(r'ago$', v)), ''))
    title = row.get('title', '').strip()
    company = row.get('company', '').strip()
    location = row.get('location', '').strip()
    if not title or not company:
        raise ValueError('Missing visible title/company')
    url = row.get('url', '')
    if not url and source == 'LinkedIn' and str(row.get('id', '')).isdigit():
        url = 'https://www.linkedin.com/jobs/view/' + str(row['id'])
    reg = row.get('region') or F.region_of([location])
    if not reg and re.fullmatch(r'[A-Z]{2}', location) and F.US_STATE.search(', ' + location):
        reg = 'US'
    return dict(src=source, source=source, company=company, title=title,
                loc=location, reg=reg, url=url, age=row.get('posted', row.get('age', '')),
                job_id=str(row.get('id', '')))


def ingest(payload, day):
    if payload.get('browser') != 'iab':
        raise ValueError('Input must identify browser=iab')
    accepted, pending, audit, seen = [], [], [], set()
    health = []
    for group in payload['sources']:
        source = group['source']
        if source not in ('LinkedIn', 'Handshake'):
            raise ValueError('Unsupported browser source: ' + source)
        health.append(dict(source=source, query=group.get('query', ''),
                           status=group.get('status', 'ok'), read=len(group['rows']),
                           successful_pages=group.get('successful_pages', 0),
                           scanned_at=group.get('scanned_at', ''), error=group.get('error', '')))
        for raw in group['rows']:
            why = ''
            try:
                row = normalize(raw, source)
            except ValueError as exc:
                audit.append(dict(source=source, raw=raw, reason=str(exc)))
                continue
            key = F.canonical_url(row['url']) if row['url'] else (source, row['company'], row['title'], row['loc'])
            ok, why = M.keep(row)
            if not why and not row['reg']:
                why = '地区未确认或不属于目标地区'
            if not why and not fresh(row['age']):
                why = '发布时间超过48小时或未能确认'
            if not why and key in seen:
                why = '浏览器卡片重复(同岗位ID/链接)'
            if not why and not row['url']:
                why = '待打开详情确认岗位链接'
                pending.append(row)
            if not why:
                seen.add(key)
                accepted.append(row)
            audit.append(dict(row, decision='exclude' if why else 'candidate', reason=why))
    browser_dir = ROOT / 'browser'
    daily = ROOT / 'daily'
    browser_dir.mkdir(exist_ok=True)
    daily.mkdir(exist_ok=True)
    complete = (payload.get('coverage_complete', False) and {g['source'] for g in health} == {'LinkedIn', 'Handshake'}
                and all(g['status'] == 'ok' and g['successful_pages'] > 0 and g['scanned_at'] for g in health) and not pending)
    out = dict(browser='iab', date=day, instance_available=payload.get('instance_available'), coverage_complete=bool(complete and payload.get('instance_available') is not False),
               sources=health, rows=accepted, pending=pending)
    (browser_dir / f'browser_{day}.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    (daily / f'browser_audit_{day}.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding='utf-8')
    log = Path(F.LOG_PATH)
    exists = log.exists()
    logged = set()
    if exists:
        with log.open(encoding='utf-8', newline='') as handle:
            logged = {tuple(row) for row in csv.reader(handle)}
    with log.open('a', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle)
        if not exists:
            writer.writerow(['date','source','company','title','location','reason'])
        for row in audit:
            if row.get('reason'):
                entry = (day,row['source'],row.get('company',''),row.get('title',''),row.get('loc',''),row['reason'])
                if entry not in logged:
                    writer.writerow(entry)
                    logged.add(entry)
    return dict(read=len(audit), candidates=len(accepted), pending=len(pending),
                coverage_complete=out['coverage_complete'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input')
    parser.add_argument('--date', default=F.local_day().isoformat())
    args = parser.parse_args()
    print(json.dumps(ingest(json.loads(Path(args.input).read_text(encoding='utf-8')), args.date), ensure_ascii=False))
