"""
Benchmarking Engine.

    solve(problem, inputs, **options)   -> analyze + decide + run the chosen algorithm + verify
    run(key, inputs, repeats, warmup)   -> one algorithm, unified result, median time, verified
    compare(problem, inputs, ...)       -> every alternative on the SAME inputs, verified, must agree
    scaling(problem, keys, sizes, ...)  -> time / comparisons as the input size grows

Fairness rules (from the project plan):
  * every algorithm gets exactly the same input (same object, same seed);
  * each measurement is repeated: `warmup` discarded runs, then the MEDIAN of `repeats` runs;
  * comparisons are counted inside the algorithms, independent of the time;
  * a result is verified BEFORE its measurement is used.
"""
import statistics
from fractions import Fraction

from ..registry import REGISTRY, candidates
from ..result import normalize
from ..engine.input_analyzer import analyze
from ..engine.decision_engine import decide
from ..algorithms import optimization as opt
from .generators import make_inputs

DEFAULT_REPEATS = 5
DEFAULT_WARMUP = 1


# ------------------------------------------------------------ analysis of an inputs dict
def analyze_inputs(problem, inputs):
    if problem == "sorting":
        return analyze("sorting", data=inputs["data"])
    if problem == "searching":
        return analyze("searching", data=inputs["data"], target=inputs["target"],
                       queries=inputs.get("queries", 1))
    if problem == "knapsack":
        return analyze("knapsack", items=inputs.get("items", []), capacity=inputs["capacity"],
                       divisible_items=inputs.get("divisible_items", []))
    if problem == "fibonacci":
        return analyze("fibonacci", n=inputs["n"])
    if problem == "min_max":
        return analyze("min_max", data=inputs["data"])
    raise ValueError(f"unknown problem {problem!r}")


# ------------------------------------------------------------ verification
def _fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def verify(problem, inputs, res):
    """Return (ok, message). ok is True / False, or None when no cheap check exists."""
    r = res["result"]
    if problem == "sorting":
        ok = r == sorted(inputs["data"])
        return ok, "output equals sorted(data)" if ok else "output is NOT sorted correctly"

    if problem == "searching":
        data, t = inputs["data"], inputs["target"]
        arr = sorted(data) if r.get("index_in") == "sorted copy" else list(data)
        if t not in arr:
            ok = not r["found"] and r["index"] == -1
        else:
            ok = r["found"] and r["index"] == arr.index(t)
        return ok, ("first index of the target is correct" if ok else "wrong index") + f" (in the {r.get('index_in')})"

    if problem == "min_max":
        d = inputs["data"]
        want = (min(d), max(d)) if d else (None, None)
        ok = (r["min"], r["max"]) == want
        return ok, "min and max are correct" if ok else f"expected {want}"

    if problem == "fibonacci":
        ok = r["value"] == _fib(r["n"])
        return ok, "value matches F(n)" if ok else "wrong Fibonacci value"

    if problem == "knapsack":
        return _verify_knapsack(inputs, r)
    return None, "no check"


def _verify_knapsack(inputs, r):
    items, div, cap = inputs.get("items", []), inputs.get("divisible_items", []), inputs["capacity"]
    F = Fraction
    if "chosen_indivisible" in r:                                   # hybrid
        pairs = [(items[i], 1) for i in r["chosen_indivisible"]] + [(div[j], f) for j, f in r["divisible_taken"]]
    elif "taken" in r:                                              # fractional
        pairs = [(div[j], f) for j, f in r["taken"]]
    elif "chosen" in r:                                             # 0/1
        pairs = [(items[i], 1) for i in r["chosen"]]
    else:                                                           # value only (plain recursion)
        return None, "returns the value only (no item list): checked against the other exact algorithms"
    weight = sum(F(w) * F(f) for (v, w), f in pairs)
    value = sum(F(v) * F(f) for (v, w), f in pairs)
    if weight > F(cap):
        return False, f"chosen items weigh {float(weight):g} > capacity {cap}"
    if value != F(r["max_value"]):
        return False, "the chosen items do not add up to max_value"
    if r.get("exact") is False:
        return None, "feasible, but the search was stopped by its node limit (may not be optimal)"
    return True, "feasible and the chosen items add up to max_value"


