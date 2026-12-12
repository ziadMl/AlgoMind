"""
Algorithm registry: ONE place that knows every algorithm in AlgoMind.

The team's modules have different call signatures (sort(data), search(data, target),
knapsack(items, capacity), fibonacci(n) ...). Each registry entry hides that behind
the same call:   entry["run"](inputs)  ->  raw output of the original function.

inputs (one dict per problem):
    sorting   : {"data": [...], "stable_required": bool, "low_memory": bool}
    searching : {"data": [...], "target": x, "queries": int}
    knapsack  : {"items": [(v, w)...], "capacity": C, "divisible_items": [(v, w)...]}
    fibonacci : {"n": int}
    min_max   : {"data": [...]}

Each entry also has a `limit(features)` function: it returns None when the
algorithm can run on this input in reasonable time, or a short reason why not.
"""
from time import perf_counter

from .algorithms import sorting, searching, optimization as opt
from .algorithms.searching_recursive import binary_search_recursive
from .algorithms.min_max_iterative import min_max_iterative

# size limits for the slow algorithms (Python, interactive dashboard)
QUADRATIC_SORT_MAX_N = 3000
EXHAUSTIVE_MAX_N = 20
MITM_MAX_N = 40
DP_MAX_CELLS = 5_000_000
NAIVE_FIB_MAX_N = 30
HYBRID_MAX_K = 20
BNB_NODE_LIMIT = 2_000_000


# ------------------------------------------------------------ searching helpers
def _sort_then_search(search_fn, label):
    """Unsorted data + Binary Search: the sorting cost MUST be counted."""
    def run(inputs):
        start = perf_counter()
        srt = sorting.merge_sort(inputs["data"])
        out = search_fn(srt["result"], inputs["target"])
        res = dict(out["result"], index_in="sorted copy")
        raw = {
            "algorithm": f"Merge Sort + {label}",
            "result": res,
            "execution_time": perf_counter() - start,
            "comparisons": srt["comparisons"] + out["comparisons"],
            "operations": srt["operations"] + out["operations"],
            "complexity": "O(n log n) sort + O(log n) search = O(n log n)",
            "sort_comparisons": srt["comparisons"],
            "search_comparisons": out["comparisons"],
            "validation_comparisons": out.get("validation_comparisons", 0),
        }
        if "recursive_calls" in out:
            raw["recursive_calls"] = out["recursive_calls"]
        return raw
    return run


def _search_sorted_or_not(search_fn, label):
    sort_first = _sort_then_search(search_fn, label)

    def run(inputs):
        data = inputs["data"]
        if all(data[i] <= data[i + 1] for i in range(len(data) - 1)):
            out = search_fn(data, inputs["target"])
            out["result"] = dict(out["result"], index_in="original")
            return out
        return sort_first(inputs)
    return run


def _linear(inputs):
    out = searching.linear_search(inputs["data"], inputs["target"])
    out["result"] = dict(out["result"], index_in="original")
    return out


# ------------------------------------------------------------ limits
def _max_n(limit, why):
    return lambda f: None if f["n"] <= limit else f"n = {f['n']} > {limit}: {why}"


def _no_limit(_features):
    return None


def _dp_limit(f):
    if not f["integer_weights"]:
        return "needs integer weights and an integer capacity"
    if f["dp_table_size"] > DP_MAX_CELLS:
        return f"DP table has {f['dp_table_size']:,} cells (> {DP_MAX_CELLS:,})"
    return None


def _k_max(limit, why):
    return lambda f: None if f["n_indivisible"] <= limit else f"n = {f['n_indivisible']} > {limit}: {why}"


# ------------------------------------------------------------ the registry
def _entry(label, problem, run, limit=_no_limit, kinds=None):
    return {"label": label, "problem": problem, "run": run, "limit": limit, "kinds": kinds}


