"""Generation correctness and integrity, never formal algorithm benchmarks."""

import itertools
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from futoshiki.dataset import generate_dataset, run_pilot, validate_dataset
from futoshiki.generation import (
    COUNTS, fingerprint, generate_puzzle, sample_candidate, slot_seed,
)
from futoshiki.model import Puzzle, build_csp, load_puzzle
from futoshiki.solver import CONFIGURATIONS
from futoshiki._vendor.aima.csp import mrv, num_legal_values
from futoshiki.uniqueness import UniquenessResult, check_uniqueness
from futoshiki.validation import validate_solution

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/puzzles/generated'


class UniquenessTests(unittest.TestCase):
    def test_zero_one_two_and_limit(self):
        unique = Puzzle('unique', 2, (((0, 0), 1),), ())
        unsat = Puzzle('unsat', 2, (((0, 0), 1), ((0, 1), 1)), ())
        self.assertEqual(check_uniqueness(unique).status, 'unique')
        self.assertEqual(check_uniqueness(unsat).status, 'unsatisfiable')
        multiple = check_uniqueness(Puzzle('many', 3, (), ()))
        self.assertEqual(multiple.status, 'multiple')
        self.assertEqual(len(set(multiple.solutions)), 2)
        self.assertEqual(check_uniqueness(unique, 0).status, 'limit')
        # The first complete 2x2 grid is reached at node 5; searching for the
        # second solution then exhausts the budget. One found is not unique.
        limited = check_uniqueness(Puzzle('many', 2, (), ()), 5)
        self.assertEqual((limited.status, len(limited.solutions)), ('limit', 1))
        for budget in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                check_uniqueness(unique, budget)

    def test_enumerator_agrees_with_exhaustive_small_grids(self):
        permutations = list(itertools.permutations(range(1, 4)))
        for givens, edges in (
            ((), ()),
            ((((0, 0), 1), ((1, 1), 1)), ()),
            ((), (((0, 0), (0, 1)), ((0, 1), (0, 2)))),
            ((((0, 0), 3),), (((0, 0), (0, 1)),)),
        ):
            puzzle = Puzzle('small', 3, givens, edges)
            grids = [g for g in itertools.product(permutations, repeat=3)
                     if validate_solution(puzzle, g)]
            result = check_uniqueness(puzzle)
            expected = 'unsatisfiable' if not grids else 'unique' if len(grids) == 1 else 'multiple'
            self.assertEqual(result.status, expected)
            self.assertTrue(all(g in grids for g in result.solutions))


