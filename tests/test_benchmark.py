"""Exercise orchestration, real deadlines and adversarial solver responses."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from futoshiki.benchmark import observe, run, schedule, verify_rows, FIELDS
from futoshiki.model import load_puzzle
from futoshiki.solver import SolveResult

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/puzzles/generated'
ENTRIES = json.loads((DATA / 'manifest.json').read_text())['puzzles']


class BenchmarkTests(unittest.TestCase):
    def test_schedule_and_exact_coverage(self):
        jobs = schedule(ENTRIES, 3, 452105)
        self.assertEqual(len(jobs), 810)
        self.assertEqual(len(set(jobs)), 810)
        self.assertEqual(jobs, schedule(ENTRIES, 3, 452105))
        self.assertNotEqual(jobs, schedule(ENTRIES, 3, 1))
        rows = [dict(puzzle_id=p, configuration=c, repetition=r, status='timeout',
                     solution_validation='not_returned') for p, c, r in jobs]
        self.assertEqual(verify_rows(rows, jobs)['timed_out'], 810)
        for bad in (rows[:-1], rows + rows[:1], rows[:-1] + rows[:1]):
            with self.assertRaises(ValueError):
                verify_rows(bad, jobs)

    def test_real_solve_and_timeout(self):
        e = ENTRIES[0]
        puzzle = load_puzzle(DATA / e['path'])
        solved = observe(puzzle, e, 'BT-MRV-FC', 1, 10)
        self.assertEqual(solved['solution_validation'], 'valid')
        timed = observe(puzzle, e, 'BT', 2, 0)
        self.assertEqual(timed['status'], 'timeout')
        self.assertEqual(timed['assignments'], 0)
        self.assertEqual(timed['solution_validation'], 'not_returned')
        self.assertGreaterEqual(timed['elapsed_seconds'], 0)

    def test_invalid_unsatisfiable_and_exceptions(self):
        e = ENTRIES[0]
        puzzle = load_puzzle(DATA / e['path'])
        for status, grid, expected in [('solved', [[0]], 'error'),
                                       ('unsatisfiable', None, 'unsatisfiable')]:
            with patch('futoshiki.benchmark.solve_with_metrics', return_value=
                       SolveResult('BT', 10, status, grid, .1, 1, 0)):
                row = observe(puzzle, e, 'BT', 1, 10)
                self.assertEqual(row['status'], expected)
                self.assertTrue(row['error'])
        with patch('futoshiki.benchmark.solve_with_metrics', side_effect=ValueError('test')):
            self.assertIn('ValueError', observe(puzzle, e, 'BT', 1, 10)['error'])

    def test_full_csv_with_zero_deadline_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp, patch('futoshiki.benchmark.environment', return_value={}):
            output = Path(tmp) / 'experiment'
            summary = run(DATA, output, timeout=0)
            self.assertEqual(summary['total_runs'], 810)
            self.assertEqual(summary['timed_out'], 810)
            with (output / 'raw.csv').open(newline='') as stream:
                reader = csv.DictReader(stream)
                self.assertEqual(reader.fieldnames, FIELDS)
                rows = list(reader)
            verify_rows(rows, schedule(ENTRIES, 3, 452105))
            with self.assertRaises(FileExistsError):
                run(DATA, output, timeout=0)

    def test_error_is_preserved_and_stops_experiment(self):
        with tempfile.TemporaryDirectory() as tmp, patch('futoshiki.benchmark.environment', return_value={}), patch(
                'futoshiki.benchmark.solve_with_metrics', side_effect=RuntimeError('broken')):
            output = Path(tmp) / 'experiment'
            with self.assertRaises(RuntimeError):
                run(DATA, output, pilot=True)
            with (output / 'raw.csv').open(newline='') as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 1)
            self.assertIn('broken', rows[0]['error'])
