"""Read-only Handshake scan using the user's Chrome. Never clicks Apply.

Usage: python handshake_scan.py <output_directory>
No credentials or browser profiles are read. Unknown layouts fail closed.
Search uses visible controls, never guessed query parameters or filter IDs.
"""
import argparse
import csv
import datetime as dt
import json
import pathlib
import random
import re
import sys
import time
from collections import Counter
from urllib.parse import urljoin, urlsplit

HERE = pathlib.Path(__file__).resolve().parent
KEYWORDS = ('quantitative researcher', 'quantitative trader', 'trader', 'trading',
            'commodity trading', 'quant strats', 'quantitative analyst')
INCLUDE = re.compile(r'quant|trad(er|ing)|strat|commodit|derivativ|systematic|market maker', re.I)
EXCLUDE = re.compile(r'\brisk\b|ph\.?d\b|doctoral|postdoc|\bAVP\b|assistant vice president|\bVP\b|vice president|\bdirector\b|head of|\bprincipal\b', re.I)
AGENCY = re.compile(r'recruit|staffing|executive search|headhunt|talent (partners|solutions)|search partners|resourcing', re.I)
NUM = dict(zip(('one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'), range(1, 11)))
NUMBER = r'(\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)'
YOE = re.compile(r'(?<![\d.])' + NUMBER + r'\s*\+?\s*(?:(?:-|–|—|to)\s*(?:\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)\s*\+?\s*)?(?:years?|yrs?)\b[^.\n]{0,80}?experience|(?:minimum|at least|min\.?)\s+(?:of\s+)?' + NUMBER + r'\s*\+?\s*(?:years?|yrs?)', re.I)
SOFT = re.compile(r'prefer|nice to have|a plus|desirable|ideally|bonus', re.I)
FIELDS = ['region', 'company', 'title', 'location', 'posted', 'deadline', 'job_type', 'url', 'id', 'query']
REGIONS = {
    'US': r'\bUnited States\b|\bUSA\b|\bU\.S\.\b',
    'UK': r'\bUnited Kingdom\b|\bUK\b|\bLondon\b|\bEngland\b|\bScotland\b',
    'SG': r'\bSingapore\b', 'HK': r'\bHong Kong\b',
    'CN': r'\bChina\b|\bShanghai\b|\bBeijing\b|\bShenzhen\b',
}


