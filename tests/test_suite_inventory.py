import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib
import unittest
import tempfile
from unittest.mock import patch

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from suite_inventory import compare_live, main, public_inventory


class PublicInventory(unittest.TestCase):
    def test_exact_case_includes_tools_and_excludes_private(self):
        rows = {'boulinguaLab': {'visibility': 'public', 'archived': False},
                'old': {'visibility': 'public', 'archived': True},
                'draft': {'visibility': 'private', 'archived': False}}
        self.assertEqual(public_inventory(rows), {'boulinguaLab': False, 'old': True})

    def test_empty_unsafe_case_collision_and_string_archive_state(self):
        row = {'visibility': 'public', 'archived': False}
        for records in ({}, {'..': row}, {'x/y': row}, {'a': row, 'A': row},
                        {'a': dict(row, archived='false')}, {'a': dict(row, visibility='internal')}):
            with self.assertRaises(ValueError):
                public_inventory(records)

    def test_drift_in_either_direction_and_archive_state(self):
        expected = {'x': False, 'y': True}
        compare_live(expected, 'y\ttrue\nx\tfalse\n')
        for listing in ('', 'x\tfalse', 'x\tfalse\ny\ttrue\nz\ttrue', 'x\tfalse\ny\tfalse',
                        'x\tfalse\nx\tfalse\ny\ttrue', 'x\tfalse\ny\t?', 'X\tfalse\ny\ttrue'):
            with self.assertRaises(ValueError):
                compare_live(expected, listing)

    def test_only_active_public_repositories_are_cloned(self):
        records = yaml.safe_load((ROOT / 'suite.yml').read_text())['repositories']
        public = public_inventory(records)
        listing = ''.join(f'{name}\t{str(state).lower()}\n' for name, state in public.items())
        with tempfile.TemporaryDirectory() as work:
            checkout = Path(work) / 'org'
            with patch.object(sys, 'argv', ['suite_inventory.py', '--checkout', str(checkout)]), \
                    patch('suite_inventory.subprocess.check_output', return_value=listing), \
                    patch('suite_inventory.subprocess.run') as clone:
                main()
            destinations = [call.args[0][-1] for call in clone.call_args_list]
            self.assertEqual(destinations, sorted(str(checkout / k) for k, archived in public.items() if not archived))
            self.assertTrue(all(call.kwargs['check'] for call in clone.call_args_list))

    def test_matrix_contains_every_public_project(self):
        records = yaml.safe_load((ROOT / 'suite.yml').read_text())['repositories']
        public = {key for key, row in records.items() if row['visibility'] == 'public'}
        self.assertTrue({'boulinguaLab', 'illustrations', '.github'} <= public)
        output = subprocess.check_output([sys.executable, ROOT / 'scripts/suite_inventory.py'], text=True)
        name, matrix = output.strip().split('=', 1)
        self.assertEqual(name, 'repositories')
        self.assertEqual(json.loads(matrix), sorted(public))

    def test_checker_avoids_metrics_and_relative_links_only(self):
        policy = tomllib.loads((ROOT / 'scripts/external-links.toml').read_text())
        self.assertTrue(policy['exclude_all_private'])
        blocked = lambda url: any(re.match(pattern, url) for pattern in policy['exclude'])
        for url in (policy['base_url'] + 'impressum/', 'https://xn--hvg/',
                    'https://vg09.met.vgwort.de/na/example', 'https://analytics.hellebo.de/js/example'):
            self.assertTrue(blocked(url))
        for url in ('https://www.vgwort.de/', 'https://boulingua.github.io/daf/',
                    'https://example.org/article', 'https://example.org/relative.invalid/'):
            self.assertFalse(blocked(url))

    def test_link_check_never_loads_consumer_configuration(self):
        workflow = ROOT / '.github/workflows/link-check.yml'
        steps = yaml.safe_load(workflow.read_text())['jobs']['lychee']['steps']
        self.assertEqual(steps[1]['with']['path'], 'target')
        self.assertIn('sha256sum --check', steps[-2]['run'])
        self.assertIn('scripts/check_external_links.py', steps[-1]['run'])
        self.assertNotIn('continue-on-error', steps[-1])
        runner = (ROOT / 'scripts/check_external_links.py').read_text()
        for part in ('external-links.toml', 'target/**/*.md', 'target/**/*.html'):
            self.assertIn(part, runner)
        self.assertNotIn('--offline', runner)
        self.assertNotIn('--accept', runner)

    def test_only_unrendered_course_placeholders_are_filtered(self):
        policy = tomllib.loads((ROOT / 'scripts/external-links.toml').read_text())
        self.assertNotIn('exclude_path', policy)
        for url in ('https://boulingua.github.io/{}/', 'https://github.com/boulingua/{}'):
            for segment, result in [('%7B%7B%20.code%20%7D%7D', True), ('daf', False),
                                    ('%7B%7B%20.other%20%7D%7D', False)]:
                self.assertEqual(any(re.search(p, url.format(segment)) for p in policy['exclude']), result)
