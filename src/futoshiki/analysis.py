"""Descriptive analysis of the frozen experiment; never invokes the solver."""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

CONFIGS = ('BT', 'BT-MRV', 'BT-FC', 'BT-MRV-FC', 'BT-MAC', 'BT-MRV-MAC')
CATEGORIES = ('Easy', 'Medium', 'Hard')
CONTRASTS = (
    ('MRV without inference', 'BT', 'BT-MRV'),
    ('MRV with FC', 'BT-FC', 'BT-MRV-FC'),
    ('MRV with MAC', 'BT-MAC', 'BT-MRV-MAC'),
    ('FC row-major', 'BT', 'BT-FC'),
    ('FC with MRV', 'BT-MRV', 'BT-MRV-FC'),
    ('MAC row-major', 'BT', 'BT-MAC'),
    ('MAC with MRV', 'BT-MRV', 'BT-MRV-MAC'),
    ('MAC versus FC row-major', 'BT-FC', 'BT-MAC'),
    ('MAC versus FC with MRV', 'BT-MRV-FC', 'BT-MRV-MAC'),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_verified(root):
    """Check recorded hashes, metadata, exact coverage, schedule and row semantics."""
    formal = root / 'results/formal'
    env = json.loads((formal / 'environment.json').read_text())
    protocol = json.loads((root / 'results/protocol.json').read_text())
    raw = formal / 'raw.csv'
    require(digest(raw) == env['raw_sha256'], 'Raw CSV SHA-256 mismatch')
    for base, hashes in ((root, env['source_sha256']),
                         (root / 'data/puzzles/generated', env['input_sha256'])):
        for name, expected in hashes.items():
            require(digest(base / name) == expected, 'Recorded hash mismatch: ' + name)
    require((protocol['puzzles'], protocol['configurations'], protocol['repetitions'],
             protocol['expected_runs'], protocol['timeout_seconds']) == (45, 6, 3, 810, 10),
            'Unexpected frozen protocol')
    require(env['repetitions'] == 3 and env['timeout_seconds'] == 10
            and env['seed'] == protocol['execution_order_seed'] and not env['pilot'],
            'Environment/protocol mismatch')
    entries = json.loads((root / 'data/puzzles/generated/manifest.json').read_text())['puzzles']
    manifest = {e['puzzle_id']: e for e in entries}
    with raw.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    for r in rows:
        require(r['puzzle_id'] in manifest and r['configuration'] in CONFIGS, 'Unknown instance/configuration')
        e = manifest[r['puzzle_id']]
        for field, source in (('board_size', 'size'), ('givens', 'givens'), ('inequalities', 'inequalities')):
            r[field] = int(r[field])
            require(r[field] == e[source], 'Puzzle metadata mismatch')
        require(r['difficulty'] == e['difficulty'], 'Density metadata mismatch')
        c = r['configuration']
        require(r['variable_ordering'] == ('MRV' if 'MRV' in c else 'row-major')
                and r['inference'] == ('MAC' if 'MAC' in c else 'FC' if 'FC' in c else 'none'),
                'Algorithm metadata mismatch')
        r['repetition'] = int(r['repetition'])
        r['elapsed_seconds'] = float(r['elapsed_seconds'])
        require(math.isfinite(r['elapsed_seconds']) and r['elapsed_seconds'] > 0, 'Invalid duration')
        for field in ('assignments', 'backtracks'):
            r[field] = int(r[field])
            require(r[field] >= 0, 'Negative counter')
        require(r['status'] in ('solved', 'timeout') and not r['error'], 'Unexpected outcome')
        require(r['solution_validation'] == ('valid' if r['status'] == 'solved' else 'not_returned'),
                'Validation/status mismatch')
        require(r['elapsed_seconds'] >= 10 if r['status'] == 'timeout' else r['elapsed_seconds'] <= 10,
                'Duration/status mismatch')
    expected = Counter((p, c, rep) for p in manifest for c in CONFIGS for rep in (1, 2, 3))
    require(Counter((r['puzzle_id'], r['configuration'], r['repetition']) for r in rows) == expected,
            'Incomplete or duplicate coverage')
    # Reuse only the schedule function, never execute a benchmark.
    from .benchmark import schedule
    require([(r['puzzle_id'], r['configuration'], r['repetition']) for r in rows]
            == schedule(entries, 3, env['seed']), 'Run order mismatch')
    totals = dict(total_runs=len(rows), solved=sum(r['status'] == 'solved' for r in rows),
                  timed_out=sum(r['status'] == 'timeout' for r in rows),
                  invalid_solutions=0, unexpected_errors=0)
    require(totals == json.loads((formal / 'summary.json').read_text()), 'Formal summary mismatch')
    require(totals == dict(total_runs=810, solved=807, timed_out=3,
                          invalid_solutions=0, unexpected_errors=0), 'Unexpected formal totals')
    return rows, dict(totals, raw_sha256=digest(raw), protocol_sha256=digest(root / 'results/protocol.json'))


def aggregate(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r['puzzle_id'], r['configuration']].append(r)
    output = []
    for (pid, c), runs in sorted(groups.items()):
        solved = [r for r in runs if r['status'] == 'solved']
        item = {k: runs[0][k] for k in ('board_size', 'difficulty', 'givens', 'inequalities')}
        item.update(puzzle_id=pid, configuration=c, runs=len(runs), solved_runs=len(solved),
                    timeouts=sum(r['status'] == 'timeout' for r in runs),
                    all_repetitions_solved=len(solved) == len(runs))
        for field in ('elapsed_seconds', 'assignments', 'backtracks'):
            item[field] = median(r[field] for r in solved) if solved else None
        for field in ('assignments', 'backtracks'):
            item[field + '_deterministic_solved'] = len({r[field] for r in solved}) <= 1 if solved else None
            item[field + '_min_all_runs'] = min(r[field] for r in runs)
            item[field + '_max_all_runs'] = max(r[field] for r in runs)
        output.append(item)
    return output


def quantile(values, p):
    """Linear interpolation at (n-1)*p (inclusive/type 7 quantile)."""
    values = sorted(values)
    position = (len(values) - 1) * p
    lo = int(position)
    return values[lo] + (values[min(lo + 1, len(values) - 1)] - values[lo]) * (position - lo)


def summarize(instances, group_fields=()):
    groups = defaultdict(list)
    for r in instances:
        groups[tuple(r[k] for k in group_fields) + (r['configuration'],)].append(r)
    output = []
    for key, group in sorted(groups.items()):
        solved = [r for r in group if r['elapsed_seconds'] is not None]
        item = dict(zip((*group_fields, 'configuration'), key))
        item.update(puzzles=len(group), solved_puzzles=len(solved),
                    fully_solved_puzzles=sum(r['all_repetitions_solved'] for r in group),
                    runs=sum(r['runs'] for r in group), solved_runs=sum(r['solved_runs'] for r in group),
                    timeouts=sum(r['timeouts'] for r in group))
        item['success_rate'] = item['solved_runs'] / item['runs']
        for metric in ('elapsed_seconds', 'assignments', 'backtracks'):
            values = [r[metric] for r in solved]
            item[metric + '_median'] = median(values) if values else None
            if metric == 'elapsed_seconds':
                for label, p in (('q1', .25), ('q3', .75)):
                    item[metric + '_' + label] = quantile(values, p) if values else None
                item[metric + '_iqr'] = (item[metric + '_q3'] - item[metric + '_q1']) if values else None
        output.append(item)
    return output


def paired(instances):
    index = {(r['puzzle_id'], r['configuration']): r for r in instances}
    pairs, summaries = [], []
    for label, baseline, treatment in CONTRASTS:
        matched = []
        for pid in sorted({r['puzzle_id'] for r in instances}):
            a, b = index[pid, baseline], index[pid, treatment]
            # Require complete successful repetitions on both sides, not just one success.
            if not (a['all_repetitions_solved'] and b['all_repetitions_solved']):
                continue
            row = dict(comparison=label, baseline=baseline, treatment=treatment, puzzle_id=pid,
                       board_size=a['board_size'], difficulty=a['difficulty'],
                       runtime_speedup=a['elapsed_seconds'] / b['elapsed_seconds'])
            for metric in ('assignments', 'backtracks'):
                row[metric + '_saved'] = a[metric] - b[metric]
                row[metric + '_reduction_fraction'] = 1 - b[metric] / a[metric] if a[metric] else None
            pairs.append(row)
            matched.append(row)
        for fields in ((), ('board_size',), ('difficulty',), ('board_size', 'difficulty')):
            groups = defaultdict(list)
            for r in matched:
                groups[tuple(r[f] for f in fields)].append(r)
            for key, group in sorted(groups.items()):
                item = dict(comparison=label, baseline=baseline, treatment=treatment,
                            scope='+'.join(fields) or 'overall', **dict(zip(fields, key)), n=len(group))
                item['runtime_speedup_median'] = median(r['runtime_speedup'] for r in group)
                item['runtime_faster_puzzles'] = sum(r['runtime_speedup'] > 1 for r in group)
                for metric in ('assignments', 'backtracks'):
                    item[metric + '_saved_median'] = median(r[metric + '_saved'] for r in group)
                    values = [r[metric + '_reduction_fraction'] for r in group
                              if r[metric + '_reduction_fraction'] is not None]
                    item[metric + '_reduction_n'] = len(values)
                    item[metric + '_reduction_median'] = median(values) if values else None
                summaries.append(item)
    return pairs, summaries


def write_csv(path, rows):
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def figures(instances, rows, destination):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 10, 'pdf.fonttype': 42, 'savefig.dpi': 300})
    colors = plt.get_cmap('tab10').colors
    destination.mkdir(parents=True, exist_ok=True)

    def save(fig, name, caption):
        fig.text(.5, .015, caption, ha='center', fontsize=8)
        fig.tight_layout(rect=(0, .055, 1, 1))
        for suffix in ('pdf', 'png'):
            fig.savefig(destination / (name + '.' + suffix), metadata={'CreationDate': None} if suffix == 'pdf' else {})
        plt.close(fig)

    def distribution(ax, field, groups, grouping):
        for ci, c in enumerate(CONFIGS):
            for gi, g in enumerate(groups):
                values = [r[field] for r in instances if r['configuration'] == c
                          and r[grouping] == g and r[field] is not None]
                x = gi + (ci - 2.5) * .12
                ax.boxplot([values], positions=[x], widths=.10, patch_artist=True,
                           manage_ticks=False, boxprops={'facecolor': colors[ci], 'alpha': .65},
                           medianprops={'color': 'black'}, flierprops={'markersize': 3})
                ax.plot([], [], color=colors[ci], label=c if gi == 0 else None)
        ax.set_xticks(range(len(groups)), [str(g) for g in groups])
        ax.grid(axis='y', alpha=.25)

    metrics = (('elapsed_seconds', 'Search runtime (seconds)', 'runtime'),
               ('assignments', 'Assignments', 'assignments'),
               ('backtracks', 'Backtracks', 'backtracks'))
    for i, (field, ylabel, name) in enumerate(metrics, 1):
        fig, ax = plt.subplots(figsize=(10, 5))
        distribution(ax, field, (5, 6, 7), 'board_size')
        ax.set(xlabel='Board size N (N × N)', ylabel=ylabel, title=f'Figure {i}. {ylabel} by board size')
        ax.set_yscale('symlog', linthresh=1) if field == 'backtracks' else ax.set_yscale('log')
        if field == 'backtracks':
            ax.set_ylim(0, max(r['backtracks'] for r in instances if r['backtracks'] is not None) * 3)
        ax.legend(ncol=3, fontsize=8)
        save(fig, f'figure{i}_{name}', 'Per-puzzle medians; 15 puzzles per box, BT N=7: 14 solved. Whiskers: 1.5 × IQR; dots: outliers.'
             + (' Backtracks: symlog, linear 0–1.' if i == 3 else ''))
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    for ax, (field, ylabel, _) in zip(axes, metrics):
        distribution(ax, field, CATEGORIES, 'difficulty')
        ax.set(ylabel=ylabel, xlabel='Constraint-density category')
        ax.set_yscale('symlog', linthresh=1) if field == 'backtracks' else ax.set_yscale('log')
    axes[2].set_ylim(0, max(r['backtracks'] for r in instances if r['backtracks'] is not None) * 3)
    axes[0].legend(ncol=2, fontsize=7)
    fig.suptitle('Figure 4. Performance by constraint density (pooled board sizes)')
    save(fig, 'figure4_density', '15 puzzles per category/configuration; BT Hard: 14 solved. Density labels do not measure difficulty. Backtracks: symlog (0–1 linear).')
    case = [r for r in instances if r['puzzle_id'] == 'futo-7-hard-01']
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    for ax, (field, ylabel, _) in zip(axes, metrics):
        for i, c in enumerate(CONFIGS):
            item = next(r for r in case if r['configuration'] == c)
            values = [r[field] for r in rows if r['puzzle_id'] == item['puzzle_id'] and r['configuration'] == c]
            if item['elapsed_seconds'] is None:
                ax.scatter([i] * len(values), values, marker='^', color=colors[i])
                ax.annotate('censored', (i, median(values)), xytext=(0, 8), textcoords='offset points', ha='center', fontsize=8)
            else:
                ax.scatter(i, item[field], color=colors[i])
                ax.vlines(i, min(values), max(values), color=colors[i])
        ax.set_xticks(range(6), CONFIGS, rotation=45, ha='right', fontsize=8)
        ax.set_ylabel(ylabel)
        ax.set_yscale('symlog', linthresh=1) if field == 'backtracks' else ax.set_yscale('log')
        ax.margins(y=.15)
        if field == 'backtracks':
            ax.set_ylim(0, max(r['backtracks'] for r in rows
                                    if r['puzzle_id'] == 'futo-7-hard-01') * 3)
        ax.grid(axis='y', alpha=.25)
    axes[0].axhline(10, linestyle='--', color='gray', label='10 s deadline')
    axes[0].legend(fontsize=8)
    fig.suptitle('Figure 5. futo-7-hard-01: solutions and censored BT observations')
    save(fig, 'figure5_timeout', 'Circles: solved median, lines: repetition range. Triangles: three timeout observations; counters are partial. Backtracks: symlog.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--no-figures', action='store_true')
    args = parser.parse_args(argv)
    rows, audit = read_verified(args.root)
    instances = aggregate(rows)
    audit['instance_configuration_pairs'] = len(instances)
    audit['solved_counter_variations'] = {m: sum(r[m + '_deterministic_solved'] is False for r in instances)
                                          for m in ('assignments', 'backtracks')}
    pairs, comparisons = paired(instances)
    out = args.root / 'results/analysis'
    out.mkdir(parents=True, exist_ok=True)
    for name, table in (
        ('instances', instances), ('summary', summarize(instances)),
        ('by_size', summarize(instances, ('board_size',))),
        ('by_density', summarize(instances, ('difficulty',))),
        ('by_size_density', summarize(instances, ('board_size', 'difficulty'))),
        ('paired_instances', pairs), ('paired_summary', comparisons),
        ('timeout_case', [r for r in rows if r['puzzle_id'] == 'futo-7-hard-01'])):
        write_csv(out / (name + '.csv'), table)
    (out / 'integrity.json').write_text(json.dumps(audit, indent=2) + '\n')
    if not args.no_figures:
        figures(instances, rows, args.root / 'figures')
    print(json.dumps(audit, indent=2))


if __name__ == '__main__':
    main()
