"""Analysis tests use recorded data and hand-computed synthetic examples."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from futoshiki.analysis import (aggregate, paired, quantile, read_verified,
                                summarize, write_csv, digest)

ROOT = Path(__file__).resolve().parents[1]


def run(pid, c, runtime, assignments, backtracks, status='solved'):
    return dict(puzzle_id=pid, configuration=c, elapsed_seconds=runtime,
                assignments=assignments, backtracks=backtracks, status=status,
                board_size=5, difficulty='Easy', givens=13, inequalities=26)


class AnalysisTests(unittest.TestCase):
    def test_medians_use_only_successful_repetitions(self):
        rows = [run('a', 'BT', 1, 10, 2), run('a', 'BT', 3, 10, 2),
                run('a', 'BT', 10, 999, 999, 'timeout')]
        item = aggregate(rows)[0]
        self.assertEqual(item['elapsed_seconds'], 2)
        self.assertEqual(item['assignments'], 10)
        self.assertEqual(item['timeouts'], 1)
        self.assertFalse(item['all_repetitions_solved'])
        self.assertTrue(item['assignments_deterministic_solved'])
        self.assertEqual(summarize([item])[0]['success_rate'], 2 / 3)

    def test_all_timeout_and_singleton_summary(self):
        items = aggregate([run('a', 'BT', 10, 100, 50, 'timeout')])
        summary = summarize(items)[0]
        self.assertIsNone(summary['elapsed_seconds_median'])
        self.assertEqual(summary['solved_puzzles'], 0)
        self.assertEqual(summary['timeouts'], 1)
        self.assertEqual(summary['success_rate'], 0)
        solved = summarize(aggregate([run('b', 'BT', 2, 5, 0)]))[0]
        self.assertEqual(solved['elapsed_seconds_iqr'], 0)

    def test_counter_variation(self):
        items = aggregate([run('a', 'BT', 1, 10, 2), run('a', 'BT', 2, 11, 3)])
        self.assertFalse(items[0]['assignments_deterministic_solved'])
        self.assertFalse(items[0]['backtracks_deterministic_solved'])

    def test_paired_ratios_zero_denominators_and_shared_subset(self):
        rows = [run('a', 'BT', 8, 10, 0), run('a', 'BT-MRV', 2, 5, 0),
                run('b', 'BT', 10, 100, 90, 'timeout'), run('b', 'BT-MRV', 1, 5, 0)]
        with patch('futoshiki.analysis.CONTRASTS', [('test', 'BT', 'BT-MRV')]):
            pairs, summaries = paired(aggregate(rows))
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]['puzzle_id'], 'a')
        self.assertEqual(pairs[0]['runtime_speedup'], 4)
        self.assertEqual(pairs[0]['assignments_reduction_fraction'], .5)
        self.assertEqual(pairs[0]['backtracks_saved'], 0)
        self.assertIsNone(pairs[0]['backtracks_reduction_fraction'])
        self.assertEqual(summaries[0]['n'], 1)
        self.assertEqual(summaries[0]['backtracks_reduction_n'], 0)

    def test_puzzles_are_units_not_repetitions(self):
        rows = [run('a', 'BT', t, 10, 0) for t in (1, 2, 100)]
        rows += [run('b', 'BT', t, 20, 1) for t in (10, 20, 30)]
        summary = summarize(aggregate(rows))[0]
        self.assertEqual(summary['puzzles'], 2)
        self.assertEqual(summary['elapsed_seconds_median'], 11)
        self.assertEqual(summary['runs'], 6)
        self.assertEqual(quantile([1, 2, 3, 4], .25), 1.75)

    def test_csv_summary_generation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'summary.csv'
            write_csv(path, summarize(aggregate([run('a', 'BT', 1, 5, 0)])))
            with path.open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(rows[0]['backtracks_median'], '0')
            self.assertEqual(rows[0]['success_rate'], '1.0')

    def test_formal_integrity_and_determinism(self):
        rows, audit = read_verified(ROOT)
        self.assertEqual((len(rows), audit['solved'], audit['timed_out']), (810, 807, 3))
        instances = aggregate(rows)
        self.assertEqual(len(instances), 270)
        solved = [r for r in instances if r['elapsed_seconds'] is not None]
        self.assertEqual(len(solved), 269)
        self.assertTrue(all(r['assignments_deterministic_solved'] and
                            r['backtracks_deterministic_solved'] for r in solved))
        pairs, summaries = paired(instances)
        overall = [r for r in summaries if r['scope'] == 'overall']
        self.assertEqual([r['n'] for r in overall], [44, 45, 45, 44, 45, 44, 45, 45, 45])
        self.assertFalse(any(r['baseline'] == 'BT' and r['puzzle_id'] == 'futo-7-hard-01' for r in pairs))

    def test_reject_hash_and_coverage_corruption(self):
        # Use a temporary mirror, never mutate the frozen observations.
        import shutil
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('results/formal', 'data/puzzles/generated', 'src/futoshiki'):
                shutil.copytree(ROOT / name, root / name)
            shutil.copy(ROOT / 'results/protocol.json', root / 'results/protocol.json')
            raw = root / 'results/formal/raw.csv'
            original = raw.read_text()
            raw.write_text(original + original.splitlines()[1] + '\n')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                read_verified(root)
            env_path = root / 'results/formal/environment.json'
            env = json.loads(env_path.read_text())
            env['raw_sha256'] = digest(raw)
            env_path.write_text(json.dumps(env))
            with self.assertRaisesRegex(ValueError, 'coverage'):
                read_verified(root)


if __name__ == '__main__':
    unittest.main()
