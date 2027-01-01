#!/usr/bin/env python3
"""Merge LinkedIn + Windows quant-radar output into the daily report.

Usage: merge_external.py [--date YYYY-MM-DD]
Reads (latest file wins) from /mnt/project-files/, job-search/linkedin/, job-search/windows/:
  linkedin_<date>*.md   lines: company | title | location | region | url   (already filtered upstream)
  new_<date>.md         radar output, "- company | title | location | url" under "## US/UK/SG/HK/CN/Boards"
Writes daily/今日新增_<date>_合并.md. Every listed row is deduped against simplify_applied.csv;
every dropped row is logged with a reason. Nothing is hand-picked.
"""
import argparse, csv, glob, os, re, sys, datetime, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_jobs as FJ  # same title filter as the daily script scan

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
JS = f'{ROOT}/job-search'
REG = {'US': '美国', 'UK': '英国', 'SG': '新加坡', 'HK': '香港', 'CN': '内地'}

RISK = re.compile(r'\brisk\b|compliance|audit|legal|credit risk', re.I)
PHD = re.compile(r'\bph\.?d\b|postdoc|doctora', re.I)
PHD_OK = re.compile(r'master|\bms\b|msc|bachelor|undergrad|mfe', re.I)
# target role families (radar rows only; LinkedIn rows were filtered upstream)
TARGET = re.compile(r'quant|strat|trad(er|ing)|sales\s*(and|&)\s*trading|research|systematic|macro|commodit|derivativ|portfolio|market[s ]|量化|交易|策略研究|商品', re.I)
NON_TARGET = re.compile(r'engineering|technology|software|developer|operations|controller|tax|treasury|internal audit|compliance|'
                        r'corporate|workplace|investment banking \||^investment banking|private (equity|investing|credit)|'
                        r'apprentice|executive office|regulatory|legal|human|marketing|wealth management, tax', re.I)


def find(pattern):
    c = []
    for d in (os.path.dirname(ROOT), ROOT, f'{JS}/linkedin', f'{JS}/windows'):
        c += glob.glob(f'{d}/{pattern}')
    match = re.fullmatch(r'(linkedin_|new_)([0-9-]{10})(.*)', pattern)
    if not c and match:
        prefix, day, suffix = match.groups()
        for directory in (os.path.dirname(ROOT), ROOT, f'{JS}/linkedin', f'{JS}/windows'):
            for file in glob.glob(f'{directory}/{prefix}????-??-??{suffix}'):
                stamp = os.path.basename(file)[len(prefix):len(prefix)+10]
                if re.fullmatch(r'\d{4}-\d{2}-\d{2}', stamp) and stamp < day:
                    c.append(file)
    return max(c, key=lambda f: (os.path.basename(f).split('_')[1][:10], os.path.getmtime(f))) if c else None


def browser_rows(day):
    path = f'{JS}/browser/browser_{day}.json'
    if not os.path.exists(path):
        return [], None
    with open(path, encoding='utf-8') as handle:
        payload = json.load(handle)
    if payload.get('browser') != 'iab' or payload.get('date') != day:
        raise ValueError('Browser export identity/date mismatch')
    return payload['rows'], payload


def applied_text():
    return open(f'{JS}/simplify_applied.csv', encoding='utf-8', errors='ignore').read().lower()


def _norm(t):
    t = re.sub(r'\(\d{5,}\)|\b\d{5,}\b|\b2027\b|summer|internship|intern', ' ', t.lower())
    return set(re.findall(r'[a-z]{3,}', t))


def applied_pairs():
    out = []
    with open(f'{JS}/simplify_applied.csv', encoding='utf-8', errors='ignore') as f:
        for row in csv.reader(f):
            if len(row) > 2:
                out.append((row[1].lower().strip(), _norm(row[0])))
    return out


PAIRS = None
LEVEL = {'analyst', 'associate', 'senior', 'junior', 'graduate', 'graduates', 'director', 'vice'}


def applied_hit(app, company, title, url):
    global PAIRS
    if PAIRS is None:
        PAIRS = applied_pairs()
    c, tn = company.lower().strip(), _norm(title)
    for pc, pt in PAIRS:
        if pc and (pc == c or pc in c or c in pc) and tn and pt and len(tn & pt) / len(tn | pt) >= 0.8 and (tn & LEVEL) == (pt & LEVEL):
            return True
    m = re.search(r'roles/(\d+)', url) or re.search(r'view/(\d+)', url) or re.search(r'/jobs/(\d+)', url)
    if m and m.group(1) in app:
        return True
    return False


def region(loc, hint=''):
    s = (hint + ' ' + loc).lower()
    for k, ks in (('SG', ('singapore',)), ('HK', ('hong kong',)), ('CN', ('china', 'shanghai', 'beijing', 'shenzhen')),
                  ('UK', ('london', 'united kingdom', 'england', ' uk')), ('US', ('united states', ', ny', ', ca', 'new york', 'chicago', ', tx', ', il', ', ma', ', fl', ', ut'))):
        if any(x in s for x in ks):
            return k
    return 'US'


def parse_linkedin(path):
    rows = []
    for l in open(path, encoding='utf-8'):
        p = [x.strip() for x in l.split(' | ')]
        if len(p) == 5 and p[4].startswith('http'):
            rows.append(dict(src='LinkedIn', company=p[0], title=p[1], loc=p[2], reg=p[3] if p[3] in REG else region(p[2]), url=p[4]))
    return rows