class GenerationTests(unittest.TestCase):
    def test_candidates_are_valid_and_reproducible(self):
        for size, groups in COUNTS.items():
            for difficulty, counts in groups.items():
                puzzle, grid = sample_candidate(size, *counts, 1234)
                self.assertEqual((puzzle, grid), sample_candidate(size, *counts, 1234))
                self.assertTrue(validate_solution(puzzle, grid))
                self.assertEqual((len(puzzle.givens), len(puzzle.inequalities)), counts)
                self.assertEqual(len(set(puzzle.inequalities)), counts[1])
        self.assertNotEqual(sample_candidate(5, 13, 26, 1), sample_candidate(5, 13, 26, 2))

    def test_invalid_counts_and_exhausted_attempts(self):
        for args in ((4, 1, 1, 1), (5, 26, 1, 1), (5, 1, 41, 1), (5, -1, 1, 1),
                     (5, True, 1, 1), (5, 1, 1, True)):
            with self.assertRaises(ValueError):
                sample_candidate(*args)
        with self.assertRaises(RuntimeError):
            generate_puzzle(5, 'Easy', 1, max_attempts=0)
        for status in ('multiple', 'limit'):
            with patch('futoshiki.generation.check_uniqueness',
                       return_value=UniquenessResult(status, (), 0)):
                with self.assertRaises(RuntimeError):
                    generate_puzzle(5, 'Easy', 1, max_attempts=2)

    def test_duplicate_identity_ignores_ids_and_order(self):
        p, _ = sample_candidate(5, 13, 26, slot_seed(5, 'Easy', 1))
        reordered = Puzzle('other-id', p.size, tuple(reversed(p.givens)),
                           tuple(reversed(p.inequalities)))
        self.assertEqual(fingerprint(p), fingerprint(reordered))
        with self.assertRaises(RuntimeError):
            generate_puzzle(5, 'Easy', 1, {fingerprint(reordered)}, max_attempts=1)

    def test_generation_does_not_consult_experimental_solvers(self):
        with patch('futoshiki.solver.solve_with_metrics', side_effect=AssertionError), \
                patch('futoshiki.model.build_csp', side_effect=AssertionError):
            p, grid, _, _, _, _ = generate_puzzle(5, 'Easy', 1)
        self.assertTrue(validate_solution(p, grid))

    def test_mrv_without_inference_selects_smaller_legal_set(self):
        for name, (selector, inference) in CONFIGURATIONS.items():
            if selector is not mrv:
                continue
            with self.subTest(configuration=name):
                csp = build_csp(Puzzle('mrv-audit', 3, (), ()))
                assignment = {}
                for cell, value in (((0, 0), 1), ((1, 2), 2)):
                    assignment[cell] = value
                    removals = csp.suppose(cell, value)
                    self.assertTrue(inference(csp, cell, value, assignment, removals))
                # MAC also propagates the singleton (0,2) into (0,1).
                self.assertEqual(num_legal_values(csp, (0, 1), assignment),
                                 1 if name.endswith('MAC') else 2)
                self.assertEqual(num_legal_values(csp, (0, 2), assignment), 1)
                self.assertEqual(mrv(assignment, csp),
                                 (0, 1) if name.endswith('MAC') else (0, 2))


class DatasetTests(unittest.TestCase):
    def test_all_stored_puzzles_independently_audited(self):
        self.assertEqual(validate_dataset(DATA),
                         dict(puzzles=45, groups=9, per_group=5, uniqueness='all unique'))

    def test_complete_regeneration_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'regenerated'
            generate_dataset(target)
            files = sorted(p.relative_to(DATA) for p in DATA.rglob('*.json'))
            self.assertEqual(files, sorted(p.relative_to(target) for p in target.rglob('*.json')))
            for path in files:
                self.assertEqual((DATA / path).read_bytes(), (target / path).read_bytes(), str(path))
            with self.assertRaises(ValueError):
                generate_dataset(target)

    def test_stored_pilot_reproduces(self):
        stored = json.loads((ROOT / 'docs/generation-pilot.json').read_text())
        self.assertEqual(run_pilot(), stored)

    def test_audit_rejects_tampering(self):
        for field, value in (('givens', 0), ('seed', -1), ('uniqueness', 'multiple'),
                             ('verification_nodes', 0), ('attempts', 501),
                             ('path', '../example_5x5.json')):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp) / 'dataset'
                shutil.copytree(DATA, target)
                path = target / 'manifest.json'
                manifest = json.loads(path.read_text())
                manifest['puzzles'][0][field] = value
                path.write_text(json.dumps(manifest))
                with self.assertRaises(ValueError):
                    validate_dataset(target)

    def test_audit_rejects_duplicate_puzzles_and_invalid_solutions(self):
        for duplicate in (True, False):
            with tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp) / 'dataset'
                shutil.copytree(DATA, target)
                entries = json.loads((target / 'manifest.json').read_text())['puzzles']
                first, second = [target / e['path'] for e in entries[:2]]
                data = json.loads(first.read_text())
                if duplicate:
                    data['id'] = entries[1]['puzzle_id']
                    second.write_text(json.dumps(data))
                else:
                    data['solution'][0][0] = 0
                    first.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    validate_dataset(target)


if __name__ == '__main__':
    unittest.main()
