"""Fetch actual public ATS descriptions for the persistent review queue.

No automatic include/exclude: retrieval is not eligibility review. Social and
aggregator links must be resolved by official-site web search or the iab session.
Store actual failure reasons, without guessing that a listing is closed.
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import re
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse
import fetch_jobs as F

ROOT = Path(F.ROOT)


def endpoint(url):
    p = urlparse(url)
    host = p.hostname or ''
    path = p.path.strip('/').split('/')
    if host.endswith('.myworkdayjobs.com') and 'job' in path:
        i = path.index('job')
        if i >= 1:
            return f'https://{host}/wday/cxs/{host.split(".")[0]}/{path[i-1]}/' + '/'.join(path[i:]), 'workday'
    if host in ('boards.greenhouse.io', 'job-boards.greenhouse.io') and len(path) == 3 and path[1] == 'jobs' and path[2].isdigit():
        return f'https://boards-api.greenhouse.io/v1/boards/{path[0]}/jobs/{path[2]}?content=true', 'greenhouse'
    if host == 'higher.gs.com' or any(host == d or host.endswith('.' + d) for d in ('lever.co', 'ashbyhq.com', 'smartrecruiters.com', 'workable.com', 'rippling.com')):
        return url, 'html'
    return '', ''


def fetch_one(row, show_body=False):
    url, kind = endpoint(row.get('official_apply_url') or row['url'])
    stamp = dt.datetime.now(dt.timezone.utc).isoformat()
    base = dict(company=row['company'], title=row['title'], url=row['url'], attempted_at=stamp)
    if not url:
        return dict(base, status='official_search_required', note='未发现已确认的官网详情链接；需按公司、标题、地区补搜（尚未进行网络抓取）')
    try:
        request = urllib.request.Request(url, headers={'User-Agent': 'job-scan', 'Accept': 'application/json,text/html'})
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read(2_000_000).decode('utf-8', errors='replace')
        if kind == 'workday':
            data = json.loads(raw).get('jobPostingInfo', {})
            raw = data.get('jobDescription') or ''
        elif kind == 'greenhouse':
            raw = json.loads(raw).get('content') or ''
        text = ' '.join(html.unescape(re.sub(r'<[^>]*>', ' ', html.unescape(raw))).split())
        if len(text) < 300 or (kind == 'html' and not re.search(r'responsibilit|qualification|requirements|experience', text, re.I)):
            return dict(base, status='body_unreadable', note='响应无可识别的正文/任职要求；需要官网网页补搜', attempted_url=url)
        result = dict(base, status='body_retrieved_needs_review', note='已取到正文，尚需核对职责、学历、年限及地点', attempted_url=url,
                      body_sha256=hashlib.sha256(text.encode()).hexdigest(), body_chars=len(text))
        if show_body:
            result['body'] = text
        return result
    except (OSError, ValueError) as exc:
        return dict(base, status='fetch_failed', note=f'{type(exc).__name__}: {exc}', attempted_url=url)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', required=True)
    ap.add_argument('--show-url', help='read a single queued posting body for actual eligibility review (not persisted)')
    args = ap.parse_args()
    day = args.date
    queue = json.loads((ROOT / 'pending_review.json').read_text(encoding='utf-8'))
    path = ROOT / 'daily' / f'review_{day}.json'
    reviews = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    if args.show_url:
        row = next((r for r in queue if r['url'] == args.show_url), None)
        if not row:
            ap.error('URL is not in the review queue')
        print(json.dumps(fetch_one(dict(row, official_apply_url=reviews.get(row['url'], {}).get('official_apply_url')), show_body=True), ensure_ascii=False))
        return
    rows = [row for row in queue if row.get('review_status') != 'ready_unsent' and reviews.get(row['url'], {}).get('decision') not in ('include', 'exclude')]
    with ThreadPoolExecutor(max_workers=3) as pool:
        attempts = list(pool.map(fetch_one, rows))
    for attempt in attempts:
        reviews[attempt['url']] = dict(decision='pending', status=attempt['status'], note=attempt['note'], attempted_at=attempt['attempted_at'], attempted_url=attempt.get('attempted_url', ''))
    path.write_text(json.dumps(reviews, ensure_ascii=False, indent=2), encoding='utf-8')
    (ROOT / 'daily' / f'review_fetch_{day}.json').write_text(json.dumps(attempts, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(attempts, ensure_ascii=False))


if __name__ == '__main__':
    main()