def parse_radar(path):
    rows, sec = [], ''
    for l in open(path, encoding='utf-8'):
        if l.startswith('## '):
            sec = l[3:].split()[0]
            continue
        if not l.startswith('- ') or ' | ' not in l:
            continue
        p = [x.strip() for x in l[2:].split(' | ')]
        url = p[-1]
        if not url.startswith('http'):
            continue
        loc, company = p[-2], p[0]
        title = ' | '.join(p[1:-2])
        reg = sec if sec in REG else region(loc, title)
        if company.startswith('[') and ']' in company:  # [JobsDB] etc.
            src, company = 'Boards' + company[:company.index(']') + 1], company[company.index(']') + 1:].strip()
        else:
            src = 'radar'
        rows.append(dict(src=src, company=company, title=title, loc=loc, reg=reg, url=url))
    return rows


SENIOR = re.compile(r'\bAVP\b|assistant vice president|\bVP\b|vice president|\bdirector\b|managing director|head of|\bprincipal\b', re.I)


def keep(r):
    t = r['title']
    if re.search(r'\bavp\b|assistant vice president|\bmd\b|\bsenior\b|\bsr\b|\bmanager\b|\blead\b|\bhead\b|\bprincipal\b|\bvp\b|vice president|director', t, re.I):
        return False, 'AVP及以上或资深岗位'
    if FJ.S2028.search(t) and not re.search(r'\b2027\b', t):
        return False, '2028暑期项目(Ling不要)'
    if SENIOR.search(t) and not re.search(r'summer|intern|graduate|campus|analyst program', t, re.I):
        return False, 'AVP及以上级别(AVP/VP/Director/MD/Head/Principal，Ling不要)'
    if PHD.search(t) and not PHD_OK.search(t):
        return False, 'PhD-only'
    if RISK.search(t):
        return False, 'risk/合规/审计类(Ling不考虑)'
    if r['src'] in ('LinkedIn', 'Handshake'):
        if re.search(r'supply chain|solution engineer|dmpk|pharmacology|clinical|funded|day trader|\bforex\b|\bcrypto\b.*\b(trader|bot)\b|trading coach|sports', t, re.I):
            return False, '领英：非目标岗位(Funded Trader/外汇/体育等)'
        why = FJ.title_reason(t)  # 排除词 / 标题不属于目标岗位类型 / risk / PhD-only，与脚本扫描同一套标题过滤
        if why.startswith('标题不属于') and re.search(r'\bquant(?:itative)?\b|\btrad(?:er|ing)\b|\bstrats?\b|\bstrategist\b', t, re.I) and not FJ.HARD_EXCLUDE.search(t):
            why = ''  # 带 quant/trader/strats 且无排除词的领英标题（如 Quantitative Intern、Quant Summer Analyst）保留
        if why:
            return False, '领英：' + why
        return True, ''
    if NON_TARGET.search(t) and not re.search(r'quant|strat|trad', t, re.I):
        return False, '岗位类型不属于目标(工程/运营/IB/审计/合规等)'
    if not TARGET.search(t):
        return False, '标题不属于目标岗位类型'
    return True, ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', default=datetime.date.today().isoformat())
    a = ap.parse_args()
    li, rd = find(f'linkedin_{a.date}*.md'), find(f'new_{a.date}.md')
    app = applied_text()
    review_path = f'{JS}/daily/review_{a.date}.json'
    reviews = json.load(open(review_path, encoding='utf-8')) if os.path.exists(review_path) else {}
    live_browser, browser_health = browser_rows(a.date)
    rows = live_browser + (parse_linkedin(li) if li else []) + (parse_radar(rd) if rd else [])
    listed, dropped, seen = [], [], set()
    for r in rows:
        if r['url'] in seen:
            dropped.append((r, '重复(同链接)')); continue
        seen.add(r['url'])
        review = reviews.get(r['url'], reviews.get(FJ.canonical_url(r['url']), {}))
        if review.get('decision') == 'exclude':
            dropped.append((r, review.get('note', '正文核对不符'))); continue
        ok, why = keep(r)
        if not ok:
            dropped.append((r, why)); continue
        if applied_hit(app, r['company'], r['title'], r['url']):
            dropped.append((r, '已在Simplify投过')); continue
        listed.append(r)
    out = [f'# 今日新增岗位 {a.date}（领英 + radar 合并，脚本生成）', '']
    for k in ('US', 'UK', 'SG', 'HK', 'CN'):
        rs = [r for r in listed if r['reg'] == k]
        out += [f'## {REG[k]}（{len(rs)}）', ''] + ([f"- **{r['company']}** [{r['src']}]: [{r['title']}]({r['url']}) · {r['loc']}" for r in rs] or ['- 今天无']) + ['']
    cnt = {}
    for r, why in dropped:
        cnt[(r['src'], why)] = cnt.get((r['src'], why), 0) + 1
    out += ['## 扫描日志', '',
            f"- 来源文件：领英 {os.path.basename(li) if li else '无'}；radar {os.path.basename(rd) if rd else '无'}",
            f'- 读入 {len(rows)} 条，列出 {len(listed)} 条，去掉 {len(dropped)} 条。',
            '- 脚本扫描(Simplify/vanshb03/NUFT)的部分见同日 今日新增_<日期>.md。', '', '去掉的原因计数：']
    out += [f'  - {s} | {w}: {n} 条' for (s, w), n in sorted(cnt.items())]
    out += ['', '去掉的每一条：'] + [f"- [{r['src']}] {r['company']} | {r['title']} | {r['loc']} | 原因：{w}" for r, w in dropped]
    path = f'{JS}/daily/今日新增_{a.date}_合并.md'
    open(path, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print(path, 'listed', len(listed), 'dropped', len(dropped))


if __name__ == '__main__':
    main()
