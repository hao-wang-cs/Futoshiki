"""Generate or audit the shared dataset, outside formal solver measurements."""

import argparse
import json
from pathlib import Path

from .generation import (
    BASE_SEED, COUNTS, MAX_ATTEMPTS, MAX_NODES, SIZES, fingerprint,
    generate_puzzle, puzzle_data, sample_candidate, slot_seed,
)
from .model import load_puzzle
from .uniqueness import check_uniqueness
from .validation import validate_solution


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def run_pilot():
    """Fixed preliminary uniqueness-feasibility checks, never algorithm timings."""
    results = []
    for size in SIZES:
        for category_index, (difficulty, counts) in enumerate(COUNTS[size].items()):
            candidates = []
            for i in range(10):
                seed = 90000000 + size * 10000 + category_index * 100 + i
                puzzle, _ = sample_candidate(size, *counts, seed)
                result = check_uniqueness(puzzle, MAX_NODES)
                candidates.append(dict(seed=seed, status=result.status, nodes=result.nodes))
            outcomes = {status: sum(c['status'] == status for c in candidates)
                        for status in ('unique', 'multiple', 'unsatisfiable', 'limit')}
            results.append(dict(size=size, difficulty=difficulty, givens=counts[0],
                                inequalities=counts[1], outcomes=outcomes,
                                max_nodes=max(c['nodes'] for c in candidates), candidates=candidates))
    return dict(candidates_per_group=10, node_limit=MAX_NODES,
                seed_formula='90000000 + size*10000 + category_index*100 + i; '
                             'i=0..9; category_index=Easy:0, Medium:1, Hard:2', results=results)


def generate_dataset(output):
    """Build all 45 entries before writing; refuse to overwrite an existing path."""
    output = Path(output)
    if output.exists():
        raise ValueError('output must be a new directory')
    seen, files, entries = set(), [], []
    for size in SIZES:
        for difficulty in COUNTS[size]:
            for index in range(1, 6):
                puzzle, grid, seed, attempts, nodes, rejected = generate_puzzle(
                    size, difficulty, index, seen)
                path = f'{size}x{size}/{difficulty.lower()}/{puzzle.id}.json'
                data = puzzle_data(puzzle)
                data['solution'] = grid
                files.append((path, data))
                entries.append(dict(puzzle_id=puzzle.id, path=path, size=size,
                                    difficulty=difficulty, givens=len(puzzle.givens),
                                    inequalities=len(puzzle.inequalities), seed=seed,
                                    uniqueness='unique', verification_nodes=nodes,
                                    attempts=attempts, rejected=rejected))
    manifest = dict(schema_version=1, generator='cyclic-latin-clue-sampling-v1',
                    base_seed=BASE_SEED, max_attempts=MAX_ATTEMPTS,
                    max_verification_nodes=MAX_NODES, puzzles=entries)
    output.mkdir(parents=True)
    for path, data in files:
        target = output / path
        target.parent.mkdir(parents=True, exist_ok=True)
        write_json(target, data)
    write_json(output / 'manifest.json', manifest)
    return validate_dataset(output)


def validate_dataset(root):
    """Reload and independently re-enumerate all accepted puzzles; fail closed.

    Check exact composition, counts, paths, seeds, source solutions, metadata,
    duplicate identities (ignoring clue order and IDs), and unexpected files.
    """
    root = Path(root)
    manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    expected_header = dict(schema_version=1, generator='cyclic-latin-clue-sampling-v1',
                           base_seed=BASE_SEED, max_attempts=MAX_ATTEMPTS,
                           max_verification_nodes=MAX_NODES)
    if any(manifest.get(k) != v for k, v in expected_header.items()):
        raise ValueError('manifest generation settings differ')
    entries = manifest['puzzles']
    if len(entries) != 45:
        raise ValueError('dataset must contain exactly 45 entries')
    by_id = {e['puzzle_id']: e for e in entries}
    if len(by_id) != 45:
        raise ValueError('duplicate puzzle ID')
    seen, paths = set(), set()
    for size in SIZES:
        for difficulty, counts in COUNTS[size].items():
            for index in range(1, 6):
                puzzle_id = f'futo-{size}-{difficulty.lower()}-{index:02d}'
                entry = by_id.get(puzzle_id)
                path = f'{size}x{size}/{difficulty.lower()}/{puzzle_id}.json'
                if entry is None or entry.get('path') != path:
                    raise ValueError('missing ID or incorrect path')
                paths.add(path)
                puzzle = load_puzzle(root / path)
                identity = fingerprint(puzzle)
                if identity in seen:
                    raise ValueError('duplicate puzzle constraints')
                seen.add(identity)
                if len(set(puzzle.inequalities)) != len(puzzle.inequalities):
                    raise ValueError('duplicate inequality')
                expected = dict(puzzle_id=puzzle_id, size=size, difficulty=difficulty,
                                givens=counts[0], inequalities=counts[1], uniqueness='unique')
                if (puzzle.id != puzzle_id or puzzle.size != size
                        or (len(puzzle.givens), len(puzzle.inequalities)) != counts
                        or any(entry.get(k) != v for k, v in expected.items())):
                    raise ValueError('puzzle or manifest criteria mismatch')
                attempts = entry['attempts']
                if type(attempts) is not int or not 1 <= attempts <= MAX_ATTEMPTS:
                    raise ValueError('invalid attempt count')
                if entry['seed'] != slot_seed(size, difficulty, index) + attempts - 1:
                    raise ValueError('incorrect seed schedule')
                rejected = entry['rejected']
                if (set(rejected) != {'multiple', 'limit', 'duplicate'}
                        or any(type(v) is not int or v < 0 for v in rejected.values())
                        or sum(rejected.values()) != attempts - 1):
                    raise ValueError('invalid rejection counts')
                source, grid = sample_candidate(size, *counts, entry['seed'], puzzle_id)
                stored = json.loads((root / path).read_text(encoding='utf-8'))['solution']
                if (fingerprint(source) != identity or not validate_solution(puzzle, stored)
                        or stored != [list(row) for row in grid]):
                    raise ValueError('source puzzle/solution mismatch')
                result = check_uniqueness(puzzle, MAX_NODES)
                if (result.status != 'unique' or result.solutions != (grid,)
                        or result.nodes != entry['verification_nodes']):
                    raise ValueError('uniqueness verification failed')
    actual = {str(p.relative_to(root)) for p in root.rglob('*.json')}
    if actual != paths | {'manifest.json'}:
        raise ValueError('unexpected or missing dataset files')
    return {'puzzles': len(seen), 'groups': 9, 'per_group': 5, 'uniqueness': 'all unique'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('generate', 'validate', 'pilot'))
    parser.add_argument('path', type=Path, help='new dataset directory, existing dataset, or pilot JSON output')
    args = parser.parse_args()
    try:
        if args.action == 'pilot':
            if args.path.exists():
                raise ValueError('pilot output must be a new file')
            report = run_pilot()
            write_json(args.path, report)
            print(json.dumps(report, indent=2))
        else:
            result = generate_dataset(args.path) if args.action == 'generate' else validate_dataset(args.path)
            print(json.dumps(result, indent=2))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        parser.exit(1, f'{exc}\n')


if __name__ == '__main__':
    main()
