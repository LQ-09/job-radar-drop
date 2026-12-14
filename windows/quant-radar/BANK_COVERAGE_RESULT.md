# Bank coverage verification

Live verification: 2026-11-07 (Asia/Shanghai). 17 firms have verified registry hints and `status: ok`: 16 newly resolved banks plus Mizuho, whose cache was already correct. All 21 active priority-1 firms were investigated; Credit Suisse was skipped as requested. Five priority-1 firms remain unresolved. No full daily run, notifications, commit, push or PR.

Counts are distinct posting URLs per firm, combined across its specs. "Intern-like" means a whole-word title/employment-type match for intern/internship, graduate, 2027, summer, apprentice, trainee, stage or stagiaire. These are coverage counts, not the downstream quant/geography/2027 eligibility filter. Keyword searches can match descriptions, so many returned jobs are not intern-like. Counts are a point-in-time snapshot.

| Firm | Status | Spec(s) | Postings | Intern-like | Note |
|---|---|---|---:|---:|---|
| Goldman Sachs | fixed | `gs:CAMPUS` | 191 | 187 | Higher public GraphQL, CAMPUS only; includes 2027 programmes. |
| UBS | fixed | `brassring:jobs.ubs.com/25008/5131` | 86 | 84 | Public BrassRing student board (partner 25008/site 5131); no login/session token. Date is last-updated, not necessarily original posting date. |
| BNP Paribas | not feasible | - | 0 verified | - | Official job-search page returned HTTP 403 Access Denied. No bypass attempted. |
| Societe Generale | not feasible | - | 0 verified | - | Careers HTML exposes five featured jobs, not full coverage. Full search uses Quantum with a bearer-token exchange; unauthenticated listing was not verified. No source registered. |
| Nomura | fixed | `successfactors:careers.nomura.com`<br>`talnet:https://nomuracampus.tal.net/vx/lang-en-GB/mobile-0/appcentre-ext/brand-4/candidate/jobboard/vacancy/1/adv/` | 518 | 23 | SuccessFactors professional board plus separate Oleeo campus board (23 campus roles). |
| Wells Fargo | fixed | `workday:wf/WellsFargoJobs/wd1#internship`<br>`workday:wf/WellsFargoJobs/wd1#2027` | 44 | 9 | Exact tenant wf; internship and 2027 searches, deduplicated by URL. |
| Standard Chartered | fixed | `successfactors:jobs.standardchartered.com/en_GB#intern` | 746 | 52 | Unified SuccessFactors JSON; intern search also matches descriptions/internal roles. Seven records lack a location in the listing response. |
| Macquarie Group | fixed | `avature:https://recruitment.macquarie.com/en_US/careers` | 360 | 4 | Avature SearchJobs; location and posted date parsed from cards. |
| RBC Capital Markets | fixed | `workday:rbc/RBCGLOBAL1/wd3#internship`<br>`workday:rbc/RBCGLOBAL1/wd3#2027` | 74 | 22 | RBC group-wide board, including capital-markets roles; not restricted to the Capital Markets subsidiary. Internship + 2027 searches. |
| Jefferies | fixed | `oracle:hdid.fa.us2.oraclecloud.com/CX_1`<br>`talnet:https://jefferies.tal.net/vx/lang-en-GB/mobile-0/appcentre-ext/brand-4/candidate/jobboard/vacancy/2/adv/` | 247 | 82 | Oracle professional board plus Oleeo campus board (83 roles across two pages), including 2027 Quant Masters Summer Programme. |
| Natixis | not feasible | - | 0 verified | - | SPA publishes /wp-json/bpce/v1/search/jobs. POST returned HTTP 405; GET returned the HTML shell. No usable listing verified. |
| Credit Agricole CIB | fixed | `talentsoft:jobs.ca-cib.com` | 296 | 104 | Talentsoft, all three result pages; Stage employment type included in intern-like count. |
| SMBC Nikko | not feasible | - | 0 verified | - | Japan recruitment page returned 403; regional URLs returned 404/TLS failure. SMBC group board exists, but Nikko-specific attribution was not established; no group-wide feed assigned to Nikko. |
| NatWest Group | not feasible | - | 0 verified | - | Both careers home and /search/jobs returned HTTP 403 with a Cloudflare challenge. No bypass attempted. |
| BNY | fixed | `oracle:eofe.fa.us2.oraclecloud.com/BNY-Careers` | 1284 | 107 | Oracle board, paginated; includes 2027 internships and graduate programmes. |
| ING | fixed | `workday:ing/ICSGBLCOR/wd3#internship`<br>`workday:ing/ICSGBLCOR/wd3#graduate` | 58 | 46 | Exact ICSGBLCOR Workday site; internship + graduate searches. |
| Santander | fixed | `workday:santander/SantanderCareers/wd3#internship`<br>`workday:santander/SantanderCareers/wd3#graduate` | 16 | 4 | Exact SantanderCareers site; internship + graduate searches. |
| Scotiabank | fixed | `successfactors:jobs.scotiabank.com#intern` | 836 | 43 | SuccessFactors HTML, paginated; broad intern search includes description matches. |
| Lazard | fixed | `oracle:icbpjb.fa.ocs.oraclecloud.com/CX_2` | 75 | 75 | Current Oracle student board; old Oleeo boards report no active opportunities. |
| Evercore | fixed | `talnet:https://evercore.tal.net/vx/lang-en-GB/mobile-0/appcentre-ext/brand-6/candidate/jobboard/vacancy/2/adv/` | 34 | 34 | Oleeo student jobs, not events; details supply location. Application deadlines are not treated as posted dates. |
| Mizuho | fixed | `workday:mizuho/mizuhoamericas/wd1` | 116 | 1 | Already in registry and already ok in cache. Reverified Americas board; replaced vague registry hint with exact cached spec. |
| Credit Suisse | not attempted | - | ? | - | Skipped as requested. |
| BBVA | fixed | `workday:bbva/BBVA/wd3#internship` | 7 | 7 | Priority 2: exact Workday BBVA site; internship search. |

