#!/bin/sh
# Refresh the repo copy from the live Claude project shared folder (run in the cloud daily session).
set -e
S=${JOB_RADAR_PROJECT_ROOT:-/mnt/project-files}; D="$(dirname "$0")"
if [ ! -d "$S/job-search" ]; then
    echo "Working directly in repository cloud/; no external project mirror to copy."
    exit 0
fi
cp $S/ats_boards.json $S/ats_boards_v2.json $S/workday_boards.json $S/agencies.txt "$D/"
cp $S/job-search/companies.json $S/job-search/simplify_applied.csv $S/job-search/jobs.csv $S/job-search/manual_watch.md $S/job-search/README.md $S/job-search/.rotation.json $S/job-search/.radar_firms.json "$D/job-search/"
cp $S/job-search/scripts/fetch_jobs.py $S/job-search/scripts/merge_external.py $S/job-search/scripts/finalize_daily.py "$D/job-search/scripts/"