class ScanStop(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def norm(value):
    return re.sub(r'[^a-z0-9]+', ' ', re.sub(r'\(.*?\)', ' ', value.lower())).strip()


def company_key(value):
    return ' '.join(re.sub(r'\b(group|inc|llc|ltd|limited|plc|co|the|holdings|international|securities|capital)\b', '', norm(value)).split())


def applied_match(row, applied):
    c, t = company_key(row['company']), norm(row['title'])
    return any(c and ac and (c == ac or c.startswith(ac + ' ') or ac.startswith(c + ' '))
               and (t == at or (min(len(t), len(at)) > 12 and (t in at or at in t)))
               for ac, at in applied)


def yoe_required(title, description):
    """report.py semantics: graduate/intern exemption, ignore soft requirements."""
    if re.search(r'intern|graduate|campus|new grad|summer analyst|co-?op|placement', title, re.I):
        return None
    for sentence in re.split(r'(?<=[.;\n])', description):
        if SOFT.search(sentence):
            continue
        for match in YOE.finditer(sentence):
            value = (match.group(1) or match.group(2)).lower()
            years = NUM[value] if value in NUM else int(value)
            if 2 <= years <= 20:
                return years, sentence.strip()[:160]
    return None


def job_url(href):
    parsed = urlsplit(urljoin('https://app.joinhandshake.com', href))
    match = re.fullmatch(r'/(?:stu/postings|jobs)/(\d+)/?', parsed.path)
    if parsed.scheme != 'https' or parsed.hostname != 'app.joinhandshake.com' or not match:
        return None
    return match.group(1), 'https://app.joinhandshake.com' + parsed.path.rstrip('/')


def login_required(url, text=''):
    return bool(re.search(r'login|sign[_-]?in|/access(?:[/?#]|$)|/auth(?:[/?#]|$)', url, re.I)
                or re.search(r'sign in to (?:Handshake|your account)|log in to Handshake', text, re.I))


def region_of(location):
    return ','.join(key for key, pattern in REGIONS.items() if re.search(pattern, location, re.I))


def exclusion(row, description, agencies, applied):
    if not INCLUDE.search(row['title']):
        return 'unrelated title'
    if EXCLUDE.search(row['title']):
        return 'excluded title'
    if any(a in row['company'].lower() for a in agencies) or AGENCY.search(row['company']):
        return 'agency'
    if re.search(r'no longer accepting applications|(?:job|posting|position) (?:is |has )?(?:closed|expired|no longer available)|applications? closed', description[:3000], re.I):
        return 'closed/expired'
    if not row['company'] or not row['title'] or len(description.strip()) < 80:
        return 'unreadable detail'
    if not row['region']:
        return 'location unverified/outside target regions'
    if not re.search(r'intern|graduate|entry[ -]level|new grad|campus|summer analyst|co-?op|placement', row['title'] + ' ' + row['job_type'], re.I):
        if not re.search(r'full[ -]time', row['job_type'], re.I) or not re.search(r'\b(?:analyst|associate)\b', row['title'], re.I):
            return 'job type/entry level unverified'
    required = yoe_required(row['title'], description)
    if required:
        return f'requires {required[0]} years: {required[1]}'
    if applied_match(row, applied):
        return 'already applied (Simplify)'
    return ''


def pause():
    time.sleep(random.uniform(3, 5))


def check_login(page):
    if login_required(page.url, page.locator('body').inner_text(timeout=15000)):
        raise ScanStop(2, 'NOT_LOGGED_IN')


def visit(page, url):
    page.goto(url, wait_until='domcontentloaded', timeout=45000)
    pause()
    check_login(page)


def read_cards(page):
    """Read visible job links; title/company come from each job's detail."""
    result = {}
    for anchor in page.locator('a[href]').all():
        target = job_url(anchor.get_attribute('href') or '')
        if target and anchor.is_visible():
            result[target[0]] = {'id': target[0], 'url': target[1]}
    return list(result.values())


def read_detail(page):
    # Structured JobPosting data is preferable to guessing positions in body text.
    payloads = page.locator('script[type="application/ld+json"]').all_text_contents()
    def postings(value):
        if isinstance(value, list):
            for item in value:
                yield from postings(item)
        elif isinstance(value, dict):
            if value.get('@type') == 'JobPosting':
                yield value
            yield from postings(value.get('@graph', []))
    for payload in payloads:
        try:
            job = next(postings(json.loads(payload)), None)
        except (ValueError, TypeError):
            continue
        if job:
            locations = job.get('jobLocation', [])
            if isinstance(locations, dict):
                locations = [locations]
            location = '; '.join(', '.join(str(v) for v in loc.get('address', {}).values() if isinstance(v, str)) for loc in locations)
            desc = re.sub(r'<[^>]+>', '\n', job.get('description', ''))
            employer = job.get('hiringOrganization', {})
            return dict(title=job.get('title', ''), company=employer.get('name', ''), location=location,
                        posted=job.get('datePosted', ''), deadline=job.get('validThrough', ''),
                        job_type=str(job.get('employmentType', '')).replace('_', '-')), desc
    # Semantic, visible fallback; absence is an explicit exclusion, never a guess.
    main = page.locator('main')
    root = main if main.count() == 1 else page.locator('body')
    text = root.inner_text()
    headings = root.locator('h1').all_text_contents()
    employers = root.locator('a[href*="/employers/"]').all_text_contents()
    def labelled(label):
        match = re.search(r'(?:^|\n)' + label + r'\s*:?\s*\n?([^\n]+)', text, re.I)
        return match.group(1).strip() if match else ''
    return dict(title=headings[0].strip() if len(headings) == 1 else '',
                company=employers[0].strip() if employers else '', location=labelled('Location'),
                posted=labelled('Posted'), deadline=labelled('Application deadline'),
                job_type=labelled('Job type')), text


def write_outputs(out, stamp, rows, dropped, log, status):
    out.mkdir(parents=True, exist_ok=True)
    stem = f'handshake_full_{stamp}'
    with (out / (stem + '.csv')).open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    def safe(value):
        return str(value).replace('|', '\\|').replace('\n', ' ').replace('\r', '')
    compact = ['Company | Title | Location | Region | URL', '--- | --- | --- | --- | ---']
    compact += [' | '.join(safe(row[key]) for key in ('company', 'title', 'location', 'region', 'url')) for row in rows]
    report = [f'# Handshake — {stamp}', '', f'Status: {status}', f'Included: {len(rows)}', '',
              'Scope: seven keyword searches; internship and full-time entry level; US, UK, Singapore, Hong Kong, China.',
              'Site filters: unverified; local detail-based filtering only. Ambiguous location/type is excluded.',
              'Coverage is limited to accessible search results; this is not a guarantee of all Handshake jobs.', '', *compact,
              '', '## Scan log', *['- ' + item for item in log], '', '## Exclusions']
    report += [f'- {reason}: {count}' for reason, count in Counter(reason.split(':')[0] for _, reason in dropped).items()]
    report += [f'- {row.get("id", "")} {safe(row.get("title", ""))}: {safe(reason)}' for row, reason in dropped]
    (out / (stem + '.md')).write_text('\n'.join(report) + '\n', encoding='utf-8')
    # Like report.py's ../linkedin convention, but isolated to Handshake.
    handoff = out.parent / 'handshake'
    handoff.mkdir(parents=True, exist_ok=True)
    if handoff.resolve() != out.resolve():
        (handoff / (stem + '.md')).write_text(f'# Handshake — {stamp}\n\nStatus: {status}\n\n' + '\n'.join(compact) + '\n', encoding='utf-8')


def run(out):
    from playwright.sync_api import sync_playwright
    rows, dropped, log, seen = [], [], [], set()
    stamp = dt.date.today().isoformat()
    status, code = 'INCOMPLETE', 3
    page = detail = None
    try:
        agencies = [a.strip().lower() for a in (HERE / 'agencies.txt').read_text(encoding='utf-8').splitlines() if a.strip() and not a.startswith('#')]
        with (HERE.parent / 'simplify_applied.csv').open(encoding='utf-8-sig', newline='') as handle:
            reader = csv.DictReader(handle)
            if not {'Company Name', 'Job Title'} <= set(reader.fieldnames or []):
                raise ScanStop(3, 'ABORT: Simplify CSV schema unrecognized')
            applied = [(company_key(r['Company Name']), norm(r['Job Title'])) for r in reader]
        with sync_playwright() as playwright:
            browser = playwright.chromium.connect_over_cdp('http://127.0.0.1:9223')
            if not browser.contexts:
                raise ScanStop(3, 'ABORT: Chrome has no context')
            context = browser.contexts[0]
            page, detail = context.new_page(), context.new_page()
            try:
                visit(page, 'https://app.joinhandshake.com/stu/postings')
                if not re.search(r'/stu/postings|/job-search', urlsplit(page.url).path):
                    raise ScanStop(3, 'ABORT: unrecognized search route')
                search_url = page.url
                first_pages = set()
                for keyword in KEYWORDS:
                    visit(page, search_url)
                    search = page.get_by_role('searchbox')
                    if search.count() != 1:
                        search = page.get_by_placeholder(re.compile(r'search.*(?:job|keyword)|job title|keywords', re.I))
                    if search.count() != 1 or not search.is_visible():
                        raise ScanStop(3, 'ABORT: search control not uniquely identified')
                    search.fill(keyword)
                    search.press('Enter')
                    pause()
                    check_login(page)
                    signatures = set()
                    for number in range(1, 101):
                        cards = read_cards(page)
                        # Scroll only visible result links to trigger lazy loading.
                        for _ in range(4):
                            links = page.locator('a[href*="/stu/postings/"], a[href*="/jobs/"]')
                            if links.count():
                                links.last.scroll_into_view_if_needed()
                                pause()
                            latest = read_cards(page)
                            if {c['id'] for c in latest} == {c['id'] for c in cards}:
                                break
                            cards = list({c['id']: c for c in cards + latest}.values())
                        if not cards:
                            raise ScanStop(3, f'ABORT: {keyword} page {number} returned 0 cards')
                        signature = tuple(sorted(c['id'] for c in cards))
                        if number == 1:
                            if signature in first_pages:
                                raise ScanStop(3, 'ABORT: different searches returned identical first pages; search application unverified')
                            first_pages.add(signature)
                        if signature in signatures:
                            raise ScanStop(3, 'ABORT: pagination repeated results')
                        signatures.add(signature)
                        log.append(f'{keyword} | page={number}: {len(cards)} cards')
                        print(log[-1], flush=True)
                        for card in cards:
                            if card['id'] in seen:
                                continue
                            seen.add(card['id'])
                            visit(detail, card['url'])
                            data, description = read_detail(detail)
                            row = dict(card, **data, region=region_of(data['location']), query=keyword)
                            # Closed banners can sit outside structured description data.
                            visible_text = detail.locator('body').inner_text()
                            reason = exclusion(row, description, agencies, applied)
                            if re.search(r'no longer accepting applications|(?:job|posting|position) (?:is |has )?(?:closed|expired|no longer available)|applications? closed', visible_text[:3000], re.I):
                                reason = 'closed/expired'
                            if not reason and row['deadline']:
                                try:
                                    if dt.date.fromisoformat(row['deadline'][:10]) < dt.date.today():
                                        reason = 'closed/expired deadline'
                                except ValueError:
                                    log.append(f'{card["id"]}: deadline format unverified')
                            if reason:
                                dropped.append((row, reason))
                            else:
                                rows.append(row)
                        write_outputs(out, stamp, rows, dropped, log, 'INCOMPLETE')
                        next_button = page.get_by_role('button', name=re.compile(r'^(?:next|next page)$', re.I))
                        if next_button.count() == 0:
                            log.append(f'{keyword}: no recognized Next control; pagination completeness unverified')
                            break
                        if next_button.count() != 1:
                            raise ScanStop(3, 'ABORT: ambiguous pagination')
                        if not next_button.is_enabled():
                            break
                        next_button.click()
                        pause()
                        check_login(page)
                    else:
                        raise ScanStop(3, 'ABORT: pagination safety limit reached')
                if dropped and all(reason == 'unreadable detail' for _, reason in dropped):
                    raise ScanStop(3, 'ABORT: no readable job details; layout unverified')
                status, code = 'COMPLETED (coverage limitations listed below)', 0
            finally:
                # Close only the two tabs owned by this invocation, not Chrome.
                for owned in (page, detail):
                    if owned and not owned.is_closed():
                        owned.close()
    except ScanStop as exc:
        status, code = str(exc), exc.code
    except Exception as exc:
        status, code = f'ABORT: {type(exc).__name__}: {exc}', 3
    log.append(status)
    write_outputs(out, stamp, rows, dropped, log, status)
    print(status, flush=True)
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output_directory', type=pathlib.Path)
    return run(parser.parse_args().output_directory)


if __name__ == '__main__':
    sys.exit(main())
