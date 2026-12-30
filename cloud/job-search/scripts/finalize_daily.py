"""Combine the scan and Windows candidates, enforce final gates, and prepare mail.

Run AFTER scan and manual review: python -X utf8 finalize_daily.py --date YYYY-MM-DD.
Does not send mail. The operator checks sent mail and records the actual receipt.
Manual reviews are daily/review_<date>.json, keyed by URL, with decision/note.
"""
import argparse
import collections
import csv
import hashlib
import io
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse, urlencode
import fetch_jobs as F
import merge_external as M

ROOT = Path(F.ROOT)
REPO = ROOT.parent.parent
FIELDS = ['company', 'title', 'location', 'region', 'type', 'job_id',
          'official_apply_url', 'source', 'posted_date', 'deadline']


def canonical(url):
    return F.canonical_url(url)


def identity(row):
    # Keep Unicode: stripping non-ASCII makes every Chinese firm an empty key.
    norm = lambda s: re.sub(r'[^\w]', '', s.lower())
    title = re.sub(r'\b(internship|intern)\b', 'intern', row['title'].lower())
    return norm(row['company']), norm(title)


def official(url, approved):
    url = canonical(url)
    host = urlparse(url).hostname or ''
    if any(host == h or host.endswith('.' + h) for h in ('linkedin.com', 'joinhandshake.com', 'google.com')):
        return ''
    ats = ('greenhouse.io', 'lever.co', 'ashbyhq.com', 'myworkdayjobs.com',
           'mokahr.com', 'smartrecruiters.com', 'workable.com', 'rippling.com')
    return url if approved or any(host == d or host.endswith('.' + d) for d in ats) else ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', required=True)
    args = ap.parse_args()
    day = args.date
    outdir = REPO / 'daily'
    outdir.mkdir(exist_ok=True)
    review_path = ROOT / 'daily' / f'review_{day}.json'
    reviews = json.loads(review_path.read_text(encoding='utf-8')) if review_path.exists() else {}
    sent_path = ROOT / 'sent_history.json'
    sent = json.loads(sent_path.read_text(encoding='utf-8')) if sent_path.exists() else []
    sent_urls, sent_keys = set(), set()
    for msg in sent:
        for r in csv.DictReader(io.StringIO(msg.get('csv', ''))):
            if r.get('official_apply_url'):
                sent_urls.add(canonical(r['official_apply_url']))
            if r.get('company') and r.get('title'):
                sent_keys.add(identity(r))
    store = F.load()
    candidates = [dict(r) for r in store.values() if r['first_seen'] == day]
    li, rd = M.find(f'linkedin_{day}*.md'), M.find(f'new_{day}.md')
    windows_text = Path(rd).read_text(encoding='utf-8') if rd else ''
    handshake = next((line for line in windows_text.splitlines() if line.startswith('## Handshake')), 'Handshake: 当日输入文件未到')
    live_browser, browser_health = M.browser_rows(day)
    if browser_health:
        handshake = '内置浏览器: ' + json.dumps(browser_health['sources'], ensure_ascii=False) + '; coverage_complete=' + str(browser_health['coverage_complete'])
    external = live_browser + (M.parse_linkedin(li) if li else []) + (M.parse_radar(rd) if rd else [])
    for r in external:
        company = re.sub(r'^\[[^]]+\]\s*', '', r['company'])
        candidates.append(dict(company=company, title=r['title'], locations=r['loc'],
                               region=r['reg'], url=r['url'], source=r['src'], status='new',
                               active='yes', type='intern' if re.search(r'intern|实习', r['title'], re.I) else 'new grad',
                               id=hashlib.sha256(r['url'].encode()).hexdigest()[:12], date_posted=''))
    agencies = set()
    for p in (ROOT.parent / 'agencies.txt', REPO / 'windows/job-search/windows/agencies.txt'):
        if p.exists():
            agencies.update(l.strip().lower() for l in p.read_text(encoding='utf-8').splitlines() if l.strip() and not l.startswith('#'))
    listed, drops, seen_urls, seen_keys = [], [], set(), set()
    applied = F.load_applied()
    for r in candidates:
        u, key = canonical(r['url']), identity(r)
        review = reviews.get(r['url'], reviews.get(u, {}))
        why = ''
        if re.search(r'\brisk\b|风控|风险', r['title'], re.I):
            why = 'risk岗位'
        elif re.search(r'\bavp\b|assistant vice president|\bmd\b|\bsenior\b|\bsr\b|\bmanager\b|\blead\b|\bhead\b|\bprincipal\b|\bvp\b|vice president|director', r['title'], re.I):
            why = 'Associate以上或资深岗位'
        elif re.search(r'(summer|intern|暑期).*2028|2028.*(summer|intern|暑期)', r['title'], re.I):
            why = '2028暑期项目(Ling不要)'
        elif F.phd_only(r['title']):
            why = 'PhD-only'
        elif any(a == r['company'].lower() for a in agencies):
            why = '中介/猎头'
        elif F.applied_match(r, applied):
            why = '已在Simplify投过'
        elif u in sent_urls or key in sent_keys:
            why = '此前日报已列/已发送，不重复'
        elif u in seen_urls or key in seen_keys:
            why = '跨来源重复'
        elif r.get('status') != 'new' or r.get('active') != 'yes':
            why = r.get('notes') or '状态不是new或岗位不活跃'
        elif not M.keep(dict(title=r['title'], src=r['source']))[0]:
            why = M.keep(dict(title=r['title'], src=r['source']))[1]
        elif review.get('decision') == 'exclude':
            why = review['note']
        elif review.get('decision') != 'include':
            why = '待正文核对，暂缓列出'
        if why:
            drops.append((r, why))
            if r.get('id') in store:
                store[r['id']]['notes'] = why
                if '此前日报' in why:
                    store[r['id']]['notes'] = 'already_reported: ' + why
                elif '待正文' not in why:
                    store[r['id']]['status'] = 'skip'
            continue
        seen_urls.add(u)
        seen_keys.add(key)
        r['review'] = review
        listed.append(r)
    F.save(store)
    log_path = Path(F.LOG_PATH)
    existing = []
    if log_path.exists():
        with log_path.open(encoding='utf-8', newline='') as f:
            existing = list(csv.DictReader(f))
    seen_log = {tuple(r.get(k, '') for k in ('date','source','company','title','location','reason')) for r in existing}
    with log_path.open('a', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        if not existing:
            w.writerow(['date','source','company','title','location','reason'])
        for r, why in drops:
            row = (day,r['source'],r['company'],r['title'],r['locations'],why)
            if row not in seen_log:
                w.writerow(row)
                seen_log.add(row)
    with log_path.open(encoding='utf-8', newline='') as f:
        day_drops = [r for r in csv.DictReader(f) if r['date'] == day]
    lines = [f'# 每日新增岗位 {day}', '', f'列出 {len(listed)} 条；只搜集，不投递。', '']
    for reg, name in [('US','美国'),('UK','英国'),('EU','欧洲'),('SG','新加坡'),('HK','香港'),('CN','中国大陆')]:
        rs = [r for r in listed if r['region'].split('/')[0] == reg]
        lines += [f'## {name}（{len(rs)}）', '']
        lines += [f"- **{r['company']}** | [{r['title']}]({r['url']}) | {r['locations']} | {r['review']['note']}" for r in rs] or ['- 无新增']
        lines.append('')
    lines += ['## 扫描日志', '', f'- 最终候选输入 {len(candidates)} 条；列出 {len(listed)} 条；本阶段过滤 {len(drops)} 条。',
              '- Windows ATS抓取数与云端源状态见 run_<date>.md；过滤全量记录见 cloud/job-search/filtered_log.csv。',
              '- ' + handshake.lstrip('# '), '']
    health_path = ROOT / 'daily' / f'source_health_{day}.json'
    health = json.loads(health_path.read_text(encoding='utf-8')) if health_path.exists() else {}
    partial = not (browser_health and browser_health.get('coverage_complete') and health.get('sources')) or any(health.get(k) for k in ('errors','warnings','ats_errors','workday_errors'))
    lines += [f'- Inputs: {li and Path(li).name}, {rd and Path(rd).name}', f'- Browser/public sources incomplete: {partial}', str(health.get('errors', [])), str(health.get('warnings', []))]
    counts = collections.Counter(r['reason'] for r in day_drops)
    lines += [f'- {why}: {count} 条' for why,count in counts.items()]
    lines += ['', '### 被过滤岗位', '']
    for r in day_drops:
        if r['reason'].startswith(('标题不属于','排除词')):
            continue
        lines.append(f"- {r['company']} | {r['title']} | {r['location']} | {r['reason']}")
    (outdir / f'new_{day}.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    text = 'Incomplete scan - do not send' if partial else 'No new jobs'
    if listed:
        buf = io.StringIO(newline='')
        w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator='\n')
        w.writeheader()
        for r in listed:
            w.writerow(dict(company=r['company'],title=r['title'],location=r['locations'],region=r['region'].split('/')[0],
                type='internship' if re.search(r'intern|实习',r['type']+' '+r['title'],re.I) else 'full-time',
                job_id=r['review'].get('job_id',''),official_apply_url=official(r['review'].get('official_apply_url',r['url']),r['review'].get('official',False)),
                source=r['source'],posted_date=r['review'].get('posted_date',r.get('date_posted','')),deadline=r['review'].get('deadline','')))
        text=buf.getvalue()
    (outdir / f'email_{day}.txt').write_text(text, encoding='utf-8')
    (outdir / f'candidates_{day}.json').write_text(json.dumps(listed,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'date':day,'candidates':len(candidates),'listed':len(listed),'filtered':len(drops)},ensure_ascii=False))


if __name__ == '__main__':
    main()
