#!/usr/bin/env python3
"""Use the same public inventory for scheduled audits and the link matrix."""
import argparse
import json
from pathlib import Path
import re
import subprocess

import yaml


ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r'(?!\.{1,2}$)[A-Za-z0-9._-]+')


def public_inventory(records):
    public = {}
    seen = set()
    for name, spec in records.items():
        if spec['visibility'] == 'private':
            continue
        if spec['visibility'] != 'public' or not NAME.fullmatch(name):
            raise ValueError('Invalid public repository entry')
        if name.lower() in seen or not isinstance(spec['archived'], bool):
            raise ValueError(f'Invalid duplicate or archive state for {name}')
        seen.add(name.lower())
        public[name] = spec['archived']
    if not public:
        raise ValueError('Empty public repository inventory')
    return public


def compare_live(expected, rows):
    live = {}
    for line in rows.splitlines():
        name, state = line.split('\t')
        if name in live or state not in ('true', 'false') or not NAME.fullmatch(name):
            raise ValueError('Malformed GitHub public repository listing')
        live[name] = state == 'true'
    if live != expected:
        missing = sorted(live.keys() - expected.keys())
        absent = sorted(expected.keys() - live.keys())
        changed = sorted(k for k in live.keys() & expected.keys() if live[k] != expected[k])
        raise ValueError(f'Update suite.yml: unlisted {missing}, absent {absent}, archive state {changed}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkout', type=Path, help='Clone the active public projects for auditing')
    args = parser.parse_args()
    records = yaml.safe_load((ROOT / 'suite.yml').read_text())['repositories']
    public = public_inventory(records)
    if args.checkout is None:
        print('repositories=' + json.dumps(sorted(public)))
        return
    listing = subprocess.check_output([
        'gh', 'api', '--paginate', 'orgs/boulingua/repos?type=public&per_page=100',
        '--jq', '.[] | select(.visibility=="public") | [.name,.archived] | @tsv',
    ], text=True)
    compare_live(public, listing)
    args.checkout.mkdir()
    for name, archived in sorted(public.items()):
        if not archived:
            subprocess.run(['git', 'clone', '--depth', '1', '-q', '--',
                            f'https://github.com/boulingua/{name}.git', str(args.checkout / name)],
                           check=True)


if __name__ == '__main__':
    main()