# ------------------------------------------------------------ running
def run(key, inputs, repeats=1, warmup=0):
    """Run one algorithm; return the unified result with the MEDIAN time of `repeats` runs."""
    entry = REGISTRY[key]
    for _ in range(warmup):
        entry["run"](inputs)
    raws = [entry["run"](inputs) for _ in range(max(1, repeats))]
    res = normalize(raws[-1], entry["problem"])
    res["execution_time"] = statistics.median(r["execution_time"] for r in raws)
    res["key"] = key
    res["repeats"] = len(raws)
    res["verified"], res["verify_message"] = verify(entry["problem"], inputs, res)
    return res


def solve(problem, inputs, repeats=1, warmup=0, **options):
    """The full AlgoMind pipeline for one input."""
    features = analyze_inputs(problem, inputs)
    options = {**{k: inputs[k] for k in ("stable_required", "low_memory") if k in inputs}, **options}
    decision = decide(features, **options)
    result = run(decision["chosen"], inputs, repeats, warmup)
    return {"features": features, "decision": decision, "result": result}


def compare(problem, inputs, keys=None, repeats=DEFAULT_REPEATS, warmup=DEFAULT_WARMUP):
    """Every alternative (or `keys`) on the SAME inputs. Slowest last.
    Raises AssertionError if a verified algorithm gives a wrong / different answer."""
    features = analyze_inputs(problem, inputs)
    available, skipped = candidates(features)
    keys = [k for k in (keys or available) if k in available]
    results = [run(k, inputs, repeats, warmup) for k in keys]
    bad = [r["algorithm"] for r in results if r["verified"] is False]
    assert not bad, f"wrong result from {bad}"
    _check_agreement(problem, results)
    return sorted(results, key=lambda r: r["execution_time"]), skipped


def _check_agreement(problem, results):
    if problem == "knapsack":
        exact = [r for r in results if r["result"].get("exact", True)]
        values = {r["result"]["max_value"] for r in exact}
        assert len(values) <= 1, f"exact algorithms disagree: {values}"
        checked = any(r["verified"] for r in exact)
        for r in exact:
            if r["verified"] is None and checked:          # value-only result agrees with a verified one
                r["verified"] = True
                r["verify_message"] = "same max_value as the other (verified) exact algorithms"
    elif problem == "searching":
        assert len({r["result"]["found"] for r in results}) <= 1, "searches disagree on found / not found"
    elif problem in ("fibonacci", "min_max", "sorting"):
        key = {"fibonacci": lambda r: r["result"]["value"],
               "min_max": lambda r: (r["result"]["min"], r["result"]["max"]),
               "sorting": lambda r: tuple(r["result"])}[problem]
        assert len({key(r) for r in results}) <= 1, "algorithms disagree"


def scaling(problem, keys, sizes, pattern="random", seed=42, repeats=3, warmup=0, **extra):
    """One row per (size, algorithm): how time and comparisons grow with n.
    Algorithms whose limit is exceeded at some size are skipped for that size."""
    rows = []
    for n in sizes:
        inputs = make_inputs(problem, n, pattern, seed, **dict(extra))
        available, _ = candidates(analyze_inputs(problem, inputs))
        for k in keys:
            if k not in available:
                continue
            r = run(k, inputs, repeats, warmup)
            rows.append({"n": n, "key": k, "algorithm": r["algorithm"], "time_ms": r["execution_time"] * 1000,
                         "comparisons": r["comparisons"], "verified": r["verified"], **{
                             f"counter_{c}": v for c, v in r["counters"].items()
                             if c in ("calls", "recursive_calls", "nodes", "table_cells", "subsets_evaluated")}})
    return rows


def theory(algorithm_name):
    """Recurrence / solution / proof written by the team, when available."""
    from ..algorithms.min_max_iterative import ANALYSIS as MM
    return {**opt.ANALYSIS, **MM}.get(algorithm_name)


def searching_projection(result, queries):
    """Estimated comparisons for `queries` searches (sorting is paid only once).
    It is an ESTIMATE: it repeats the measured search cost of this one target."""
    c = result["counters"]
    if "sort_comparisons" in c:
        return c["sort_comparisons"] + c.get("search_comparisons", 0) * queries
    return result["comparisons"] * queries