REGISTRY = {
    # ---------------- sorting
    "insertion_sort": _entry("Insertion Sort", "sorting", lambda i: sorting.insertion_sort(i["data"]),
                             _max_n(QUADRATIC_SORT_MAX_N, "O(n^2) is too slow here")),
    "selection_sort": _entry("Selection Sort", "sorting", lambda i: sorting.selection_sort(i["data"]),
                             _max_n(QUADRATIC_SORT_MAX_N, "O(n^2) is too slow here")),
    "merge_sort": _entry("Merge Sort", "sorting", lambda i: sorting.merge_sort(i["data"])),
    "quick_sort": _entry("Quick Sort", "sorting", lambda i: sorting.quick_sort(i["data"])),

    # ---------------- searching
    "linear_search": _entry("Linear Search", "searching", _linear),
    "binary_search": _entry("Binary Search (Iterative)", "searching",
                            _search_sorted_or_not(searching.binary_search, "Binary Search (Iterative)")),
    "binary_search_recursive": _entry("Binary Search (Recursive)", "searching",
                                      _search_sorted_or_not(binary_search_recursive, "Binary Search (Recursive)")),

    # ---------------- knapsack 0/1
    "knapsack_dp": _entry("0/1 Dynamic Programming", "knapsack",
                          lambda i: opt.knapsack_01_dp(i["items"], i["capacity"]), _dp_limit, {"0/1"}),
    "knapsack_mitm": _entry("0/1 Meet-in-the-Middle", "knapsack",
                            lambda i: opt.knapsack_01_meet_in_middle(i["items"], i["capacity"]),
                            _k_max(MITM_MAX_N, "2^(n/2) subsets is too many"), {"0/1"}),
    "knapsack_bnb": _entry("0/1 Branch & Bound", "knapsack",
                           lambda i: opt.knapsack_01_branch_and_bound(i["items"], i["capacity"], BNB_NODE_LIMIT),
                           _no_limit, {"0/1"}),
    "knapsack_recursive": _entry("0/1 Plain Recursion", "knapsack",
                                 lambda i: opt.knapsack_01_recursive(i["items"], i["capacity"]),
                                 _k_max(EXHAUSTIVE_MAX_N, "O(2^n) calls"), {"0/1"}),
    "knapsack_exhaustive": _entry("0/1 Exhaustive Search", "knapsack",
                                  lambda i: opt.knapsack_01_exhaustive(i["items"], i["capacity"]),
                                  _k_max(EXHAUSTIVE_MAX_N, "O(n * 2^n)"), {"0/1"}),
    # ---------------- knapsack fractional / hybrid
    "knapsack_greedy": _entry("Fractional Greedy (value/weight)", "knapsack",
                              lambda i: opt.fractional_knapsack(i["divisible_items"], i["capacity"]),
                              _no_limit, {"fractional"}),
    "knapsack_hybrid": _entry("Hybrid (0/1 subsets + Greedy)", "knapsack",
                              lambda i: opt.knapsack_hybrid(i["items"], i["divisible_items"], i["capacity"]),
                              _k_max(HYBRID_MAX_K, "2^k subsets of the indivisible items"), {"hybrid"}),

    # ---------------- fibonacci
    "fib_naive": _entry("Fibonacci Naive Recursion", "fibonacci", lambda i: opt.fibonacci_recursive(i["n"]),
                        _max_n(NAIVE_FIB_MAX_N, "about 1.618^n calls")),
    "fib_memo": _entry("Fibonacci Memoization (Top-down DP)", "fibonacci", lambda i: opt.fibonacci_memo(i["n"]),
                       _max_n(900, "Python recursion depth")),
    "fib_dp": _entry("Fibonacci Bottom-up DP", "fibonacci", lambda i: opt.fibonacci_dp(i["n"]),
                     _max_n(100_000, "the number gets huge")),

    # ---------------- min-max
    "min_max_dc": _entry("Min-Max Divide & Conquer", "min_max", lambda i: opt.min_max(i["data"])),
    "min_max_linear": _entry("Min-Max Linear Scan", "min_max", lambda i: min_max_iterative(i["data"])),
}


def candidates(features):
    """Every algorithm that solves THIS problem (and knapsack kind).
    Returns (available_keys, skipped) where skipped = {key: reason}."""
    problem = features["problem"]
    available, skipped = [], {}
    for key, e in REGISTRY.items():
        if e["problem"] != problem:
            continue
        if e["kinds"] is not None and features.get("kind") not in e["kinds"]:
            continue                       # a different knapsack problem: never compared
        why = e["limit"](features)
        if why is None:
            available.append(key)
        else:
            skipped[key] = why
    return available, skipped


def label(key):
    return REGISTRY[key]["label"]
