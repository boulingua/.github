from datetime import date, timedelta
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from check_external_links import evaluate, snapshot_patterns, confirm, retry, REVIEW_DAYS


class ExternalReferences(unittest.TestCase):
    today = date(2026, 12, 19)
    url = 'https://example.org/document'
    forbidden = [{'code': 403, 'text': 'Forbidden'}]
    reviews = {url: {'checked': today.isoformat(), 'title': 'Document', 'method': 'GET 200'}}

    def test_snapshot_identity_and_scope(self):
        records = json.loads((ROOT / 'scripts/link-snapshots.json').read_text())
        self.assertEqual(records['efl']['docs/eqs-archive'], 'b9fbe51ffbbbc5c6719ecfc1b45875e6abc5694f')
        for repo, entries in records.items():
            for path, digest in entries.items():
                self.assertRegex(digest, '^[a-f0-9]{40}$')
                self.assertTrue(path.startswith(('docs/', 'tests/fixtures/lessons')))
                one = {repo: {path: digest}}
                with patch('check_external_links.subprocess.run') as run:
                    run.return_value = Mock(returncode=0, stdout=digest)
                    rule, = snapshot_patterns(repo, 'target', one)
                    self.assertIn('HEAD:' + path, run.call_args.args[0])
                    self.assertRegex(f'target/{path}/index.md', rule)
                    for other in (path + '-notes', 'content', 'content/track-e', 'other/' + path):
                        self.assertNotRegex(f'target/{other}/index.md', rule)
                    run.return_value = Mock(returncode=0, stdout='changed')
                    self.assertFalse(snapshot_patterns(repo, 'target', one))
                    self.assertFalse(snapshot_patterns('different', 'target', one))

    def test_review_is_exact_recent_and_retried(self):
        retry = Mock(return_value=403)
        check = lambda url, day: confirm(url, self.forbidden, self.reviews, day, retry)
        self.assertFalse(check(self.url + '/other', self.today))
        retry.assert_not_called()
        self.assertIn('Access restricted', check(self.url, self.today))
        retry.assert_called_once_with(self.url)
        self.assertFalse(check(self.url, self.today + timedelta(days=REVIEW_DAYS + 1)))
        self.assertFalse(check(self.url, self.today - timedelta(days=1)))
        for result in (404, 401, 503, 'timeout', None):
            retry.return_value = result
            self.assertFalse(check(self.url, self.today))

    def test_no_review_can_cover_a_dead_link_or_a_tls_failure(self):
        retry = Mock(return_value=200)
        for failure in [{'code': 404}, {'code': 410}, {'code': 503}, {'text': 'TLS error'},
                        {'text': 'DNS error'}, {'text': 'unrecognised error'}]:
            self.assertFalse(confirm(self.url, self.forbidden + [failure], self.reviews, self.today, retry))
        retry.assert_not_called()

    def test_timeout_needs_direct_confirmation_within_a_week(self):
        verify = lambda days, status: confirm(self.url, [{'text': 'Timeout'}], self.reviews,
                                             self.today + timedelta(days=days), lambda url: status)
        self.assertTrue(verify(0, 'timeout'))
        self.assertFalse(verify(0, None))
        self.assertFalse(verify(8, 'timeout'))
        self.assertTrue(verify(8, 200))

    @patch.dict('os.environ', {'GITHUB_STEP_SUMMARY': ''})
    @patch('builtins.print')
    def test_unreported_errors_cannot_pass(self, output):
        report = dict(errors=1, timeouts=0, unsupported=0, unknown=0, successful=7,
                      error_map={'target/page.md': [{'url': self.url, 'status': self.forbidden[0]}]},
                      timeout_map={})
        for result in (0, 1, 3):
            with self.assertRaises(RuntimeError if result else ValueError):
                evaluate(report, result, self.reviews, self.today)
        with self.assertRaises(ValueError):
            evaluate(dict(report, errors=2), 2, self.reviews, self.today)
        self.assertEqual(evaluate(report, 2, {}, self.today), 1)
        self.assertEqual(evaluate(report, 2, self.reviews, self.today, lambda url: 200), 0)

    def test_lychee_transport_prefix_and_duplicate_results(self):
        for text in ('HTTP/2 protocol error', 'Network error: HTTP/2 protocol error. Server may not support HTTP/2 properly'):
            statuses = [{'text': 'Error (cached)'}, {'text': text}]
            probe = Mock(return_value=200)
            self.assertTrue(confirm(self.url, statuses, self.reviews, self.today, probe))
            probe.assert_called_once_with(self.url)
            self.assertFalse(confirm(self.url, statuses, self.reviews, self.today, lambda url: 404))

    @patch('check_external_links.subprocess.run')
    def test_retry_distinguishes_timeouts_empty_pages_and_connection_failures(self, run):
        for code, reply, expected in [(0, '200 25', 200), (0, '200 0', None), (0, '403 0', 403),
                                      (28, '000 0', 'timeout'), (28, '200 1', None),
                                      (60, '000 0', None), (6, '000 0', None), (7, '000 0', None)]:
            run.return_value = Mock(returncode=code, stdout=reply)
            self.assertEqual(retry(self.url), expected)
            self.assertIn('--http1.1', run.call_args.args[0])
            self.assertIn('--ipv4', run.call_args.args[0])
            self.assertNotIn('--insecure', run.call_args.args[0])
