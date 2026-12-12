"""
Decision Engine: chooses ONE algorithm from the alternatives that solve the
same problem, using written rules on the Input Analyzer's features.

decide(features, **options) returns:
{
    "chosen":       registry key of the chosen algorithm,
    "label":        its display name,
    "rule":         short name of the rule that fired,
    "reason":       a sentence that explains the choice with the actual numbers,
    "alternatives": every algorithm that can run on this input (chosen included),
    "skipped":      {key: why it cannot run on this input},
}

Rules are checked in order; the first rule that matches wins.
"""
import math

from ..registry import candidates, label, DP_MAX_CELLS, MITM_MAX_N


def _log2(n):
    return max(1, math.ceil(math.log2(n))) if n > 1 else 1


# ------------------------------------------------------------ sorting
def _decide_sorting(f, stable_required=False, low_memory=False, **_):
    # Same priority order as sorting._choose_sorting_algorithm (tested to agree).
    n = f["n"]
    if stable_required:
        return "merge_sort", "stable", "Stable sorting requested: Merge Sort keeps equal keys in order and is O(n log n)."
    if n <= 32:
        return "insertion_sort", "small", f"n = {n} <= 32: Insertion Sort has the lowest overhead on tiny inputs."
    if f["order"] in ("sorted", "nearly_sorted"):
        return ("insertion_sort", "nearly_sorted",
                f"Only {f['adjacent_inversions']} adjacent inversions ({f['inversion_ratio']:.1%} <= 5%): "
                "Insertion Sort is close to its O(n) best case. (Heuristic: it only looks at adjacent pairs.)")
    if low_memory:
        return ("quick_sort", "low_memory",
                "Low-memory mode: Quick Sort partitions in place (O(log n) stack) instead of O(n) merge buffers.")
    return ("merge_sort", "general",
            f"General input of n = {n} ({f['order']}): Merge Sort guarantees O(n log n) even in the worst case.")


# ------------------------------------------------------------ searching
def _decide_searching(f, **_):
    n, k = f["n"], f["queries"]
    if n == 0:
        return "linear_search", "empty", "Empty list: nothing to search, any method answers 'not found' at once."
    if f["is_sorted"]:
        return ("binary_search", "sorted",
                f"Data is already sorted: Binary Search needs about log2(n) = {_log2(n)} comparisons "
                f"per search instead of up to n = {n}.")
    linear_cost = k * n
    sort_cost = n * _log2(n) + k * (_log2(n) + 1)
    if linear_cost <= sort_cost:
        return ("linear_search", "unsorted_few_queries",
                f"Data is not sorted and {k} search(es) are expected: k*n = {linear_cost:,} comparisons "
                f"for Linear Search vs about n*log2(n) + k*log2(n) = {sort_cost:,} to sort first and "
                "then use Binary Search. Sorting does not pay off.")
    return ("binary_search", "unsorted_many_queries",
            f"Data is not sorted but {k} searches are expected: sorting once and using Binary Search costs about "
            f"{sort_cost:,} comparisons vs k*n = {linear_cost:,} for repeated Linear Search.")


# ------------------------------------------------------------ knapsack
def _decide_knapsack(f, **_):
    kind = f["kind"]
    if kind == "fractional":
        return ("knapsack_greedy", "fractional",
                "Items can be split: Greedy by highest value/weight ratio is PROVABLY optimal "
                "(exchange argument), O(n log n).")
    if kind == "hybrid":
        return ("knapsack_hybrid", "hybrid",
                f"Mixed items: try every subset of the {f['n_indivisible']} indivisible items "
                "and fill the rest greedily with the divisible items (exact).")
    n = f["n_indivisible"]
    if f["integer_weights"] and f["dp_table_size"] <= DP_MAX_CELLS:
        return ("knapsack_dp", "dp",
                f"Integer weights and a DP table of n*(W+1) = {f['dp_table_size']:,} cells: "
                "Dynamic Programming is exact in Theta(n*W). Greedy is NOT safe for 0/1.")
    if n <= MITM_MAX_N:
        why = "weights are not integers" if not f["integer_weights"] else \
            f"the DP table would have {f['dp_table_size']:,} cells"
        return ("knapsack_mitm", "mitm",
                f"DP is not suitable ({why}), but n = {n} is small: Meet-in-the-Middle is exact "
                f"with about 2^(n/2) = {2 ** (n // 2):,} subsets per half.")
    return ("knapsack_bnb", "bnb",
            f"n = {n} is too large for DP and Meet-in-the-Middle: Branch & Bound with a greedy upper "
            "bound is exact and usually prunes well (worst case exponential; a node limit may stop it).")