`not feasible` means no working source was verified within this pass and these constraints; it does not assert that future public integration is impossible.

Other unresolved bank firms:

| Firm | Status | Spec(s) | Postings | Intern-like | Note |
|---|---|---|---:|---:|---|
| Rabobank | not attempted | - | ? | - | Careers-page reconnaissance: HTTP 403. No adapter verification. |
| ABN AMRO | not attempted | - | ? | - | Careers page reachable; endpoint implementation not attempted. |
| Daiwa Securities | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| SEB | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Danske Bank | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Commerzbank | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Intesa Sanpaolo | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Mediobanca | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Pictet | not attempted | - | ? | - | Published legacy SuccessFactors link uses company=banquepict; legacy endpoint integration not attempted. |
| OCBC | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Maybank | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| CIMB | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| CICC | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| CITIC Securities | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Huatai Securities | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Guotai Junan | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Itau BBA | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Cantor Fitzgerald | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| BGC Group | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Oppenheimer & Co. | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Piper Sandler | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Raymond James | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Robert W. Baird | not attempted | - | ? | - | Careers page fetched; no concrete ATS endpoint verified. |
| Houlihan Lokey | not attempted | - | ? | - | Careers page fetched; no concrete ATS endpoint verified. |
| Perella Weinberg Partners | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Rothschild & Co | not attempted | - | ? | - | Careers page reachable; endpoint implementation not attempted. |
| Citizens Financial Group | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Fifth Third Bank | not attempted | - | ? | - | Careers page fetched; no concrete ATS endpoint verified. |
| Regions Financial | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Handelsbanken | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Banco Sabadell | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| AIB | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Bank of Ireland | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Bank of China | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| ICBC | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| China Construction Bank | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Mirae Asset Securities | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Monex Group | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Emirates NBD | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| First Abu Dhabi Bank | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Qatar National Bank | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| China Galaxy Securities | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| CMB International | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| ICBC International | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| China Securities (CSC) | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| GF Securities | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Guosen Securities | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Everbright Securities | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Orient Securities | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Shenwan Hongyuan | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Founder Securities | not attempted | - | ? | - | Not reached in priority-2 implementation. |
| Zhongtai Securities | not attempted | - | ? | - | Not reached in priority-2 implementation. |

Unresolved prop/fund firms were not attempted; the pass concentrated on the priority banks.

Files changed:

