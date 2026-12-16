"""Sequential, seeded benchmark runner; never overwrites an experiment directory."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import subprocess

from .dataset import validate_dataset
from .model import load_puzzle
from .solver import CONFIGURATIONS, solve_with_metrics
from .validation import validate_solution

SEED = 452105
FIELDS = ['puzzle_id', 'board_size', 'difficulty', 'givens', 'inequalities',
          'configuration', 'variable_ordering', 'inference', 'repetition',
          'elapsed_seconds', 'assignments', 'backtracks', 'status',
          'solution_validation', 'error']


def schedule(entries, repetitions, seed):
    jobs = [(e['puzzle_id'], c, r) for e in entries for c in CONFIGURATIONS
            for r in range(1, repetitions + 1)]
    random.Random(seed).shuffle(jobs)
    return jobs


def verify_rows(rows, jobs):
    actual = Counter((r['puzzle_id'], r['configuration'], int(r['repetition'])) for r in rows)
    if actual != Counter(jobs) or any(n != 1 for n in actual.values()):
        raise ValueError('missing, duplicate or unexpected run combinations')
    return dict(total_runs=len(rows), solved=sum(r['status'] == 'solved' for r in rows),
                timed_out=sum(r['status'] == 'timeout' for r in rows),
                invalid_solutions=sum(r['solution_validation'] == 'invalid' for r in rows),
                unexpected_errors=sum(r['status'] not in ('solved', 'timeout') for r in rows))


def observe(puzzle, entry, configuration, repetition, timeout):
    row = dict(puzzle_id=puzzle.id, board_size=puzzle.size,
               difficulty=entry['difficulty'], givens=len(puzzle.givens),
               inequalities=len(puzzle.inequalities), configuration=configuration,
               variable_ordering='MRV' if 'MRV' in configuration else 'row-major',
               inference='MAC' if 'MAC' in configuration else 'FC' if 'FC' in configuration else 'none',
               repetition=repetition, elapsed_seconds='', assignments='', backtracks='',
               status='error', solution_validation='not_returned', error='')
    try:
        result = solve_with_metrics(puzzle, configuration, timeout)
        row.update(elapsed_seconds=result.elapsed_seconds, assignments=result.assignments,
                   backtracks=result.backtracks, status=result.status)
        if result.status == 'solved':
            row['solution_validation'] = 'valid' if validate_solution(puzzle, result.grid) else 'invalid'
            if row['solution_validation'] == 'invalid':
                row.update(status='error', error='independent validation failed')
        elif result.status != 'timeout':
            row['error'] = 'unexpected status on verified unique dataset: ' + result.status
    except Exception as exc:
        row['error'] = f'{type(exc).__name__}: {exc}'
        if isinstance(exc, RuntimeError) and 'validation' in str(exc):
            row['solution_validation'] = 'invalid'
    return row


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def environment():
    if platform.system() == 'Darwin':
        cpu = command('sysctl', '-n', 'machdep.cpu.brand_string')
        available = command('vm_stat')
    else:
        cpu = platform.processor() or Path('/proc/cpuinfo').read_text().split('model name')[1].split('\n')[0]
        available = Path('/proc/meminfo').read_text()
    return dict(os=platform.platform(), python=platform.python_version(), cpu=cpu,
                total_memory_bytes=os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE'),
                available_memory_snapshot=available,
                git_commit=command('git', 'rev-parse', 'HEAD'),
                git_status=command('git', 'status', '--short'),
                measurement='solver time.perf_counter wall seconds around AIMA search only; cooperative deadline',
                value_ordering='ascending', tie_breaking='row-major', initial_propagation=False,
                aima_revision='f2b817e70b5f52dbb1cdc35cf5aff209779ead77')


def run(dataset, output, pilot=False, timeout=10.0, seed=SEED):
    if not math.isfinite(timeout) or timeout < 0:
        raise ValueError('timeout must be finite and nonnegative')
    dataset, output = Path(dataset), Path(output)
    audit = validate_dataset(dataset)  # Independent audit is outside every timed run.
    entries = json.loads((dataset / 'manifest.json').read_text())['puzzles']
    if pilot:
        entries = [e for e in entries if e['puzzle_id'].endswith('-01')]
    repetitions = 1 if pilot else 3
    jobs = schedule(entries, repetitions, seed)
    puzzles = {e['puzzle_id']: (load_puzzle(dataset / e['path']), e) for e in entries}
    metadata = environment()
    metadata.update(started_utc=datetime.now(timezone.utc).isoformat(), seed=seed,
                    timeout_seconds=timeout, repetitions=repetitions, pilot=pilot,
                    expected_runs=len(jobs), dataset_audit=audit,
                    input_sha256={str(p.relative_to(dataset)): hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in sorted(dataset.rglob('*.json'))},
                    source_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                                   for p in sorted(Path('src').rglob('*.py'))})
    output.mkdir(parents=True, exist_ok=False)
    meta_path = output / 'environment.json'
    meta_path.write_text(json.dumps(metadata, indent=2) + '\n')
    with (output / 'raw.csv').open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for pid, configuration, repetition in jobs:
            puzzle, entry = puzzles[pid]
            row = observe(puzzle, entry, configuration, repetition, timeout)
            writer.writerow(row)
            stream.flush()
            if row['status'] not in ('solved', 'timeout'):
                raise RuntimeError(f'Investigation required; raw row preserved: {row}')
    with (output / 'raw.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    summary = verify_rows(rows, jobs)
    (output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    metadata['completed_utc'] = datetime.now(timezone.utc).isoformat()
    metadata['raw_sha256'] = hashlib.sha256((output / 'raw.csv').read_bytes()).hexdigest()
    meta_path.write_text(json.dumps(metadata, indent=2) + '\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--dataset', type=Path, default=Path('data/puzzles/generated'))
    parser.add_argument('--pilot', action='store_true')
    parser.add_argument('--timeout', type=float, default=10)
    parser.add_argument('--seed', type=int, default=SEED)
    args = parser.parse_args()
    print(json.dumps(run(args.dataset, args.output, args.pilot, args.timeout, args.seed), indent=2))


if __name__ == '__main__':
    main()
