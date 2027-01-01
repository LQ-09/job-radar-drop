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
    return norm(row['company']), norm(title), row.get('region', '').split('/')[0]


def external_candidate(r, day):
    return dict(company=re.sub(r'^\[[^]]+\]\s*', '', r['company']), title=r['title'], locations=r['loc'],
                region=r['reg'], url=r['url'], source=r['src'], status='new', active='yes',
                type='intern' if re.search(r'intern|实习', r['title'], re.I) else 'new grad',
                id=hashlib.sha256(r['url'].encode()).hexdigest()[:12], date_posted='', first_seen=day)


def source_label(row, day):
    stamp = row.get('first_seen', '')
    source = row['source']
    if stamp and stamp < day and (source in ('LinkedIn', 'Handshake', 'radar') or source.startswith('Boards[')):
        return f'{source} historical {stamp}'
    return source


def recover_legacy(store, day):
    """Recover candidates explicitly held or incorrectly rejected by old rules.

    A filter log has no URL: only recover from actual stored/source records.
    Return unmatched entries separately for an official-site search, never invent URLs.
    """
    def eligible(reason, title):
        return ('待正文核对' in reason or 'Strategist但非量化/交易' in reason or
                ('Associate' in reason and re.search(r'\bassociate\b', title, re.I) and F.role_ok(title)))
    def key(company, title):
        return company.strip().casefold(), ' '.join(title.casefold().split())
    wanted = {}
    path = Path(F.LOG_PATH)
    if path.exists():
        with path.open(encoding='utf-8', newline='') as handle:
            for r in csv.DictReader(handle):
                if r['date'] <= day and eligible(r['reason'], r['title']):
                    wanted[key(r['company'], r['title'])] = r
    found = set()
    result = []
    for r in store.values():
        k = key(r['company'], r['title'])
        if k in wanted or eligible(r.get('notes', ''), r['title']):
            found.add(k)
            if r.get('status') == 'skip' and eligible(r.get('notes', ''), r['title']) and r.get('active') == 'yes':
                r['status'], r['notes'] = 'new', 'legacy rule recheck'
            if r.get('status') == 'new' and r.get('active') == 'yes':
                result.append(dict(r))
    for folder in (REPO, ROOT / 'linkedin', ROOT / 'windows'):
        for pattern, parser in (('linkedin_????-??-??*.md', M.parse_linkedin), ('new_????-??-??.md', M.parse_radar)):
            for path in sorted(folder.glob(pattern), reverse=True):
                stamp = path.name.split('_')[1][:10].removesuffix('.md')
                if stamp > day:
                    continue
                for r in parser(path):
                    item = external_candidate(r, stamp)
                    k = key(item['company'], item['title'])
                    if k in wanted:
                        found.add(k)
                        result.append(item)
    return result, [r for k, r in wanted.items() if k not in found]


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
    ap.add_argument('--prepare-review', action='store_true', help='write the review queue without changing the final report or jobs.csv')
    ap.add_argument('--supplement', action='store_true', help='keep the previously sent daily report/email intact; write only unsent additions')
    args = ap.parse_args()
    day = args.date
    suffix = '_supplement' if args.supplement else ''
    outdir = REPO / 'daily'
    outdir.mkdir(exist_ok=True)
    review_path = ROOT / 'daily' / f'review_{day}.json'
    reviews = json.loads(review_path.read_text(encoding='utf-8')) if review_path.exists() else {}
    prior_exclusions = {}
    for path in sorted((ROOT / 'daily').glob('review_????-??-??.json')):
        if path.name >= review_path.name:
            continue
        for url, review in json.loads(path.read_text(encoding='utf-8')).items():
            if review.get('decision') == 'exclude' and not re.search(r'Strategist但非量化|Associate以上', review.get('note', ''), re.I):
                prior_exclusions[canonical(url)] = review
            elif review.get('decision') == 'include':
                prior_exclusions.pop(canonical(url), None)
    sent_path = ROOT / 'sent_history.json'
    sent = json.loads(sent_path.read_text(encoding='utf-8')) if sent_path.exists() else []
    sent_urls, sent_keys, sent_ids = set(), set(), set()
    for msg in sent:
        for r in csv.DictReader(io.StringIO(msg.get('csv', ''))):
            if r.get('official_apply_url'):
                sent_urls.add(canonical(r['official_apply_url']))
            if r.get('company') and r.get('title'):
                sent_keys.add(identity(r))
            if r.get('company') and r.get('job_id'):
                sent_ids.add((r['company'].casefold(), r['job_id'].casefold()))
    store = F.load()
    candidates = [dict(r) for r in store.values() if r['first_seen'] == day]
    pending_path = ROOT / 'pending_review.json'
    previous = json.loads(pending_path.read_text(encoding='utf-8')) if pending_path.exists() else []
    # Preserve the current store's actual active/applied state, not a stale copy.
    candidates.extend(dict(store.get(r['id'], r)) for r in previous)
    legacy, recovery_missing = recover_legacy(store, day)
    candidates.extend(legacy)
    li, rd = M.find(f'linkedin_{day}*.md'), M.find(f'new_{day}.md')
    windows_text = Path(rd).read_text(encoding='utf-8') if rd else ''
    handshake = next((line for line in windows_text.splitlines() if line.startswith('## Handshake')), 'Handshake: 当日输入文件未到')
    live_browser, browser_health = M.browser_rows(day)
    if browser_health:
        handshake = '内置浏览器: ' + json.dumps(browser_health['sources'], ensure_ascii=False) + '; coverage_complete=' + str(browser_health['coverage_complete'])
    # Current iab is a separately timestamped source. Preserve actual on-disk input
    # dates on Windows historical cards instead of pretending their first_seen is today.
    candidates.extend(external_candidate(r, day) for r in live_browser)
    for path, parser in ((li, M.parse_linkedin), (rd, M.parse_radar)):
        if path:
            stamp = Path(path).name.split('_')[1][:10]
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', stamp):
                raise ValueError(f'Cannot parse dated Windows input: {path}')
            candidates.extend(external_candidate(r, stamp) for r in parser(path))
    agencies = set()
    for p in (ROOT.parent / 'agencies.txt', REPO / 'windows/job-search/windows/agencies.txt'):
        if p.exists():
            agencies.update(l.strip().lower() for l in p.read_text(encoding='utf-8').splitlines() if l.strip() and not l.startswith('#'))
    listed, drops, pending, seen_urls, seen_keys = [], [], [], set(), set()
    applied = F.load_applied()
    # Prefer a candidate with verified evidence over a duplicate card or mirror.
    candidates.sort(key=lambda r: reviews.get(r['url'], reviews.get(canonical(r['url']), {})).get('decision') == 'include', reverse=True)
    for r in candidates:
        u, key = canonical(r['url']), identity(r)
        review = reviews.get(r['url'], reviews.get(u, prior_exclusions.get(u, {})))
        verified_url = canonical(review.get('official_apply_url', ''))
        reviewed_id = (r['company'].casefold(), str(review.get('job_id', '')).casefold())
        why = ''
        if re.search(r'\brisk\b|风控|风险', r['title'], re.I):
            why = 'risk岗位'
        elif re.search(r'\bavp\b|assistant vice president|\bmd\b|\bsenior\b|\bsr\b|\bmanager\b|\blead\b|\bhead\b|\bprincipal\b|\bvp\b|vice president|director', r['title'], re.I):
            why = 'AVP及以上或资深岗位'
        elif re.search(r'(summer|intern|暑期).*2028|2028.*(summer|intern|暑期)', r['title'], re.I):
            why = '2028暑期项目(Ling不要)'
        elif F.phd_only(r['title']):
            why = 'PhD-only'
        elif any(a == r['company'].lower() for a in agencies):
            why = '中介/猎头'
        elif F.applied_match(r, applied) or (verified_url and F.applied_match(dict(r, url=verified_url), applied)):
            why = '已在Simplify投过'
        elif u in sent_urls or (verified_url and verified_url in sent_urls) or key in sent_keys or reviewed_id in sent_ids:
            why = '此前日报已列/已发送，不重复'
        elif u in seen_urls or key in seen_keys:
            why = '跨来源重复'
        elif r.get('status') != 'new' or r.get('active') != 'yes':
            why = r.get('notes') or '状态不是new或岗位不活跃'
        elif not M.keep(dict(title=r['title'], src=r['source']))[0]:
            why = M.keep(dict(title=r['title'], src=r['source']))[1]
        elif review.get('decision') == 'exclude':
            why = review.get('note', '正文核对不符')
        if why:
            drops.append((r, why))
            if r.get('id') in store:
                store[r['id']]['notes'] = why
                if '此前日报' in why:
                    store[r['id']]['notes'] = 'already_reported: ' + why
                elif why != '跨来源重复' and r.get('status') == 'new':
                    store[r['id']]['status'] = 'skip'
            continue
        seen_urls.add(u)
        seen_keys.add(key)
        if review.get('decision') != 'include':
            # No review is not a rejection. Carry forward until verified or ruled out.
            state = review.get('status', 'not_attempted')
            reason = review.get('note') or '尚未尝试读取正文（非抓取失败）'
            pending.append(dict(r, review_status=state, review_reason=reason, review_date=day))
            continue
        r['review'] = review
        listed.append(r)
    # Also keep verified candidates until the real Gmail receipt appears in sent history.
    queue = pending + [dict(r, review_status='ready_unsent', review_reason='已核实，待真实发送回执', review_date=day) for r in listed]
    pending_path.write_text(json.dumps(queue, ensure_ascii=False, indent=2), encoding='utf-8')
    (ROOT / 'daily' / f'legacy_recovery_missing_{day}.json').write_text(json.dumps(recovery_missing, ensure_ascii=False, indent=2), encoding='utf-8')
    if args.prepare_review:
        print(json.dumps({'date':day,'pending':len(pending),'ready':len(listed),'legacy_missing_url':len(recovery_missing)}, ensure_ascii=False))
        return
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
        for r, why in drops + [(r, '待正文核对: ' + r['review_status'] + ': ' + r['review_reason']) for r in pending]:
            row = (day,source_label(r, day),r['company'],r['title'],r['locations'],why)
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
    lines += ['## 扫描日志', '', f'- 最终候选输入 {len(candidates)} 条；列出 {len(listed)} 条；本阶段过滤 {len(drops)} 条；待正文核实 {len(pending)} 条（跨日保留）；旧误排尚无链接 {len(recovery_missing)} 条。',
              '- Windows ATS抓取数与云端源状态见 run_<date>.md；过滤全量记录见 cloud/job-search/filtered_log.csv。',
              '- ' + handshake.lstrip('# '), '']
    health_path = ROOT / 'daily' / f'source_health_{day}.json'
    health = json.loads(health_path.read_text(encoding='utf-8')) if health_path.exists() else {}
    partial = bool(pending or recovery_missing) or not (browser_health and browser_health.get('coverage_complete') and health.get('sources')) or any(health.get(k) for k in ('errors','warnings','ats_errors','workday_errors'))
    lines += [f'- Inputs: {li and Path(li).name}, {rd and Path(rd).name}', f'- Browser/public sources incomplete: {partial}', str(health.get('errors', [])), str(health.get('warnings', []))]
    counts = collections.Counter(r['reason'] for r in day_drops)
    lines += [f'- {why}: {count} 条' for why,count in counts.items()]
    lines += ['', '### 过滤历史审计（含以前阶段的旧记录）', '']
    for r in day_drops:
        if r['reason'].startswith(('标题不属于','排除词','待正文核对')):
            continue
        lines.append(f"- {r['company']} | {r['title']} | {r['location']} | {r['reason']}")
    lines += ['', '### 待正文核实（不是被排除）', '']
    lines += [f"- {r['company']} | {r['title']} | {r['locations']} | {r['review_status']}: {r['review_reason']}" for r in pending]
    (outdir / f'new_{day}{suffix}.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    text = 'Incomplete scan - do not send' if partial else 'No new jobs'
    if listed:
        buf = io.StringIO(newline='')
        w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator='\n')
        w.writeheader()
        for r in listed:
            w.writerow(dict(company=r['company'],title=r['title'],location=r['locations'],region=r['region'].split('/')[0],
                type='internship' if re.search(r'intern|实习',r['type']+' '+r['title'],re.I) else 'full-time',
                job_id=r['review'].get('job_id',''),official_apply_url=official(r['review'].get('official_apply_url',r['url']),r['review'].get('official',False)),
                source=source_label(r, day),posted_date=r['review'].get('posted_date',r.get('date_posted','')),deadline=r['review'].get('deadline','')))
        text=buf.getvalue()
    (outdir / f'email_{day}{suffix}.txt').write_text(text, encoding='utf-8')
    (outdir / f'candidates_{day}{suffix}.json').write_text(json.dumps(listed,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'date':day,'candidates':len(candidates),'listed':len(listed),'filtered':len(drops),'pending_review':len(pending),'legacy_missing_url':len(recovery_missing)},ensure_ascii=False))


if __name__ == '__main__':
    main()