- `radar/sources.py`: six adapters (`gs`, `brassring`, `talnet`, `successfactors`, `avature`, `talentsoft`); bounded pagination and duplicate-page guards; Workday site-suffix URL fix; BrassRing date format.
- `build_registry.py`: verified hints for 17 firms, replacing incorrect/vague hints.
- `firms.yaml`: corresponding ATS hints only; unrelated curated metadata preserved.
- `data/resolved.json`: only those 17 entries changed relative to the pre-task working copy; existing unrelated uncommitted cache edits preserved.
- `requirements.txt`: adds `beautifulsoup4>=4.12`.
- `tests/test_bank_sources.py` and `tests/fixtures/{gs_campus,brassring,successfactors_unified}.json`: offline parsing, pagination, failure and Workday URL tests.
- `BANK_COVERAGE_RESULT.md`: this report, including rerun script.

Validation:

```text
python -m pytest -q tests
....................                                                     [100%]
20 passed in 0.18s

python tests/test_pipeline.py  # existing offline check, PYTHONUTF8=1
all checks passed
```

Tests ran with the repository virtual environment. Pytest and BeautifulSoup were installed there. The first standalone legacy check hit Windows GBK decoding; rerunning with `PYTHONUTF8=1` passed. Its temporary output stayed inside the repo. The daily pipeline was not run.

Review:

- The existing generator produces 794 firms, while the curated YAML contains 641 and additional exclusions/corrections. Wholesale regeneration would regress unrelated sources. I ran the generator and applied only its verified ATS fields for the 17 firms to the existing YAML. Reconcile the pre-existing generator/YAML drift before any future wholesale overwrite.
- Coverage is deliberately scoped: GS/UBS/Lazard campus boards; Mizuho Americas; large Workday boards use keyword searches; RBC includes other RBC businesses. Dates absent from listing/detail metadata remain null. Oleeo deadlines and Goldman programme start dates are not posting dates.
- New JSON/HTML listing adapters cap at 2,000 jobs (Workday retains its existing 600 cap); Oleeo caps at 200 jobs/10 pages because it also fetches one detail page per job. Existing Oracle pagination remains unchanged. All calls use the shared timeout/throttling layer and `fetch_source` exception boundary.
- Protected owner files (`daily_digest.py`, `run_daily.bat`, `data/jobs.json`, `data/last_run.json`) were not modified by this task. No credentials, login, CAPTCHA solving or bot-protection bypass was used.

