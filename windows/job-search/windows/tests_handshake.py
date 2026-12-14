"""Offline regression tests; no Chrome connection or external writes."""
import csv
import datetime as dt
import pathlib
import tempfile
import unittest
from unittest.mock import patch, MagicMock

import handshake_scan as scan


class FilteringTests(unittest.TestCase):
    def row(self, **overrides):
        row = dict(id='123', title='Quantitative Analyst', company='Example Capital',
                   location='Singapore', region='SG', job_type='Full-time', posted='',
                   deadline='', query='quantitative analyst', url='https://app.joinhandshake.com/stu/postings/123')
        row.update(overrides)
        return row

    def reason(self, description=None, **overrides):
        return scan.exclusion(self.row(**overrides), description or ('Develop quantitative trading models. ' * 5), [], [])

    def test_allowed_titles(self):
        for title in ('Quantitative Analyst', 'Quantitative Associate', 'Senior Analyst Trading',
                      'Trading Intern', 'Graduate Trader', 'Entry Level Quantitative Researcher'):
            with self.subTest(title=title):
                self.assertEqual('', self.reason(title=title))

    def test_excluded_titles(self):
        for title in ('Risk Analyst', 'PhD Quant Researcher', 'Doctoral Trader', 'Postdoc Quant',
                      'AVP Trading', 'Assistant Vice President Trading', 'VP Quant',
                      'Vice President Quant', 'Director Trading', 'Managing Director Trading',
                      'Head of Trading', 'Principal Quant'):
            with self.subTest(title=title):
                self.assertTrue(self.reason(title=title))

    def test_non_target(self):
        self.assertEqual('unrelated title', self.reason(title='Software Engineer'))

    def test_agencies(self):
        for company in ('Example Recruiting', 'Example Staffing', 'Example Executive Search'):
            self.assertEqual('agency', self.reason(company=company))
        self.assertEqual('agency', scan.exclusion(self.row(company='Hunter Bond Ltd'), 'x' * 100, ['hunter bond'], []))

    def test_experience(self):
        for text in ('2 years of experience required', 'three years experience',
                     'At least 2 years', '2–5 years experience', '2-5 years experience', '2+ yrs experience'):
            self.assertIsNotNone(scan.yoe_required('Quant Analyst', text), text)
        for text in ('2 years experience preferred', '3 years experience a plus', '1-3 years experience',
                     'One year experience', 'No experience required'):
            self.assertIsNone(scan.yoe_required('Quant Analyst', text), text)
        self.assertIsNone(scan.yoe_required('Trading Intern', '3 years experience'))
        self.assertIsNotNone(scan.yoe_required('Quant Analyst', 'Python preferred. 3 years experience required.'))

    def test_closed(self):
        for phrase in ('This job has expired', 'Applications closed', 'No longer accepting applications'):
            self.assertEqual('closed/expired', self.reason(description=phrase + '\n' + 'x' * 100))

    def test_unknown_details_are_not_included(self):
        self.assertEqual('unreadable detail', self.reason(company=''))
        self.assertTrue(self.reason(region=''))
        self.assertTrue(self.reason(title='Quant Researcher', job_type=''))

    def test_applied_company_and_title(self):
        applied = [(scan.company_key('Example Capital LLC'), scan.norm('Quantitative Analyst'))]
        self.assertTrue(scan.applied_match(self.row(), applied))
        self.assertFalse(scan.applied_match(self.row(company='Other'), applied))
        self.assertFalse(scan.applied_match(self.row(title='Quantitative Trader'), applied))
        self.assertFalse(scan.applied_match(self.row(), [('', '')]))

    def test_regions(self):
        for location, region in (('New York, United States', 'US'), ('London', 'UK'),
                                 ('Singapore', 'SG'), ('Hong Kong', 'HK'), ('Shanghai, China', 'CN')):
            self.assertEqual(region, scan.region_of(location))
        self.assertEqual('', scan.region_of('Remote'))
        self.assertEqual('', scan.region_of('Toronto, Canada'))


class NavigationAndOutputTests(unittest.TestCase):
    def run_stopped_scan(self, stop=None, empty_cards=False):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            here = root / 'windows'
            here.mkdir()
            (here / 'agencies.txt').write_text('hunter bond\n', encoding='utf-8')
            (root / 'simplify_applied.csv').write_text('Company Name,Job Title\n', encoding='utf-8')
            playwright = MagicMock()
            page = playwright.return_value.__enter__.return_value.chromium.connect_over_cdp.return_value.contexts.__getitem__.return_value.new_page.return_value
            page.url = 'https://app.joinhandshake.com/stu/postings'
            page.get_by_role.return_value.count.return_value = 1
            page.get_by_role.return_value.is_visible.return_value = True
            page.locator.return_value.count.return_value = 0
            page.is_closed.return_value = False
            with patch.object(scan, 'HERE', here), patch('playwright.sync_api.sync_playwright', playwright), patch.object(scan, 'visit', side_effect=stop), patch.object(scan, 'pause'), patch.object(scan, 'check_login'), patch.object(scan, 'read_cards', return_value=[]):
                code = scan.run(root / 'results')
            text = next((root / 'results').glob('*.md')).read_text(encoding='utf-8')
            page.close.assert_called()
            playwright.return_value.__enter__.return_value.chromium.connect_over_cdp.return_value.close.assert_not_called()
            return code, text

    def test_login_exit_and_cleanup(self):
        code, text = self.run_stopped_scan(scan.ScanStop(2, 'NOT_LOGGED_IN'))
        self.assertEqual(2, code)
        self.assertIn('NOT_LOGGED_IN', text)

    def test_zero_cards_abort(self):
        code, text = self.run_stopped_scan()
        self.assertEqual(3, code)
        self.assertIn('returned 0 cards', text)

    def test_navigation_failure_is_partial(self):
        code, text = self.run_stopped_scan(RuntimeError('navigation failed'))
        self.assertEqual(3, code)
        self.assertIn('ABORT:', text)

    def test_login(self):
        for path in ('/login', '/sign_in', '/access', '/auth'):
            self.assertTrue(scan.login_required('https://app.joinhandshake.com' + path))
        self.assertFalse(scan.login_required('https://app.joinhandshake.com/stu/postings'))

    def test_canonical_job_urls(self):
        self.assertEqual(('123', 'https://app.joinhandshake.com/stu/postings/123'), scan.job_url('/stu/postings/123?ref=search'))
        self.assertEqual(('123', 'https://app.joinhandshake.com/jobs/123'), scan.job_url('/jobs/123'))
        for href in ('/stu/postings', '/stu/postings/123/apply', 'https://evil.test/jobs/123', 'javascript:alert(1)'):
            self.assertIsNone(scan.job_url(href))

    def test_outputs_and_partial_status(self):
        with tempfile.TemporaryDirectory() as directory:
            out = pathlib.Path(directory) / 'results'
            row = FilteringTests().row(company='A | B')
            scan.write_outputs(out, '2026-11-08', [row], [(row, 'agency')], ['test log'], 'ABORT: test')
            with (out / 'handshake_full_2026-11-08.csv').open(encoding='utf-8-sig', newline='') as handle:
                self.assertEqual([row], list(csv.DictReader(handle)))
            text = (out / 'handshake_full_2026-11-08.md').read_text(encoding='utf-8')
            self.assertIn('ABORT: test', text)
            self.assertIn('agency: 1', text)
            self.assertIn('A \\| B', text)
            self.assertTrue((out.parent / 'handshake' / 'handshake_full_2026-11-08.md').exists())
            self.assertFalse((out.parent / 'linkedin').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
