"""Run Lychee on current sources and retain the evidence for restricted sites."""
from collections import defaultdict
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


HERE = Path(__file__).resolve().parent
REVIEW_DAYS = 30


def snapshot_patterns(repo, target, records):
    """Only exempt a byte-identical historical tree in its original repository."""
    results = []
    for path, digest in records.get(repo, {}).items():
        if not path.startswith(('docs/', 'tests/fixtures/')) or '..' in path.split('/'):
            raise ValueError(f'Invalid historical path {path}')
        found = subprocess.run(
            ['git', '-C', target, 'rev-parse', '--verify', '-q', 'HEAD:' + path],
            capture_output=True, text=True, check=False)
        if found.returncode == 0 and found.stdout.strip() == digest:
            results.append('^target/' + re.escape(path).replace(r'\-', '-') + '/')
            print(f'Frozen snapshot {path} at {digest}')
        else:
            print(f'::notice::Checking changed or missing snapshot {path}')
    return results


def retry(url):
    """Confirm a restricted URL independently with HTTP/1.1 and validated TLS."""
    try:
        with urlopen(url, timeout=16) as response:
            if response.url.startswith('https://') and response.read(1):
                return response.status
    except HTTPError as exc:
        return exc.code
    except TimeoutError:
        return 'timeout'
    except URLError as exc:
        if isinstance(exc.reason, TimeoutError):
            return 'timeout'
    except OSError:
        pass
    return None


def confirm(url, failures, reviews, today, probe=retry):
    """Do not infer that a link works from an access denial or timeout."""
    proof = reviews.get(url)
    if not proof or not url.startswith('https://'):
        return None
    age = (today - date.fromisoformat(proof['checked'])).days
    codes = {item.get('code') for item in failures if item.get('code')}
    messages = [item.get('text', '') for item in failures if not item.get('code')]
    if not codes.issubset({403}) or any(
            not text.startswith(('HTTP/2 protocol error', 'Timeout', 'Error (cached)'))
            for text in messages):
        return None
    if not codes and not any(s.startswith(('HTTP/2 protocol error', 'Timeout')) for s in messages):
        return None
    status = probe(url)
    if status == 200:
        return 'HTTP/1.1 retry returned 200'
    if not 0 <= age <= REVIEW_DAYS or not proof['title'].strip():
        return None
    if status == 403 and (403 in codes or any(s.startswith('HTTP/2') for s in messages)):
        return 'Access restricted. Independently checked'
    if (status == 'timeout' and 'Timeout' in messages and proof['method'] == 'GET 200'
            and age <= 7):
        return 'Runner timeout. Independent GET returned 200'
    return None


def evaluate(report, code, reviews, today, probe=retry):
    if code not in (0, 2):
        raise RuntimeError(f'Lychee execution failed ({code})')
    grouped = defaultdict(list)
    for count, key in [('errors', 'error_map'), ('timeouts', 'timeout_map')]:
        items = [item for entries in report[key].values() for item in entries]
        if len(items) != report[count]:
            raise ValueError(f'Incomplete {key}')
        for item in items:
            grouped[item['url']].append(item['status'])
    if bool(code) != bool(grouped) or report['unknown'] or report['unsupported']:
        raise ValueError('Unclassified Lychee result')
    failures = 0
    for url, statuses in sorted(grouped.items()):
        reason = confirm(url, statuses, reviews, today, probe)
        if not reason:
            failures += 1
            print(f"::error::{url} — {statuses[0]['text']}")
            continue
        proof = reviews[url]
        note = f"{reason} — {url} — {proof['title']} ({proof['method']}, {proof['checked']})"
        print('::warning::' + note)
        if os.environ.get('GITHUB_STEP_SUMMARY'):
            with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as stream:
                print('- ' + note, file=stream)
    print(f"{report['successful']} direct successes, {len(grouped) - failures} "
          f"independent checks, {failures} unresolved URLs")
    return failures


def main():
    repo = sys.argv[1]
    snapshots = json.loads((HERE / 'link-snapshots.json').read_text())
    reviews = json.loads((HERE / 'link-reviews.json').read_text())
    policy = (HERE / 'external-links.toml').read_text()
    patterns = snapshot_patterns(repo, 'target', snapshots)
    with tempfile.TemporaryDirectory() as work:
        config = Path(work) / 'lychee.toml'
        result = Path(work) / 'report.json'
        config.write_text(policy + '\nexclude_path = ' + json.dumps(patterns) + '\n')
        check = subprocess.run([
            'lychee', '--config', config, '--format', 'json', '--output', result,
            '--scheme', 'http', '--scheme', 'https', '--',
            'target/**/*.md', 'target/**/*.html',
        ], check=False)
        report = json.loads(result.read_text())
        if evaluate(report, check.returncode, reviews, datetime.now(timezone.utc).date()):
            raise SystemExit(1)


if __name__ == '__main__':
    main()
