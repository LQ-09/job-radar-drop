"""Offline regression tests; also runnable with python tests_linkedin.py."""
import contextlib
import csv
import io
import pathlib
import runpy
import sys
import tempfile
import unittest
import types
from unittest.mock import Mock, patch

from linkedin_common import EXCLUDE, LoginRequired, read_page

HERE = pathlib.Path(__file__).resolve().parent


class LinkedInTests(unittest.TestCase):
    def test_title_rules(self):
        for title in ('AVP', 'Assistant Vice President', 'VP', 'Senior VP',
                      'Vice President', 'Director', 'Managing Director',
                      'Head of Trading', 'Principal'):
            self.assertTrue(EXCLUDE.search(title), title)
        for title in ('Senior Analyst', 'Analyst', 'Associate', 'Intern',
                      'Summer', 'Graduate', 'Entry Level', 'Manager', 'Lead'):
            self.assertFalse(EXCLUDE.search(title), title)

    def test_retry_extraction_and_original_url(self):
        page = Mock(url='https://www.linkedin.com/jobs/search/')
        extract = Mock(side_effect=[RuntimeError('Execution context was destroyed'),
                                    RuntimeError('navigation'), ['card']])
        with patch('linkedin_common.time.sleep') as sleep:
            self.assertEqual(read_page(page, 'original', extract), ['card'])
        self.assertEqual([c.args[0] for c in page.goto.call_args_list], ['original'] * 3)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [5, 10])

    def test_retry_goto_and_exhaustion(self):
        page = Mock(url='https://www.linkedin.com/jobs/search/')
        page.goto.side_effect = RuntimeError('timeout')
        with patch('linkedin_common.time.sleep'), self.assertRaises(RuntimeError):
            read_page(page, 'original', Mock())
        self.assertEqual(page.goto.call_count, 3)

    def test_login_not_retried(self):
        for url in ('https://www.linkedin.com/login', 'https://www.linkedin.com/authwall',
                    'https://www.linkedin.com/checkpoint/challenge'):
            page = Mock(url=url)
            with patch('linkedin_common.time.sleep') as sleep, self.assertRaises(LoginRequired):
                read_page(page, 'original', Mock())
            sleep.assert_not_called()

    def test_scan_partial_dump_and_empty_first_page(self):
        for empty in (False, True):
            with self.subTest(empty=empty), tempfile.TemporaryDirectory(dir=HERE) as tmp:
                page = Mock(url='https://www.linkedin.com/jobs/search/')
                cards = [dict(id=str(i), title='Senior Quant Analyst', company='Example',
                              location='NY', posted='today') for i in range(24)]
                reads = iter([None, [] if empty else cards])
                def evaluate(script):
                    if 'return Object.values' in script:
                        try:
                            return next(reads)
                        except StopIteration:
                            raise RuntimeError('Execution context was destroyed')
                # Feed does not evaluate; first search returns its cards.
                next(reads)
                page.evaluate.side_effect = evaluate
                playwright = Mock()
                playwright.chromium.connect_over_cdp.return_value.contexts = [Mock()]
                playwright.chromium.connect_over_cdp.return_value.contexts[0].new_page.return_value = page
                manager = Mock()
                manager.__enter__ = Mock(return_value=playwright)
                manager.__exit__ = Mock(return_value=False)
                module = types.ModuleType('playwright.sync_api')
                module.sync_playwright = Mock(return_value=manager)
                with patch.dict(sys.modules, {'playwright.sync_api': module}), \
                     patch.object(sys, 'argv', ['scan.py', tmp, 'United States', '--all', '--one']), \
                     patch('time.sleep'), contextlib.redirect_stdout(io.StringIO()), \
                     self.assertRaises(SystemExit) as error:
                    runpy.run_path(str(HERE / 'scan.py'))
                self.assertEqual(error.exception.code, 3 if empty else 5)
                output = next(pathlib.Path(tmp).glob('linkedin_full_*.csv'))
                with output.open(encoding='utf-8-sig') as fh:
                    self.assertEqual(len(list(csv.DictReader(fh))), 0 if empty else 24)

    def run_report(self, root, keep):
        out = root / 'out'; out.mkdir(exist_ok=True)
        desc = root / 'desc'; desc.mkdir(exist_ok=True)
        rows = []
        examples = [
            ('Senior Analyst Quant', 'One to four years of experience required.', 'Reposted'),
            ('Quant Analyst', '2-5 years of trading experience required.', ''),
            ('Quant Associate', '3 years of experience preferred.', ''),
            ('Quant Senior VP', '', ''),
            ('Quant Analyst', '', 'No longer accepting applications'),
            ('Quant Analyst', '', 'Reposted'),
        ]
        for i, (title, body, status) in enumerate(examples):
            rows.append(dict(id=str(i), title=title, company='Example', region='United States',
                             location='NY', posted='1 day ago', url=f'https://example.com/{i}'))
            apply = '' if i == 5 else 'Apply\n'
            (desc / f'{i}.txt').write_text(f'{status}\n{apply}About the job\n{body}', encoding='utf-8')
        raw = root / 'raw_2026-11-08.csv'
        with raw.open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader(); writer.writerows(rows)
        applied = root / 'applied.csv'; applied.write_text('Company Name,Job Title\n', encoding='utf-8')
        log = root / 'log.txt'; log.write_text(': 6 cards', encoding='utf-8')
        agencies = root / 'agencies.txt'; agencies.write_text('', encoding='utf-8')
        argv = ['report.py', str(raw), str(applied), str(log), str(out), str(agencies), str(desc)]
        if keep: argv.insert(1, '--keep-repost')
        with patch.object(sys, 'argv', argv), contextlib.redirect_stdout(io.StringIO()):
            result = runpy.run_path(str(HERE / 'report.py'))
        return result

    def test_full_report_and_yoe(self):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            root = pathlib.Path(tmp); (root / 'out').mkdir()
            pushed = root / 'out/linkedin_pushed.txt'; pushed.write_text('0\n2\n', encoding='utf-8')
            result = self.run_report(root, True)
            self.assertEqual([r['id'] for r in result['final']], ['0', '2'])
            self.assertEqual(pushed.read_text(encoding='utf-8'), '0\n2\n')
            self.assertEqual(result['yoe_required']({'id': '1', 'title': 'Analyst'})[0], 2)
            match = result['YOE_RE'].search('One to four years of experience')
            self.assertEqual(result['NUM'][match.group(1).lower()], 1)
            for path in ('out/linkedin_full_2026-11-08.csv', 'out/linkedin_full_2026-11-08.md',
                         'linkedin/linkedin_full_2026-11-08.md'):
                self.assertTrue((root / path).exists())
            self.assertFalse((root / 'out/linkedin_2026-11-08.csv').exists())
            compact = (root / 'linkedin/linkedin_full_2026-11-08.md').read_text(encoding='utf-8')
            self.assertIn('Example | Senior Analyst Quant | NY | US | https://example.com/0', compact)

    def test_daily_report_history(self):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            root = pathlib.Path(tmp)
            result = self.run_report(root, False)
            self.assertEqual([r['id'] for r in result['final']], ['2'])
            self.assertEqual((root / 'out/linkedin_pushed.txt').read_text(encoding='utf-8'), '2\n')
            result = self.run_report(root, False)
            self.assertEqual(result['final'], [])


if __name__ == '__main__':
    unittest.main()
