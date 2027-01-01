"""Offline regression checks against the real, bounded in-app browser sample."""
import csv
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import fetch_jobs as F
import merge_external as M
import ingest_browser as B
import finalize_daily as D

REPO = Path(__file__).resolve().parents[3]
DAY = '2026-12-29'


class BrowserPipelineTests(unittest.TestCase):
    def test_verified_label_does_not_shift_company(self):
        row = B.normalize(dict(id='123', lines=['Selected, Quant Research Intern',
            'Quant Research Intern (Verified job)', 'Quant Research Intern', 'Example Capital',
            'New York, NY', 'Posted 1 hour ago']), 'LinkedIn')
        self.assertEqual((row['company'], row['title']), ('Example Capital', 'Quant Research Intern'))

    def test_associate_and_non_target_titles(self):
        self.assertTrue(M.keep(dict(src='Handshake', title='Quantitative Research Associate'))[0])
        self.assertFalse(M.keep(dict(src='Handshake', title='Administrative Associate 3'))[0])
        self.assertFalse(M.keep(dict(src='LinkedIn', title='Summer Associate Internship (Credit Risk Analyst)'))[0])
        self.assertFalse(M.keep(dict(src='LinkedIn', title='Quantitative Research VP'))[0])
        for title in ('Strategist', 'Fixed Income Division - Associate, Structured Rates Options Strategist (London)', 'Quantitative Strategist'):
            self.assertTrue(F.role_ok(title), title)
            for source in ('LinkedIn', 'Handshake', 'radar'):
                self.assertTrue(M.keep(dict(src=source, title=title))[0], (source, title))
        for title in ('Senior Strategist', 'Risk Strategist', 'VP Strategist', 'PhD-only Strategist'):
            self.assertFalse(F.role_ok(title), title)
            self.assertFalse(M.keep(dict(src='LinkedIn', title=title))[0], title)
        self.assertNotEqual(D.identity(dict(company='Schonfeld', title='Strategist', region='HK')),
                            D.identity(dict(company='Schonfeld', title='Strategist', region='SG')))

    def test_unknown_age_and_reposts_fail_closed(self):
        for value in ('Under 10 applicants', '', '3d ago', 'Reposted 2 hours ago'):
            self.assertFalse(B.fresh(value), value)
        self.assertTrue(B.fresh('Posted 30 minutes ago'))
        self.assertTrue(B.fresh('2d ago'))

    def test_only_official_links_and_identity_parameters(self):
        self.assertEqual(D.official('https://www.linkedin.com/jobs/view/123', True), '')
        self.assertEqual(D.official('https://app.joinhandshake.com/job-search/123', True), '')
        url = 'https://recruiting.ultipro.com/BRO/OpportunityDetail?opportunityId=abc&source=LinkedIn'
        self.assertIn('opportunityId=abc', D.official(url, True))
        self.assertNotIn('source=', D.official(url, True))

    def test_real_sample_import_finalize_repeat_and_sent_dedupe(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            scripts = repo / 'cloud/job-search/scripts'
            scripts.mkdir(parents=True)
            for name in ('fetch_jobs.py','merge_external.py','finalize_daily.py','ingest_browser.py'):
                shutil.copy2(Path(__file__).parent / name, scripts / name)
            root = scripts.parent
            for name in ('jobs.csv','simplify_applied.csv','sent_history.json'):
                shutil.copy2(Path(F.ROOT) / name, root / name)
            # The live sent history may already include this old sample. Isolate
            # the fixture so the synthetic receipt test is deterministic.
            (root / 'sent_history.json').write_text('[]', encoding='utf-8')
            (root / 'daily').mkdir()
            shutil.copy2(Path(F.ROOT) / f'daily/review_{DAY}.json', root / f'daily/review_{DAY}.json')
            sample = REPO / f'daily/browser_smoke_input_{DAY}.json'
            def run(name, *args):
                result = subprocess.run([sys.executable,'-X','utf8',str(scripts / name),*args],
                                        capture_output=True, text=True, encoding='utf-8')
                self.assertEqual(result.returncode, 0, result.stderr)
                return result.stdout
            result = json.loads(run('ingest_browser.py', str(sample), '--date', DAY))
            self.assertEqual((result['read'], result['candidates'], result['pending']), (75, 2, 0))
            before = (root / 'filtered_log.csv').read_bytes()
            run('ingest_browser.py', str(sample), '--date', DAY)
            self.assertEqual(before, (root / 'filtered_log.csv').read_bytes())
            run('merge_external.py', '--date', DAY)
            result = json.loads(run('finalize_daily.py', '--date', DAY))
            self.assertEqual(result['listed'], 1)
            email = (repo / f'daily/email_{DAY}.txt').read_text(encoding='utf-8')
            rows = list(csv.DictReader(io.StringIO(email)))
            self.assertEqual(rows[0]['job_id'], 'INTER005961')
            self.assertIn('opportunityId=', rows[0]['official_apply_url'])
            self.assertEqual(len(rows[0]), 10)
            # Synthetic receipt exists ONLY in this isolated temporary test tree.
            history_path = root / 'sent_history.json'
            history = json.loads(history_path.read_text(encoding='utf-8'))
            history.append(dict(message_id='SYNTHETIC_TEST_ONLY', date=DAY, csv=email))
            history_path.write_text(json.dumps(history), encoding='utf-8')
            result = json.loads(run('finalize_daily.py', '--date', DAY))
            self.assertEqual(result['listed'], 0)
            self.assertEqual((repo / f'daily/email_{DAY}.txt').read_text(encoding='utf-8'), 'Incomplete scan - do not send')
            queue = json.loads((root / 'pending_review.json').read_text(encoding='utf-8'))
            self.assertTrue(queue, 'unreviewed posting must survive')
            old_ids = {r['id'] for r in queue}
            run('finalize_daily.py', '--date', '2026-12-30', '--prepare-review')
            self.assertTrue(old_ids & {r['id'] for r in json.loads((root / 'pending_review.json').read_text(encoding='utf-8'))})


if __name__ == '__main__':
    unittest.main()
