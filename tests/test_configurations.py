"""Search contracts: real puzzles, hand-counted failures, and controlled time."""

import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from futoshiki import solver
from futoshiki._vendor.aima import csp as aima
from futoshiki.model import Puzzle, build_csp, load_puzzle
from futoshiki.validation import validate_solution

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / 'data/puzzles/example_5x5.json'
CONFIGURATIONS = ('BT', 'BT-FC', 'BT-MAC', 'BT-MRV', 'BT-MRV-FC', 'BT-MRV-MAC')


class ConfigurationTests(unittest.TestCase):
    def test_six_configurations_validate_and_repeat_with_fresh_state(self):
        puzzle = load_puzzle(EXAMPLE)
        before = repr(puzzle)
        for name in CONFIGURATIONS:
            with self.subTest(configuration=name):
                first = solver.solve_with_metrics(puzzle, name, timeout_seconds=10)
                second = solver.solve_with_metrics(puzzle, name, timeout_seconds=10)
                self.assertEqual(first.status, 'solved')
                self.assertTrue(validate_solution(puzzle, first.grid))
                self.assertEqual((first.grid, first.assignments, first.backtracks),
                                 (second.grid, second.assignments, second.backtracks))
                self.assertGreaterEqual(first.assignments, 25)
                self.assertGreaterEqual(first.backtracks, 0)
                self.assertGreaterEqual(first.elapsed_seconds, 0)
        self.assertEqual(repr(puzzle), before)

    def test_hand_counted_metrics_and_unsatisfiability(self):
        one = Puzzle('one', 1, (), ())
        # The first cell is assigned once; the next has no consistent value.
        # BT exhausts the child and root. FC/MAC reject at root inference.
        unsat = Puzzle('unsat', 2, (((0, 0), 1), ((0, 1), 1)), ())
        for name in CONFIGURATIONS:
            with self.subTest(configuration=name):
                result = solver.solve_with_metrics(one, name)
                self.assertEqual((result.status, result.assignments, result.backtracks),
                                 ('solved', 1, 0))
                result = solver.solve_with_metrics(unsat, name)
                self.assertEqual(result.status, 'unsatisfiable')
                self.assertIsNone(result.grid)
                self.assertEqual(result.assignments, 1)
                self.assertEqual(result.backtracks, 1 if name.endswith(('FC', 'MAC')) else 2)

    def test_failed_value_attempts_are_assignments_not_backtracks(self):
        opposed = Puzzle('opposed', 2, (), (((0, 0), (0, 1)), ((0, 1), (0, 0))))
        for name in CONFIGURATIONS:
            result = solver.solve_with_metrics(opposed, name)
            self.assertEqual(result.status, 'unsatisfiable')
            self.assertEqual(result.assignments, 2)
            self.assertEqual(result.backtracks, 1 if name.endswith(('FC', 'MAC')) else 3)

    def test_configurations_select_ordering_and_propagation(self):
        # A late singleton distinguishes MRV from fixed row-major ordering.
        puzzle = Puzzle('ordering', 3, (((2, 2), 1),), ())
        for name in CONFIGURATIONS:
            trace = []
            original = aima.CSP.assign

            def record(csp, var, value, assignment):
                trace.append(var)
                return original(csp, var, value, assignment)

            with patch.object(aima.CSP, 'assign', record):
                result = solver.solve_with_metrics(puzzle, name)
            self.assertEqual(result.status, 'solved')
            self.assertEqual(trace[0], (2, 2) if 'MRV' in name else (0, 0))

        # In a 3-cell increasing chain, MAC propagates beyond direct pruning.
        chain = Puzzle('chain', 3, (), (((0, 0), (0, 1)), ((0, 1), (0, 2))))
        for name in CONFIGURATIONS:
            csp = build_csp(chain)
            assignment = {(0, 0): 1}
            removals = csp.suppose((0, 0), 1)
            inference = solver.CONFIGURATIONS[name][1]
            self.assertTrue(inference(csp, (0, 0), 1, assignment, removals))
            expected = [2] if name.endswith('MAC') else [2, 3] if name.endswith('FC') else [1, 2, 3]
            self.assertEqual(csp.choices((0, 1)), expected)

    def test_timeout_zero_is_distinct_and_does_not_poison_next_run(self):
        puzzle = Puzzle('one', 1, (), ())
        for name in CONFIGURATIONS:
            result = solver.solve_with_metrics(puzzle, name, timeout_seconds=0)
            self.assertEqual((result.status, result.grid, result.assignments, result.backtracks),
                             ('timeout', None, 0, 0))
            self.assertEqual(solver.solve_with_metrics(puzzle, name).status, 'solved')

    def test_timeout_during_constraint_work_preserves_partial_counters(self):
        # Advance a fake monotonic clock only when actual constraint work occurs.
        # This also catches missing deadline checks inside FC/MAC.
        for name in CONFIGURATIONS:
            now = [0.0]
            original = aima.CSP.constraints

            def slow_constraint(csp, *args):
                now[0] = 2.0
                return original(csp, *args)

            with patch('futoshiki.solver.perf_counter', side_effect=lambda: now[0]), \
                    patch.object(aima.CSP, 'constraints', slow_constraint):
                result = solver.solve_with_metrics(Puzzle('two', 2, (), ()), name, 1)
            self.assertEqual(result.status, 'timeout')
            self.assertIsNone(result.grid)
            self.assertGreater(result.assignments, 0)
            self.assertEqual(result.elapsed_seconds, 2)

    def test_invalid_options(self):
        puzzle = Puzzle('one', 1, (), ())
        for timeout in (-1, float('inf'), float('nan'), True, '1'):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                solver.solve_with_metrics(puzzle, timeout_seconds=timeout)
        with self.assertRaises(ValueError):
            solver.solve_with_metrics(puzzle, 'unknown')

    def test_mrv_uses_legal_values_after_suppose_without_inference(self):
        csp = build_csp(Puzzle('mrv', 3, (((2, 2), 1),), ()))
        assignment = {(0, 0): 1}
        csp.suppose((0, 0), 1)
        # Singleton given is selected first. With it assigned, (0, 2) has
        # only 2,3 legal; (0,1) also has 2,3: row-major breaks the tie.
        self.assertEqual(aima.mrv(assignment, csp), (2, 2))
        assignment[(2, 2)] = 1
        csp.suppose((2, 2), 1)
        self.assertEqual(aima.mrv(assignment, csp), (0, 1))
        self.assertEqual(aima.num_legal_values(csp, (0, 1), assignment), 2)

    def test_cli_configurations_metrics_and_exit_codes(self):
        for name in CONFIGURATIONS:
            result = subprocess.run([sys.executable, '-m', 'futoshiki', str(EXAMPLE),
                                     '--configuration', name, '--timeout', '10'],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            for label in (name, 'solved', 'Assignments:', 'Backtracks:', 'Elapsed seconds:'):
                self.assertIn(label, result.stdout)
        result = subprocess.run([sys.executable, '-m', 'futoshiki', str(EXAMPLE),
                                 '--timeout', '0'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 3)
        self.assertIn('timeout', result.stdout)
        for args in (['--timeout', '-1'], ['--timeout', 'nan'], ['--configuration', 'bad']):
            result = subprocess.run([sys.executable, '-m', 'futoshiki', str(EXAMPLE), *args],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)

    def test_cli_unsatisfiable(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'unsat.json'
            path.write_text(json.dumps({'id': 'unsat', 'size': 2, 'inequalities': [],
                                       'givens': [{'cell': [0, 0], 'value': 1},
                                                  {'cell': [0, 1], 'value': 1}]}))
            result = subprocess.run([sys.executable, '-m', 'futoshiki', str(path)],
                                    capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('unsatisfiable', result.stdout)

    def test_deterministic_across_hash_seeds(self):
        code = ('from futoshiki.model import load_puzzle; '
                'from futoshiki.solver import solve_with_metrics; '
                f'p=load_puzzle({str(EXAMPLE)!r}); '
                f'rs=[solve_with_metrics(p,c) for c in {CONFIGURATIONS!r}]; '
                'print([(r.grid,r.assignments,r.backtracks) for r in rs])')
        outputs = [subprocess.check_output([sys.executable, '-c', code], text=True,
                                          env=dict(os.environ, PYTHONHASHSEED=seed))
                   for seed in ('1', '42')]
        self.assertEqual(*outputs)
