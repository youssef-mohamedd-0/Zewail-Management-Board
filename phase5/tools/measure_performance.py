"""Measure response time in an isolated in-memory demo application."""

import argparse
import json
import math
import platform
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from src import create_app


def measure(samples):
    app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite://',
                      'SMTP_HOST': None, 'SMTP_FROM': None})
    runner = app.test_cli_runner()
    for command in ('init-db', 'seed-demo'):
        result = runner.invoke(args=[command])
        if result.exit_code:
            raise RuntimeError(f'{command} failed: {result.output}') from result.exception
    client = app.test_client()
    results = {}
    for path in ('/', '/workspaces/1', '/tasks/1/checklist', '/tasks/1/comments', '/notifications'):
        for _ in range(3):
            response = client.get(path)
            if response.status_code != 200:
                raise RuntimeError(f'{path} returned {response.status_code}')
        timings = []
        for _ in range(samples):
            start = time.perf_counter()
            response = client.get(path)
            timings.append((time.perf_counter() - start) * 1000)
            if response.status_code != 200:
                raise RuntimeError(f'{path} returned {response.status_code}')
        ordered = sorted(timings)
        results[path] = {'samples': samples, 'median_ms': round(statistics.median(timings), 2),
                         'p95_ms': round(ordered[math.ceil(samples * .95) - 1], 2)}
    return {'measured_at_utc': datetime.now(timezone.utc).isoformat(),
            'python': platform.python_version(), 'platform': platform.platform(),
            'method': 'Flask test client, in-memory SQLite, 3 warmups per route; no network',
            'routes': results}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--samples', type=int, default=30)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error('--samples must be positive')
    data = json.dumps(measure(args.samples), indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(data + '\n', encoding='utf-8')
    print(data)


if __name__ == '__main__':
    main()
