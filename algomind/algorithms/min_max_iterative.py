"""
Min-Max by a simple linear scan: the baseline the plan compares with the
Divide & Conquer version in optimization.min_max().

Comparisons (same rule as min_max): one comparison against the current min,
and one against the current max, for every element after the first
-> exactly 2(n - 1) comparisons, Theta(n) time, O(1) extra space.
Divide & Conquer needs only 3n/2 - 2 (n = 2^k), but pays for the recursion.
"""
from time import perf_counter


def min_max_iterative(arr):
    if not isinstance(arr, (list, tuple)):
        raise TypeError("arr must be a list or tuple")
    start = perf_counter()
    if len(arr) == 0:
        return _out({"min": None, "max": None}, start, 0)
    lo = hi = arr[0]
    comparisons = 0
    for x in arr[1:]:
        comparisons += 1
        if x < lo:
            lo = x
        comparisons += 1
        if x > hi:
            hi = x
    return _out({"min": lo, "max": hi}, start, comparisons)


def _out(result, start, comparisons):
    # same shape as optimization.py: extra counters inside result["counters"]
    result = dict(result, counters={"iterations": max(0, comparisons // 2)})
    return {
        "algorithm": "Min-Max (Linear Scan)",
        "result": result,
        "execution_time": round(perf_counter() - start, 6),
        "comparisons": comparisons,
        "complexity": "O(n); exactly 2(n-1) comparisons",
    }


ANALYSIS = {
    "Min-Max (Linear Scan)": {
        "recurrence": "T(n) = T(n-1) + 2,  T(1) = 0",
        "solution": "T(n) = 2(n - 1) = Theta(n)",
        "method": "Unrolling: every element after the first costs exactly 2 comparisons",
        "proof": ("T(n) = T(n-1) + 2 = T(n-2) + 4 = ... = T(1) + 2(n-1) = 2(n-1). "
                  "Divide & Conquer needs 3n/2 - 2 for n = 2^k, i.e. about 25% fewer comparisons."),
    }
}