Endpoint discovery references: [UBS public search](https://jobs.ubs.com/TGnewUI/Search/Home/Home?partnerid=25008&siteid=5131), [Nomura application page](https://www.nomura.com/careers/early-careers/apply-to-nomura/), [Jefferies student page](https://www.jefferies.com/careers/students-and-graduates/), [Lazard current jobs](https://www.lazard.com/careers/jobs). Counts above came from live `fetch_source` calls, not search-engine snippets.

Rerun verification from the repo root (read-only network calls; no pipeline writes):

```python
import re
from pathlib import Path
import yaml
from radar.sources import fetch_source

FIXED = ('Goldman Sachs', 'UBS', 'Nomura', 'Wells Fargo', 'Standard Chartered', 'Macquarie Group', 'RBC Capital Markets', 'Jefferies', 'Credit Agricole CIB', 'BNY', 'ING', 'Santander', 'Scotiabank', 'Lazard', 'Evercore', 'Mizuho', 'BBVA')
intern_like = re.compile(
    r"(intern(?:ship)?s?|graduates?|2027|summer|apprentice\w*|trainee\w*|stage|stagiaire\w*)",
    re.I,
)
firms = yaml.safe_load(Path("firms.yaml").read_text(encoding="utf-8"))["firms"]
for firm in firms:
    if firm["name"] not in FIXED:
        continue
    for spec in firm["ats"]:
        jobs = fetch_source(spec)
        matches = [j for j in jobs if intern_like.search(
            j["title"] + " " + j.get("employment_type", ""))]
        sample = (matches or jobs or [{}])[0]
        print(f"{firm['name']} | {spec} | {len(jobs)} | {len(matches)} | "
              f"{sample.get('title', 'NO POSTINGS')} {sample.get('url', '')}")
```

Verified sample postings:

- Goldman Sachs: [2027 | Americas | Santiago | Investment Banking | Seasonal/Off Cycle Internship](https://higher.gs.com/roles/182547_GS_CAMPUS)
- UBS: [Chartered Accountant (CA) Global Research Internship - Mumbai](https://jobs.ubs.com/TGnewUI/Search/home/HomeWithPreLoad?partnerid=25008&siteid=5131&PageType=JobDetails&jobid=353570)
- Nomura: [2027 - Nomura Greentech - Investment Banking Off-Cycle Internship - Zurich](https://nomuracampus.tal.net/vx/lang-en-GB/mobile-0/appcentre-1/brand-4/candidate/so/pm/1/pl/1/opp/1431-2027-Nomura-Greentech-Investment-Banking-Off-Cycle-Internship-Zurich/en-GB)
- Wells Fargo: [Technology Internship Program](https://wf.wd1.myworkdayjobs.com/WellsFargoJobs/job/CITY-OF-LONDON/Technology-Internship-Program_R-581607)
- Standard Chartered: [Markets Intern US 2027](https://jobs.standardchartered.com/job/Markets-Intern-US-2027/61049-en_GB)
- Macquarie Group: [2027 Summer Internship Program](https://recruitment.macquarie.com/en_US/careers/JobDetail?jobId=24985)
- RBC Capital Markets: [2028 Global Markets Summer Associate, Equity Research](https://rbc.wd3.myworkdayjobs.com/RBCGLOBAL1/job/New-York-New-York-United-States-of-America/XMLNAME-2028-Global-Markets-Summer-Associate--Equity-Research_R-0000191769)
- Jefferies: [2027 Summer Analyst Program - Investment Banking - Hong Kong](https://jefferies.tal.net/vx/lang-en-GB/mobile-0/appcentre-1/brand-4/candidate/so/pm/1/pl/2/opp/1814-2027-Summer-Analyst-Program-Investment-Banking-Hong-Kong/en-GB)
- Credit Agricole CIB: [Assistant(e) Projets Transverses H/F](https://jobs.ca-cib.com/offre-de-emploi/emploi-assistant-e-projets-transverses-h-f_117271.aspx)
- BNY: [2027 BNY Summer Internship Program - Credit & Lending - Dublin](https://eofe.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/BNY-Careers/job/83684)
- ING: [(Sec) Financial Markets Sales Intern - 2027 1H](https://ing.wd3.myworkdayjobs.com/ICSGBLCOR/job/Seoul/XMLNAME--Sec--Financial-Markets-Sales-Intern---2027-1H_REQ-10124316)
- Santander: [Candidatura Spontanea per Internship | Santander Consumer Italia](https://santander.wd3.myworkdayjobs.com/SantanderCareers/job/TORINO/Tirocinio-Servizi-di-Sede---Santander-Consumer-Bank_Req0843024)
- Scotiabank: [2027 Corporate Banking Summer Internship, New York City](https://jobs.scotiabank.com/job/New-York-City-2027-Corporate-Banking-Summer-Internship%2C-New-York-City-NY-10001/605953917/)
- Lazard: [2028 Summer Analyst - Houston Power, Energy & Infrastructure](https://icbpjb.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_2/job/6730)
- Evercore: [2027 Graduate Programme - Real Estate Strategic Advisory (RESA), Frankfurt](https://evercore.tal.net/vx/lang-en-GB/mobile-0/appcentre-1/brand-6/candidate/so/pm/1/pl/2/opp/3420-2027-Graduate-Programme-Real-Estate-Strategic-Advisory-RESA-Frankfurt/en-GB)
- Mizuho: [Mizuho | Greenhill – Intern – Frankfurt (Q3 / Q4 2027)](https://mizuho.wd1.myworkdayjobs.com/mizuhoamericas/job/Germany---Frankfurt/Mizuho---Greenhill---Intern---Frankfurt--Q3---Q4-2027-_R7524)
- BBVA: [Summer Internship – Corporate & Investment Banking (Industry Coverage)](https://bbva.wd3.myworkdayjobs.com/BBVA/job/CORSO-VITTORIO-EMANUELE-II-9-20122-MILAN---ITALIA/Summer-Internship---Corporate---Investment-Banking--Industry-Coverage-_JR00119243)
