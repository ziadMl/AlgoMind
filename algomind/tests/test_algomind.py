"""
Run from the project folder:   python -m pytest -q

Wraps the team's original test functions (they stay inside their modules)
and adds tests for the parts that connect them.
"""
import pytest

from algomind.algorithms import sorting, searching, optimization
from algomind.algorithms.searching_recursive import run_recursive_search_tests
from algomind.algorithms.min_max_iterative import min_max_iterative
from algomind.engine.input_analyzer import run_analyzer_tests
from algomind.engine.decision_engine import run_decision_tests
from algomind.benchmark import runner
from algomind.benchmark.generators import make_inputs
from algomind.registry import REGISTRY
from algomind.result import normalize
from algomind.theory import get_theory

UNIFIED_KEYS = ["algorithm", "problem", "result", "execution_time", "comparisons",
                "operations", "complexity", "counters", "notes"]


# ------------------------------------------------ the team's original tests
def test_sorting_module():
    assert sorting.run_sorting_tests() == "All sorting tests passed."


def test_searching_module():
    assert searching.run_searching_tests() == "All searching tests passed."


def test_optimization_module():
    assert optimization.run_correctness_tests() is True


# ------------------------------------------------ new parts
def test_recursive_binary_search():
    assert run_recursive_search_tests() == "All recursive search tests passed."


def test_input_analyzer():
    assert run_analyzer_tests() == "All analyzer tests passed."


def test_decision_engine():
    assert run_decision_tests() == "All decision tests passed."


def test_min_max_linear_scan():
    for n in (1, 2, 5, 100):
        data = list(range(n, 0, -1))
        out = min_max_iterative(data)
        assert (out["result"]["min"], out["result"]["max"]) == (1, n)
        assert out["comparisons"] == 2 * (n - 1)
    assert min_max_iterative([])["result"]["min"] is None


def test_every_registry_entry_gives_the_unified_format():
    samples = {
        "sorting": make_inputs("sorting", 50),
        "searching": make_inputs("searching", 50),
        "min_max": make_inputs("min_max", 50),
        "fibonacci": make_inputs("fibonacci", 15),
    }
    for key, entry in REGISTRY.items():
        problem = entry["problem"]
        if problem == "knapsack":
            kind = next(iter(entry["kinds"]))
            inputs = make_inputs("knapsack", 10, kind=kind)
        else:
            inputs = samples[problem]
        res = normalize(entry["run"](inputs), problem)
        assert list(res) == UNIFIED_KEYS, key
        assert isinstance(res["comparisons"], int), key


@pytest.mark.parametrize("problem,n,kind", [
    ("sorting", 300, None), ("searching", 300, None), ("min_max", 300, None),
    ("fibonacci", 20, None), ("knapsack", 14, "0/1"), ("knapsack", 14, "fractional"),
    ("knapsack", 14, "hybrid"),
])
def test_pipeline_and_comparison_are_verified(problem, n, kind):
    extra = {"kind": kind} if kind else {}
    inputs = make_inputs(problem, n, **extra)
    solved = runner.solve(problem, inputs)
    assert solved["result"]["verified"] is True
    assert solved["decision"]["chosen"] in solved["decision"]["alternatives"]
    results, _ = runner.compare(problem, inputs, repeats=1, warmup=0)
    assert all(r["verified"] is True for r in results)
    assert solved["decision"]["chosen"] in {r["key"] for r in results}


@pytest.mark.parametrize("pattern", ["random", "sorted", "reverse", "nearly_sorted", "few_unique"])
def test_searching_unsorted_and_sorted_data(pattern):
    for target_case in ("present", "missing"):
        inputs = make_inputs("searching", 200, pattern)
        if target_case == "missing":
            inputs["target"] = 10**9
        results, _ = runner.compare("searching", inputs, repeats=1, warmup=0)
        assert len({r["result"]["found"] for r in results}) == 1


def test_scaling_skips_slow_algorithms():
    rows = runner.scaling("sorting", ["insertion_sort", "merge_sort"], [100, 4000], repeats=1)
    keys_at_4000 = {r["key"] for r in rows if r["n"] == 4000}
    assert keys_at_4000 == {"merge_sort"}          # O(n^2) is over its limit at n = 4000


def test_theory_exists_for_every_algorithm():
    for key, entry in REGISTRY.items():
        problem = entry["problem"]
        kind = next(iter(entry["kinds"])) if entry["kinds"] else None
        inputs = make_inputs(problem, 10, **({"kind": kind} if kind else {}))
        name = entry["run"](inputs)["algorithm"]
        assert get_theory(name) is not None, name


def test_wrong_inputs_are_rejected():
    with pytest.raises((ValueError, TypeError)):
        runner.solve("knapsack", {"items": [(5, 0)], "divisible_items": [], "capacity": 10})
    with pytest.raises((ValueError, TypeError)):
        runner.solve("sorting", {"data": [1, "a", 3]})
    with pytest.raises(ValueError):
        runner.solve("fibonacci", {"n": -3})