# ------------------------------------------------------------ fibonacci / min-max
def _decide_fibonacci(f, **_):
    calls = f["naive_calls"]
    extra = f" Naive recursion would make {calls:,} calls." if calls is not None else ""
    return ("fib_dp", "dp", f"Bottom-up DP computes F({f['n']}) with n additions, O(1) memory.{extra}")


def _decide_min_max(f, **_):
    n = f["n"]
    if n < 2:
        return "min_max_linear", "tiny", f"n = {n}: no comparisons are needed either way."
    return ("min_max_dc", "fewer_comparisons",
            f"Divide & Conquer needs about 3n/2 - 2 comparisons (~{3 * n // 2 - 2:,}) instead of "
            f"2(n-1) = {2 * (n - 1):,} for a linear scan. Both are Theta(n); in Python the scan may still "
            "be faster in time because recursion has overhead.")


_RULES = {
    "sorting": _decide_sorting,
    "searching": _decide_searching,
    "knapsack": _decide_knapsack,
    "fibonacci": _decide_fibonacci,
    "min_max": _decide_min_max,
}


def decide(features, **options):
    problem = features["problem"]
    if problem not in _RULES:
        raise ValueError(f"no rules for problem {problem!r}")
    chosen, rule, reason = _RULES[problem](features, **options)
    available, skipped = candidates(features)
    if chosen not in available:
        raise ValueError(f"{label(chosen)} cannot run on this input: {skipped.get(chosen)}")
    return {"chosen": chosen, "label": label(chosen), "rule": rule, "reason": reason,
            "alternatives": available, "skipped": skipped}


# ------------------------------------------------------------ tests
def run_decision_tests():
    import random
    from .input_analyzer import analyze
    from ..algorithms.sorting import choose_sorting_algorithm

    # sorting rules agree with the sorting module's own chooser
    rng = random.Random(4)
    for _ in range(300):
        n = rng.choice([0, 1, 5, 32, 33, 100, 500])
        data = [rng.randint(0, 50) for _ in range(n)]
        if rng.random() < 0.4:
            data.sort()
            if n > 2 and rng.random() < 0.5:
                data[n // 2], data[n // 2 - 1] = data[n // 2 - 1], data[n // 2]
        for stable in (False, True):
            for low in (False, True):
                d = decide(analyze("sorting", data=data), stable_required=stable, low_memory=low)
                assert d["label"] == choose_sorting_algorithm(data, stable, low), (data, stable, low)

    # searching
    assert decide(analyze("searching", data=[1, 2, 3], target=2))["chosen"] == "binary_search"
    shuffled = list(range(1000)); rng.shuffle(shuffled)
    assert decide(analyze("searching", data=shuffled, target=5, queries=1))["chosen"] == "linear_search"
    assert decide(analyze("searching", data=shuffled, target=5, queries=500))["rule"] == "unsorted_many_queries"

    # knapsack
    cl = [(60, 10), (100, 20), (120, 30)]
    d = decide(analyze("knapsack", items=cl, capacity=50))
    assert d["chosen"] == "knapsack_dp" and "knapsack_greedy" not in d["alternatives"]
    assert decide(analyze("knapsack", items=[(1, 2.5), (3, 1.5)], capacity=3))["chosen"] == "knapsack_mitm"
    big = [(rng.randint(1, 100), rng.randint(10**5, 10**6)) for _ in range(60)]
    assert decide(analyze("knapsack", items=big, capacity=10**7))["chosen"] == "knapsack_bnb"
    assert decide(analyze("knapsack", items=[], capacity=50, divisible_items=cl))["chosen"] == "knapsack_greedy"
    assert decide(analyze("knapsack", items=cl[:2], capacity=50, divisible_items=cl[2:]))["chosen"] == "knapsack_hybrid"
    many = decide(analyze("knapsack", items=[(1, 1)] * 25, capacity=10))
    assert "knapsack_exhaustive" in many["skipped"]

    # fibonacci / min-max
    d = decide(analyze("fibonacci", n=35))
    assert d["chosen"] == "fib_dp" and "fib_naive" in d["skipped"]
    assert decide(analyze("min_max", data=[3, 1, 2]))["chosen"] == "min_max_dc"
    return "All decision tests passed."


if __name__ == "__main__":
    print(run_decision_tests())
