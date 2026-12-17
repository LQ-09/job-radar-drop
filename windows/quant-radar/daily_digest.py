"""
Writes daily/new_YYYY-MM-DD.md: postings first seen since the previous digest,
2027-cycle intern / new-grad targets only, no "risk" titles, no PhD-only roles, grouped by region.
Run after `python -m radar.main`.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from radar.classify import is_phd_only

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "daily"
MARK = OUT / ".last_digest"

REGIONS = [
    ("US", r"\b(united states|usa|u\.s\.|new york|nyc|chicago|boston|austin|houston|miami|"
           r"san francisco|seattle|greenwich|stamford|philadelphia|bala cynwyd|"
           r"jersey city|princeton|dallas|charlotte|los angeles|denver|"
           r", (ny|il|ca|tx|ma|ct|fl|nj|pa|wa|co|nc)\b)"),
    ("UK", r"\b(united kingdom|london|uk\b|england|edinburgh|glasgow|manchester|belfast)"),
    ("SG", r"\bsingapore"),
    ("HK", r"\bhong kong"),
    ("CN", r"\b(china|shanghai|beijing|shenzhen|hangzhou|guangzhou|mainland)"),
]


def region_of(loc: str) -> str | None:
    for name, pat in REGIONS:
        if re.search(pat, loc or "", re.I):
            return name
    return None


def main() -> None:
    OUT.mkdir(exist_ok=True)
    now = datetime.now(timezone.utc)
    last = None
    if MARK.exists():
        try:
            last = datetime.fromisoformat(MARK.read_text().strip())
        except ValueError:
            last = None
    state = json.loads((ROOT / "data" / "jobs.json").read_text(encoding="utf-8"))
    jobs = state["jobs"].values() if isinstance(state["jobs"], dict) else state["jobs"]

    groups: dict[str, list[dict]] = {r: [] for r, _ in REGIONS}
    for j in jobs:
        if j.get("status") != "open" or not j.get("target"):
            continue
        if j.get("detection") == "baseline" or re.search(r"risk", j.get("title", ""), re.I):
            continue
        if is_phd_only(j.get("title", "")):
            continue
        seen = datetime.fromisoformat(j["first_seen"])
        if last and seen <= last:
            continue
        reg = region_of(j.get("location", ""))
        if reg:
            groups[reg].append(j)

    lines = [f"# New 2027 intern / new-grad postings — {now.astimezone():%Y-%m-%d}", "",
             f"Since {last.astimezone():%Y-%m-%d %H:%M} local." if last
             else "First digest: everything not already on the board at first sight.", ""]
    total = 0
    for reg, items in groups.items():
        lines.append(f"## {reg} ({len(items)})")
        for j in sorted(items, key=lambda x: (x["firm"], x["title"])):
            lines.append(f"- {j['firm']} | {j['title']} | {j['location']} | {j['url']}")
        if not items:
            lines.append("- none")
        lines.append("")
        total += len(items)

    bpath = ROOT / "data" / "boards_jobs.json"
    brows = []
    if bpath.exists():
        for b in json.loads(bpath.read_text(encoding="utf-8")).values():
            fs = datetime.fromisoformat(b["first_seen"])
            if not last or fs > last:
                brows.append(b)
    lines.append(f"## Boards: JobsDB / JobStreet / eFC ({len(brows)})")
    tag = lambda s: "eFC" if s.startswith("eFC") else s
    for b in sorted(brows, key=lambda x: (x["source"], x["company"], x["title"])):
        lines.append(f"- [{tag(b['source'])}] {b['company']} | {b['title']} | {b['location']} | {b['url']}")
    if not brows:
        lines.append("- none")
    lines.append("")
    total += len(brows)

    # LinkedIn 48h scan (job-search/windows/linkedin_<date>.csv), merged into the same digest.
    import csv
    seen_urls = {l.rsplit(" | ", 1)[-1] for l in lines if l.startswith("- ")}
    seen_ft = {tuple(p.strip().lower() for p in l[2:].split(" | ")[:2]) for l in lines if l.startswith("- ")}
    lpath = ROOT.parent / "job-search" / "windows" / f"linkedin_{now.astimezone():%Y-%m-%d}.csv"
    lrows = []
    if lpath.exists():
        for r in csv.DictReader(open(lpath, encoding="utf-8-sig")):
            if r["url"] in seen_urls or (r["company"].lower(), r["title"].lower()) in seen_ft:
                continue
            lrows.append(r)
    lnote = ""
    if not lpath.exists():
        lnote = " — scan not run today"
        llog = Path(os.environ.get("LOCALAPPDATA", "")) / "linkedin-scan" / "log.txt"
        tail = llog.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-1:] if llog.exists() else []
        if tail and "check/" in tail[0]:
            lnote = " — BLOCKED: LinkedIn checkpoint (log in / verify in the scan Chrome window)"
        elif tail and tail[0].startswith("ABORT"):
            lnote = f" — {tail[0][:160]}"
    lines.append(f"## LinkedIn 48h ({len(lrows)})" + lnote)
    for r in sorted(lrows, key=lambda x: (x["region"], x["company"], x["title"])):
        lines.append(f"- [{r['region']}] {r['company']} | {r['title']} | {r['location']} | {r['url']}")
    if not lrows:
        lines.append("- none")
    lines.append("")
    total += len(lrows)

    seen_ft |= {(r["company"].lower(), r["title"].lower()) for r in lrows}
    hdir = ROOT.parent / "job-search" / "handshake"
    hpath = hdir / f"handshake_{now.astimezone():%Y-%m-%d}.csv"
    hmd = hpath.with_suffix(".md")
    hstatus = hmd.read_text(encoding="utf-8").splitlines()[0] if hmd.exists() else ""
    hrows = []
    if hpath.exists():
        for r in csv.DictReader(open(hpath, encoding="utf-8-sig")):
            if (r["company"].lower(), r["title"].lower()) not in seen_ft:
                hrows.append(r)
    note = "" if hpath.exists() else " — scan not run today"
    if hstatus and not hstatus.startswith("Status: OK"):
        note = f" — {hstatus}"
    lines.append(f"## Handshake 48h ({len(hrows)})" + note)
    for r in sorted(hrows, key=lambda x: (x["region"], x["company"], x["title"])):
        lines.append(f"- [{r['region']}] {r['company']} | {r['title']} | {r['meta']} | {r['location']} | {r['url']}")
    if not hrows:
        lines.append("- none")
    lines.append("")
    total += len(hrows)

    path = OUT / f"new_{now.astimezone():%Y-%m-%d}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    MARK.write_text(now.isoformat())
    print(f"wrote {path} ({total} postings)")


if __name__ == "__main__":
    main()
