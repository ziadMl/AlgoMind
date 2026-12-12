"""
Input Analyzer: looks at the user's input and describes it.

It does NOT choose an algorithm (that is the Decision Engine's job).
It only returns a dict of facts ("features") about the input, so the
choice can be explained later: "we chose X because feature Y = Z".

Every analyze_* function returns:
    {"problem": str, ...features...}
"""
from ..algorithms.sorting import _is_nearly_sorted
from ..algorithms.optimization import _validate_items, _is_number


# ------------------------------------------------------------ lists
def analyze_list(data):
    """Features of a list (used by sorting, searching and min-max)."""
    if not isinstance(data, (list, tuple)):
        raise TypeError("data must be a list or tuple")
    arr = list(data)
    n = len(arr)
    try:
        descents = sum(arr[i] > arr[i + 1] for i in range(n - 1))
        ascents = sum(arr[i] < arr[i + 1] for i in range(n - 1))
    except TypeError:
        raise TypeError("all values must be comparable with each other (e.g. all numbers)")

    if descents == 0:
        order = "sorted"
    elif ascents == 0:
        order = "reverse"
    elif _is_nearly_sorted(arr):          # same 5% rule the sorting module uses
        order = "nearly_sorted"
    else:
        order = "random"

    unique = len(set(arr)) if n else 0
    return {
        "n": n,
        "order": order,                                   # sorted / reverse / nearly_sorted / random
        "is_sorted": descents == 0,
        "adjacent_inversions": descents,
        "inversion_ratio": round(descents / (n - 1), 4) if n > 1 else 0.0,
        "unique_values": unique,
        "duplicate_ratio": round(1 - unique / n, 4) if n else 0.0,
        "min": min(arr) if n else None,
        "max": max(arr) if n else None,
        "note": ("order is estimated from ADJACENT pairs only; e.g. a list whose two "
                 "halves are swapped looks 'nearly sorted' but is not."),
    }


def analyze_sorting(data):
    return {"problem": "sorting", **analyze_list(data)}


def analyze_searching(data, target, queries=1):
    """queries = how many searches the user expects to run on the same data.
    It matters: sorting once and then binary-searching many times can beat
    many linear searches, even if the data is not sorted yet."""
    if isinstance(queries, bool) or not isinstance(queries, int) or queries < 1:
        raise ValueError("queries must be an integer >= 1")
    return {"problem": "searching", "target": target, "queries": queries, **analyze_list(data)}


def analyze_min_max(data):
    return {"problem": "min_max", **analyze_list(data)}


# ------------------------------------------------------------ knapsack
def analyze_knapsack(items, capacity, divisible_items=None):
    """items = indivisible (0/1) items, divisible_items = items that may be split.
    - only divisible_items        -> fractional problem
    - only items                  -> 0/1 problem
    - both                        -> hybrid problem
    Validation reuses the optimization module's own rules."""
    divisible_items = list(divisible_items or [])
    items = list(items)
    _validate_items(items, capacity)
    _validate_items(divisible_items, capacity)

    if items and divisible_items:
        kind = "hybrid"
    elif divisible_items:
        kind = "fractional"
    else:
        kind = "0/1"

    every = items + divisible_items
    integer_weights = isinstance(capacity, int) and all(isinstance(w, int) for _, w in every)
    k = len(items)
    return {
        "problem": "knapsack",
        "kind": kind,                                   # 0/1 / fractional / hybrid
        "n_indivisible": k,
        "n_divisible": len(divisible_items),
        "capacity": capacity,
        "integer_weights": integer_weights,             # DP needs integer weights + capacity
        "dp_table_size": k * (capacity + 1) if integer_weights else None,   # n * (W + 1) cells
        "subsets_2_pow_n": 2 ** k if k <= 64 else None,                    # exhaustive search size
        "total_weight": sum(w for _, w in every),
        "everything_fits": sum(w for _, w in every) <= capacity,
    }


# ------------------------------------------------------------ fibonacci
def analyze_fibonacci(n):
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be an integer >= 0")
    return {
        "problem": "fibonacci",
        "n": n,
        "naive_calls": None if n > 90 else _naive_calls(n),   # 2F(n+1) - 1, known before running
    }


def _naive_calls(n):
    a, b = 0, 1
    for _ in range(n + 1):
        a, b = b, a + b
    return 2 * a - 1          # a = F(n+1)


# ------------------------------------------------------------ one entry point
def analyze(problem, **kwargs):
    """analyze("sorting", data=[...])
       analyze("searching", data=[...], target=5, queries=1)
       analyze("knapsack", items=[...], capacity=50, divisible_items=[...])
       analyze("fibonacci", n=30)
       analyze("min_max", data=[...])"""
    table = {
        "sorting": analyze_sorting,
        "searching": analyze_searching,
        "knapsack": analyze_knapsack,
        "fibonacci": analyze_fibonacci,
        "min_max": analyze_min_max,
    }
    if problem not in table:
        raise ValueError(f"unknown problem {problem!r}; choose one of {sorted(table)}")
    return table[problem](**kwargs)


# ------------------------------------------------------------ tests
def run_analyzer_tests():
    a = analyze("sorting", data=[1, 2, 3, 4])
    assert a["order"] == "sorted" and a["is_sorted"] and a["adjacent_inversions"] == 0
    assert analyze("sorting", data=[4, 3, 2, 1])["order"] == "reverse"
    assert analyze("sorting", data=[5, 5, 5])["order"] == "sorted"
    nearly = list(range(100)); nearly[50], nearly[51] = nearly[51], nearly[50]
    assert analyze("sorting", data=nearly)["order"] == "nearly_sorted"
    assert analyze("sorting", data=[3, 1, 4, 1, 5, 9, 2, 6])["order"] == "random"
    e = analyze("sorting", data=[])
    assert e["n"] == 0 and e["order"] == "sorted" and e["min"] is None
    assert analyze("sorting", data=[1, 1, 2, 2])["duplicate_ratio"] == 0.5

    s = analyze("searching", data=[3, 1, 2], target=2, queries=10)
    assert s["queries"] == 10 and s["order"] == "random"

    k = analyze("knapsack", items=[(60, 10), (100, 20)], capacity=50)
    assert k["kind"] == "0/1" and k["integer_weights"] and k["dp_table_size"] == 2 * 51
    assert analyze("knapsack", items=[], capacity=5, divisible_items=[(1, 2)])["kind"] == "fractional"
    h = analyze("knapsack", items=[(1, 2)], capacity=5, divisible_items=[(1, 2)])
    assert h["kind"] == "hybrid"
    f = analyze("knapsack", items=[(1, 2.5)], capacity=5)
    assert not f["integer_weights"] and f["dp_table_size"] is None

    assert analyze("fibonacci", n=10)["naive_calls"] == 177      # 2*F(11) - 1 = 2*89 - 1

    for bad in (lambda: analyze("knapsack", items=[(1, 0)], capacity=5),
                lambda: analyze("fibonacci", n=-1),
                lambda: analyze("searching", data=[1], target=1, queries=0),
                lambda: analyze("nothing")):
        try:
            bad()
            raise AssertionError("should have raised")
        except (ValueError, TypeError):
            pass
    try:
        analyze("sorting", data=[1, "a"])
        raise AssertionError("mixed types should raise")
    except TypeError:
        pass
    return "All analyzer tests passed."


if __name__ == "__main__":
    print(run_analyzer_tests())
