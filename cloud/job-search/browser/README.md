# In-app browser job scan

Use ChatGPT's connected in-app browser (`iab`), with visibility false. Do not
start Windows Chrome, attach to port 9223, or read/copy profile cookies.
Browser login and search must be verified on every scheduled run. A working
interactive session does not prove that a separate scheduled run shares it.

## Export and merge

1. Read visible job results through the browser's supported DOM/snapshot tools.
   For LinkedIn, verify the selected location and Past 2 days filter; read two
   pages per configured keyword/location. For Handshake, verify the search text
   and Newest jobs selection. Current cards are buttons/regions, not necessarily
   job links. Stop on login/checkpoint; never report a parser failure as zero jobs.
2. Export `{"browser":"iab","coverage_complete":false,"sources":[{"source":
   "LinkedIn","query":"...","status":"ok","successful_pages":2,"scanned_at":"ISO timestamp","rows":[...]}]}`. Each row has company, title,
   location and posted/age. LinkedIn rows also include the visible job ID; the
   importer can normalize raw `lines` and remove duplicate Verified job labels.
   Handshake rows need a job URL read from the selected detail page. No guessed IDs.
3. Only set coverage_complete=true after all configured searches/pages actually
   finish. A bounded smoke sample is always false. Preserve missing/failed sources,
   with real scan timestamps, successful page counts and actual error text.
   If no iab is assigned, use status blocked and 0 successful pages for both sites;
   never create or activate Windows Chrome instead.
4. Run `python -X utf8 cloud/job-search/scripts/ingest_browser.py INPUT.json
   --date YYYY-MM-DD`. The result is `browser/browser_<date>.json`, consumed by
   both merge_external.py and finalize_daily.py. Raw filtering decisions go to
   daily/browser_audit_<date>.json and filtered_log.csv.
5. Open each remaining candidate's detail and official employer/ATS page. Record
   a review keyed by the original LinkedIn/Handshake URL. `official_apply_url`
   stores the actual official link, preserving identity query parameters such as
   opportunityId. Unreviewed candidates stay withheld. Social-site URLs are never
   emitted as official application links, even if a review sets official=true.
6. Run merge_external.py and finalize_daily.py --prepare-review with the Beijing date;
   process the persistent pending_review.json and legacy recovery queue using fetch_review.py
   and official web searches, then finalize_daily.py without --prepare-review. Check Gmail
   Sent and sent_history.json before any authorized send. These scripts do not
   send messages. Do not create a sent receipt for a dry run.

## Current verified Handshake snapshot parser

The following pure function processes the actual DOM snapshot text; it performs
no browser access. Call it after the supported browser tool returns a fresh
snapshot. For candidates, click the observed card and read the detail URL.

```javascript
function handshakeCards(snapshot) {
  const blocks = snapshot.split(/\n(?=    - (?:region |'region ))/).slice(1);
  return blocks.map(block => {
    const values = [];
    for (const line of block.split('\n').slice(1)) {
      if (/^    - /.test(line)) break;
      const match = line.match(/^      - generic: (.*)$/)
        || line.match(/^      - generic ".*": (.*)$/)
        || line.match(/^      - 'generic .*': (.*)$/);
      if (match) values.push(match[1].replace(/^"(.*)"$/, '$1'));
    }
    return values.filter(value => value !== '∙');
  }).filter(values => values.length >= 5).map(values => ({
    company: values[0], title: values[1], meta: values[2],
    location: values[3], age: values[4]
  }));
}
```

Cards saying only "Under 10 applicants" have no confirmed publication age.
Do not substitute that badge for "New". Rows lacking an identity/link or a
confirmed recent date cannot silently enter the final report.

## Validation

`python -X utf8 cloud/job-search/scripts/test_browser_pipeline.py` runs offline.
It uses the real 75-card bounded sample, checks official CSV output, and adds a
synthetic sent receipt ONLY inside a temporary test tree to verify deduplication.
