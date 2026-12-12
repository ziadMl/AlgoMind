"""
Optimization & Recursion Module
--------------------------------
Every function returns a dictionary in the agreed output format (top-level keys never change):
{
    "algorithm": str,
    "result": dict,            # algorithm specific (max_value / min / max / value ...)
    "execution_time": float,   # seconds
    "comparisons": int,
    "complexity": str
}

Definition of "comparisons" (same rule for every algorithm)
    Number of data comparisons: ratio / weight / capacity / value comparisons and min-max element
    comparisons. NOT counted: loop control, index / base-case tests, hash lookups and arithmetic.
Other work (recursive calls, subsets, table cells, nodes ...) is reported separately in
result["counters"], so the top-level format is unchanged.

Items format for knapsack: list of (value, weight) tuples, value >= 0, weight > 0, capacity >= 0.
Numbers may be int, float or fractions.Fraction. The EXACT algorithms (recursive, exhaustive, branch & bound,
meet-in-the-middle, hybrid) use exact arithmetic (ints, or Fractions when a float is present), with no epsilon,
so "exact" really means the optimum. A float is read as its exact binary value (0.1 + 0.2 > 0.3);
pass Fraction("0.1") for exact decimals.

Numeric policy of EVERY exact algorithm (fractional, recursive, exhaustive, branch & bound, meet-in-the-middle,
hybrid; NO float inside the algorithm or in the result):
    all inputs int      -> max_value is an int (a Fraction only when a fractional item part makes it non-integral);
    any Fraction / float -> max_value is a Fraction (a float input is read as its exact binary value).
    Fractions taken from divisible items are Fractions too (a whole item is the int 1).
    Rounding is a DISPLAY concern only: use to_display() / to_display_result() (dashboard, tables, JSON).

knapsack_hybrid(indivisible, divisible, capacity) = the task's Hybrid (0/1 subsets + greedy fractions).
knapsack_01_meet_in_middle = a different exact algorithm (one kind of item); it is NOT the task's Hybrid.
"""
import math
import statistics
import time
from fractions import Fraction
from functools import cmp_to_key


# ================================================================ helpers
def _output(name, result, start, comparisons, complexity, counters=None):
    result = dict(result)
    if counters:
        result["counters"] = dict(counters)
    return {
        "algorithm": name,
        "result": result,
        "execution_time": round(time.perf_counter() - start, 6),
        "comparisons": comparisons,
        "complexity": complexity,
    }


def _is_number(x):
    """int, float or fractions.Fraction (use Fraction("0.1") for an exact decimal), finite, not bool."""
    return isinstance(x, (int, float, Fraction)) and not isinstance(x, bool) and math.isfinite(x)


def _validate_items(items, capacity, integer_only=False):
    """Validate knapsack input BEFORE any ratio (value / weight) is computed."""
    if not isinstance(items, (list, tuple)):
        raise TypeError("items must be a list of (value, weight) pairs")
    for i, it in enumerate(items):
        if not isinstance(it, (list, tuple)) or len(it) != 2:
            raise ValueError(f"item {i} must be a (value, weight) pair, got {it!r}")
        v, w = it
        if not (_is_number(v) and _is_number(w)):
            raise TypeError(f"item {i}: value and weight must be finite numbers, got {it!r}")
        if v < 0:
            raise ValueError(f"item {i}: value must be >= 0, got {v}")
        if w <= 0:
            raise ValueError(f"item {i}: weight must be > 0 (ratio value/weight is undefined), got {w}")
        if integer_only and not isinstance(w, int):
            raise ValueError(f"item {i}: this algorithm needs integer weights, got {w}")
    if not _is_number(capacity):
        raise TypeError(f"capacity must be a finite number, got {capacity!r}")
    if capacity < 0:
        raise ValueError(f"capacity must be >= 0, got {capacity}")
    if integer_only and not isinstance(capacity, int):
        raise ValueError(f"this algorithm needs an integer capacity, got {capacity}")


def _validate_n(n, max_n, hint):
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError(f"n must be an integer, got {n!r}")
    if n < 0:
        raise ValueError(f"n must be >= 0, got {n}")
    if n > max_n:
        raise ValueError(f"n={n} is too large for this version (max {max_n}); {hint}")


class _NodeLimit(Exception):
    pass


def _exactify(items, capacity):
    """Exact arithmetic for the EXACT algorithms (no epsilon anywhere).
    - all ints          -> plain Python ints (already exact);
    - any float present -> every number becomes a Fraction. Fraction(x) is the exact binary value of the
      float, so every <=, >, + below is a mathematically exact comparison (no rounding error at all).
    Returns (items, capacity, back) where back() maps a result value to the OUTPUT type: int for all-int inputs,
    otherwise an exact Fraction (never float; rounding belongs to to_display())."""
    if isinstance(capacity, int) and all(isinstance(v, int) and isinstance(w, int) for v, w in items):
        return list(items), capacity, (lambda x: x)
    return ([(Fraction(v), Fraction(w)) for v, w in items], Fraction(capacity),
            (lambda x: Fraction(x)))


def _keep_exact(x, all_int):
    """Result type follows the input type, never float: all-int inputs -> int (or Fraction if non-integral),
    otherwise -> Fraction."""
    if all_int:
        x = Fraction(x)
        return x.numerator if x.denominator == 1 else x
    return Fraction(x)


def _all_int(items, capacity):
    return isinstance(capacity, int) and all(isinstance(v, int) and isinstance(w, int) for v, w in items)


# ---- DISPLAY LAYER (the only place where rounding / float conversion is allowed)
def to_display(x, ndigits=4):
    """Fraction -> int (if integral) or a float rounded to ndigits. Everything else is returned unchanged."""
    if isinstance(x, Fraction):
        if x.denominator == 1:
            return x.numerator
        try:
            return float(round(x, ndigits))
        except OverflowError:
            return str(x)
    return x


def to_display_result(obj, ndigits=4):
    """Deep copy of an algorithm output (dict / list / tuple) with every Fraction passed through to_display().
    The result is JSON-serialisable and the original (exact) output is left untouched."""
    if isinstance(obj, dict):
        return {k: to_display_result(v, ndigits) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_display_result(v, ndigits) for v in obj]
    return to_display(obj, ndigits)


# ---- ONE timing method for every benchmark: warm-up runs (discarded) + median of N runs
BENCH_REPEATS = 7
BENCH_WARMUP = 1


def _timed(fn, *args, repeats=1, warmup=0, **kw):
    """Run fn(*args, **kw). With repeats == 1 and warmup == 0 it is a plain call. Otherwise: `warmup` discarded
    runs, then `repeats` measured runs; the returned output is the last run with execution_time replaced by the
    MEDIAN of the measured times. Inputs are reused, so every run sees exactly the same data."""
    for _ in range(warmup):
        fn(*args, **kw)
    runs = [fn(*args, **kw) for _ in range(max(1, repeats))]
    out = runs[-1]
    if len(runs) > 1:
        out["execution_time"] = round(statistics.median(r["execution_time"] for r in runs), 6)
    return out


def _ratio_desc_cmp(items, counter):
    """Exact comparator: a before b  <=>  v_a/w_a > v_b/w_b  <=>  v_a*w_b > v_b*w_a (w > 0).
    Cross-multiplication avoids float division, so near-equal ratios are ordered correctly."""
    def cmp(a, b):
        counter[0] += 1
        lhs, rhs = items[a][0] * items[b][1], items[b][0] * items[a][1]
        return (rhs > lhs) - (rhs < lhs)
    return cmp


# ================================================================ Greedy
def fractional_knapsack(items, capacity):
    """Greedy FRACTIONAL knapsack (items are divisible). Ratios are compared by cross-multiplication
    (v_a * w_b vs v_b * w_a), never by division, and all arithmetic is exact (int / Fraction): no float."""
    _validate_items(items, capacity)
    start = time.perf_counter()
    all_int = _all_int(items, capacity)
    xitems, xcap, _ = _exactify(items, capacity)
    sort_cmps = [0]

    order = sorted(range(len(xitems)), key=cmp_to_key(_ratio_desc_cmp(xitems, sort_cmps)))  # O(n log n)

    fit_checks = 0
    total, remaining, taken = 0, xcap, []
    for i in order:
        v, w = xitems[i]
        fit_checks += 1                       # w <= remaining
        if w <= remaining:
            total += v
            remaining -= w
            taken.append((i, 1))
        else:
            fit_checks += 1                   # remaining > 0
            if remaining > 0:
                frac = Fraction(remaining, w)
                total += v * frac
                taken.append((i, frac))
            break
    return _output("Fractional Knapsack (Greedy)",
                   {"max_value": _keep_exact(total, all_int), "taken": taken},
                   start, sort_cmps[0] + fit_checks, "O(n log n)",
                   {"sort_comparisons": sort_cmps[0], "fit_checks": fit_checks})


# ================================================================ Dynamic Programming
def knapsack_01_dp(items, capacity):
    _validate_items(items, capacity, integer_only=True)
    start = time.perf_counter()
    n, comparisons = len(items), 0
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        v, w = items[i - 1]
        for c in range(capacity + 1):
            comparisons += 1                  # w <= c
            if w <= c:
                comparisons += 1              # max(...)
                dp[i][c] = max(dp[i - 1][c], dp[i - 1][c - w] + v)
            else:
                dp[i][c] = dp[i - 1][c]
    chosen, c = [], capacity
    for i in range(n, 0, -1):
        comparisons += 1                      # dp[i][c] != dp[i-1][c]
        if dp[i][c] != dp[i - 1][c]:
            chosen.append(i - 1)
            c -= items[i - 1][1]
    return _output("Knapsack 0/1 (Dynamic Programming)",
                   {"max_value": dp[n][capacity], "chosen": sorted(chosen)},
                   start, comparisons, "O(n*W)",
                   {"table_cells": n * (capacity + 1)})


# ================================================================ Recursive
def knapsack_01_recursive(items, capacity):
    _validate_items(items, capacity)
    start = time.perf_counter()
    xitems, xcap, back = _exactify(items, capacity)
    calls, comps = [0], [0]

    def solve(i, cap):
        calls[0] += 1
        if i == len(xitems) or cap == 0:      # base case (control test, not counted)
            return 0
        v, w = xitems[i]
        comps[0] += 1                         # w > cap
        if w > cap:
            return solve(i + 1, cap)
        comps[0] += 1                         # max(skip, take)
        return max(solve(i + 1, cap), v + solve(i + 1, cap - w))

    best = solve(0, xcap)
    return _output("Knapsack 0/1 (Recursive)", {"max_value": back(best)},
                   start, comps[0], "O(2^n)", {"calls": calls[0]})


# ================================================================ Exhaustive
def knapsack_01_exhaustive(items, capacity):
    _validate_items(items, capacity)
    start = time.perf_counter()
    xitems, xcap, back = _exactify(items, capacity)
    n, comparisons = len(xitems), 0
    best_val, best_set = 0, []
    for mask in range(1 << n):
        val = wt = 0
        subset = []
        for i in range(n):
            if mask >> i & 1:
                val += xitems[i][0]
                wt += xitems[i][1]
                subset.append(i)
        comparisons += 1                      # wt <= capacity
        if wt <= xcap:
            comparisons += 1                  # val > best_val
            if val > best_val:
                best_val, best_set = val, subset
    return _output("Exhaustive Search (Brute Force)",
                   {"max_value": back(best_val), "chosen": best_set},
                   start, comparisons, "O(n*2^n)", {"subsets_evaluated": 1 << n})


# ================================================================ Branch & Bound (exact)
def knapsack_01_branch_and_bound(items, capacity, node_limit=None):
    """EXACT 0/1 knapsack: recursion + greedy (fractional) upper bound. Worst case is exponential.

    Exactness guarantee (why there is NO epsilon):
      * all arithmetic is exact (ints, or Fractions when floats are given -> see _exactify);
      * items are ordered by the exact ratio (cross-multiplication), so the greedy bound is a true
        upper bound of the LP relaxation;
      * a node is pruned only when bound <= best, i.e. when it provably cannot beat the best known value.
        With integer data the bound is floored (any 0/1 completion has an integer value <= the bound).
    node_limit (optional) aborts the search: the result then has exact=False (best found so far)."""
    _validate_items(items, capacity)
    start = time.perf_counter()
    n = len(items)
    xitems, xcap, back = _exactify(items, capacity)
    integral = isinstance(xcap, int)
    sort_cmps = [0]

    order = sorted(range(n), key=cmp_to_key(_ratio_desc_cmp(xitems, sort_cmps)))
    sorted_items = [xitems[i] for i in order]
    comps, nodes = [sort_cmps[0]], [0]
    best, best_set = [0], [[]]

    def bound(i, cap, val):
        for k in range(i, n):
            v, w = sorted_items[k]
            comps[0] += 1                     # w <= cap
            if w <= cap:
                cap -= w
                val += v
            else:
                return val + ((v * cap) // w if integral else v * cap / w)
        return val

    def solve(i, cap, val, chosen):
        nodes[0] += 1
        if node_limit is not None and nodes[0] > node_limit:
            raise _NodeLimit
        comps[0] += 1                         # val > best
        if val > best[0]:
            best[0], best_set[0] = val, list(chosen)
        if i == n:
            return
        comps[0] += 1                         # bound <= best  -> prune (exact comparison)
        if bound(i, cap, val) <= best[0]:
            return
        v, w = sorted_items[i]
        comps[0] += 1                         # w <= cap
        if w <= cap:
            chosen.append(order[i])
            solve(i + 1, cap - w, val + v, chosen)
            chosen.pop()
        solve(i + 1, cap, val, chosen)

    exact = True
    try:
        solve(0, xcap, 0, [])
    except _NodeLimit:
        exact = False
    return _output("Branch & Bound (Greedy bound + Recursion)",
                   {"max_value": back(best[0]), "chosen": sorted(best_set[0]), "exact": exact},
                   start, comps[0], "O(n*2^n) worst case; often far fewer nodes",
                   {"nodes": nodes[0]})


# ================================================================ Meet-in-the-Middle (exact 0/1)
def _subsets_sorted_by_weight(half, capacity, counter):
    """All subsets of `half` with weight <= capacity as (weight, value, mask), sorted by weight.
    Built item by item: subsets + (subsets with the new item) are two sorted lists -> one linear merge."""
    subsets = [(0, 0, 0)]
    for idx, (v, w) in enumerate(half):
        with_item = []
        for sw, sv, sm in subsets:
            counter[0] += 1                   # sw + w > capacity
            if sw + w > capacity:
                break                         # list is sorted: all the rest are heavier
            with_item.append((sw + w, sv + v, sm | (1 << idx)))
        merged, a, b = [], 0, 0
        while a < len(subsets) and b < len(with_item):
            counter[0] += 1                   # merge comparison
            if subsets[a][0] <= with_item[b][0]:
                merged.append(subsets[a])
                a += 1
            else:
                merged.append(with_item[b])
                b += 1
        merged.extend(subsets[a:])
        merged.extend(with_item[b:])
        subsets = merged
    return subsets


def knapsack_01_meet_in_middle(items, capacity):
    """Exact 0/1 knapsack by Meet-in-the-Middle = Divide & Conquer (split items in 2 halves)
    + exhaustive subsets per half + sorting-by-merge + two-pointer combine.
    NOTE: this is NOT the task's "Hybrid" (see knapsack_hybrid). It only has ONE kind of item (indivisible).
    Exact for any positive weights (exact arithmetic, see _exactify), time and space O(2^(n/2))."""
    _validate_items(items, capacity)
    start = time.perf_counter()
    xitems, xcap, back = _exactify(items, capacity)
    n = len(xitems)
    half = n // 2
    comps = [0]
    left = _subsets_sorted_by_weight(xitems[:half], xcap, comps)
    right = _subsets_sorted_by_weight(xitems[half:], xcap, comps)

    # prefix_best[k] = index (in `right`) of the best-value subset among right[0..k]
    prefix_best = [0]
    for k in range(1, len(right)):
        comps[0] += 1                         # right[k].value > best prefix value
        prefix_best.append(k if right[k][1] > right[prefix_best[-1]][1] else prefix_best[-1])

    best, best_l, best_r = 0, 0, 0
    j = len(right) - 1
    for lw, lv, lm in left:                   # left is sorted by weight (ascending)
        while j >= 0:
            comps[0] += 1                     # lw + right[j].weight > capacity
            if lw + right[j][0] > xcap:
                j -= 1                        # budget only shrinks, so j never moves back up
            else:
                break
        if j < 0:
            break
        cand = lv + right[prefix_best[j]][1]
        comps[0] += 1                         # cand > best
        if cand > best:
            best, best_l, best_r = cand, lm, right[prefix_best[j]][2]

    chosen = [i for i in range(half) if best_l >> i & 1]
    chosen += [half + i for i in range(n - half) if best_r >> i & 1]
    return _output("Meet-in-the-Middle (Exact 0/1)",
                   {"max_value": back(best), "chosen": chosen},
                   start, comps[0], "O(2^(n/2))",
                   {"left_subsets": len(left), "right_subsets": len(right)})


# ================================================================ Hybrid (task definition)
def knapsack_hybrid(indivisible, divisible, capacity, max_indivisible=24):
    """HYBRID knapsack as defined in the task: ONE knapsack, TWO kinds of items.
        * indivisible items  -> taken whole or not at all   (0/1 choice, searched exhaustively)
        * divisible items    -> any fraction in [0, 1]      (filled GREEDILY by value/weight ratio)
    Algorithm: enumerate the subsets S of the indivisible items that fit (DFS, infeasible branches cut).
    For each S the remaining capacity r = C - w(S) is filled by the Greedy fractional rule over the divisible
    items; greedy is optimal for that sub-problem, so the best over all S is the global optimum (EXACT).
    The greedy part is O(log m): divisible items are sorted once and prefix sums + binary search give
    the value of the greedy fill for any r.
    Time O(m log m + 2^k log m), k = #indivisible, m = #divisible. Exact arithmetic (see _exactify).
    The result keeps the input's number type (int / Fraction, see _keep_exact): never converted to float."""
    _validate_items(indivisible, capacity)
    _validate_items(divisible, capacity)
    if len(indivisible) > max_indivisible:
        raise ValueError(f"{len(indivisible)} indivisible items: 2^k subsets is too many "
                         f"(max_indivisible={max_indivisible})")
    start = time.perf_counter()
    k, m = len(indivisible), len(divisible)
    all_int = _all_int(list(indivisible) + list(divisible), capacity)
    xall, xcap, _ = _exactify(list(indivisible) + list(divisible), capacity)
    xi, xd = xall[:k], xall[k:]

    sort_cmps = [0]
    order_d = sorted(range(m), key=cmp_to_key(_ratio_desc_cmp(xd, sort_cmps)))   # greedy order
    pw, pv = [0], [0]                                                              # prefix sums
    for j in order_d:
        pw.append(pw[-1] + xd[j][1])
        pv.append(pv[-1] + xd[j][0])
    comps = [sort_cmps[0]]
    greedy_calls, leaves = [0], [0]

    def greedy(rem):
        """Value of the greedy fractional fill of the divisible items with capacity rem.
        Returns (value, number_of_fully_taken_items)."""
        greedy_calls[0] += 1
        lo, hi = 0, m                         # largest t with pw[t] <= rem  (binary search)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            comps[0] += 1                     # pw[mid] <= rem
            if pw[mid] <= rem:
                lo = mid
            else:
                hi = mid - 1
        value = pv[lo]
        if lo < m:
            comps[0] += 1                     # rem > pw[lo]  (room left for a fraction of the next item)
            if rem > pw[lo]:
                v, w = xd[order_d[lo]]
                value += Fraction(v * (rem - pw[lo]), w) if isinstance(rem, int) else v * (rem - pw[lo]) / w
        return value, lo

    best, best_chosen, best_rem = [-1], [[]], [xcap]

    def dfs(i, rem, val, chosen):
        if i == k:
            leaves[0] += 1
            total = val + greedy(rem)[0]
            comps[0] += 1                     # total > best
            if total > best[0]:
                best[0], best_chosen[0], best_rem[0] = total, list(chosen), rem
            return
        v, w = xi[i]
        comps[0] += 1                         # w <= rem
        if w <= rem:
            chosen.append(i)
            dfs(i + 1, rem - w, val + v, chosen)
            chosen.pop()
        dfs(i + 1, rem, val, chosen)

    dfs(0, xcap, 0, [])

    # rebuild the divisible part of the best solution: whole items, then one fraction
    _, full = greedy(best_rem[0])
    taken = [(order_d[t], 1) for t in range(full)]
    if full < m and best_rem[0] > pw[full]:
        v, w = xd[order_d[full]]
        taken.append((order_d[full], Fraction(best_rem[0] - pw[full]) / w))   # exact Fraction, no float
    return _output("Hybrid (Indivisible subsets + Greedy divisible)",
                   {"max_value": _keep_exact(best[0], all_int), "chosen_indivisible": best_chosen[0],
                    "divisible_taken": taken, "exact": True},
                   start, comps[0], "O(m log m + 2^k log m)",
                   {"indivisible_subsets_evaluated": leaves[0], "greedy_calls": greedy_calls[0],
                    "sort_comparisons": sort_cmps[0]})


# ================================================================ Divide & Conquer: Min-Max
def min_max(arr):
    if not isinstance(arr, (list, tuple)):
        raise TypeError("arr must be a list or tuple")
    start = time.perf_counter()
    if len(arr) == 0:                         # empty input: nothing to compare
        return _output("Min-Max (Divide and Conquer)", {"min": None, "max": None},
                       start, 0, "O(n)", {"recursive_calls": 0})
    comps, calls = [0], [0]

    def rec(lo, hi):
        calls[0] += 1
        if lo == hi:
            return arr[lo], arr[lo]
        if hi == lo + 1:
            comps[0] += 1
            return (arr[lo], arr[hi]) if arr[lo] < arr[hi] else (arr[hi], arr[lo])
        mid = (lo + hi) // 2
        lmin, lmax = rec(lo, mid)
        rmin, rmax = rec(mid + 1, hi)
        comps[0] += 2                         # min(lmin, rmin) and max(lmax, rmax)
        return min(lmin, rmin), max(lmax, rmax)

    mn, mx = rec(0, len(arr) - 1)
    return _output("Min-Max (Divide and Conquer)", {"min": mn, "max": mx},
                   start, comps[0], "O(n)", {"recursive_calls": calls[0]})


# ================================================================ Fibonacci  F(0)=0, F(1)=1
def fibonacci_recursive(n):
    _validate_n(n, 40, "naive recursion is exponential; use fibonacci_memo or fibonacci_dp")
    start = time.perf_counter()
    calls, adds = [0], [0]

    def fib(k):
        calls[0] += 1
        if k < 2:
            return k
        adds[0] += 1
        return fib(k - 1) + fib(k - 2)

    val = fib(n)
    return _output("Fibonacci (Naive Recursive)", {"n": n, "value": val},
                   start, 0, "O(phi^n) ~ O(1.618^n)",
                   {"calls": calls[0], "additions": adds[0]})


def fibonacci_memo(n):
    """Top-down Dynamic Programming (Memoization)."""
    _validate_n(n, 900, "recursion depth is limited; use fibonacci_dp")
    start = time.perf_counter()
    memo = {0: 0, 1: 1}
    calls, hits, adds = [0], [0], [0]

    def fib(k):
        calls[0] += 1
        if k in memo:
            hits[0] += 1
            return memo[k]
        memo[k] = fib(k - 1) + fib(k - 2)
        adds[0] += 1
        return memo[k]

    val = fib(n)
    return _output("Fibonacci (Memoization - Top-down DP)", {"n": n, "value": val},
                   start, 0, "O(n)",
                   {"calls": calls[0], "cache_hits": hits[0], "additions": adds[0]})


def fibonacci_dp(n):
    """Bottom-up Dynamic Programming (O(1) extra space)."""
    _validate_n(n, 10**6, "result would be extremely large")
    start = time.perf_counter()
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return _output("Fibonacci (Bottom-up DP)", {"n": n, "value": a},
                   start, 0, "O(n)", {"iterations": n, "additions": n})


def compare_fibonacci(n, repeats=1, warmup=0):
    """Recursive vs Dynamic Programming (slowest first). repeats > 1 -> median time (see _timed)."""
    runs = [_timed(f, n, repeats=repeats, warmup=warmup)
            for f in (fibonacci_recursive, fibonacci_memo, fibonacci_dp)]
    return sorted(runs, key=lambda r: r["execution_time"], reverse=True)


def compare_knapsack_solutions(items, capacity, include_slow=True, repeats=1, warmup=0):
    """Exact 0/1 solutions side by side, slowest first. Needs integer weights (because of the DP).
    repeats > 1 -> median time of `repeats` runs on the SAME items (see _timed)."""
    fns = []
    if include_slow:
        fns += [knapsack_01_exhaustive, knapsack_01_recursive]
    fns += [knapsack_01_dp, knapsack_01_branch_and_bound, knapsack_01_meet_in_middle]
    runs = [_timed(f, items, capacity, repeats=repeats, warmup=warmup) for f in fns]
    return sorted(runs, key=lambda r: r["execution_time"], reverse=True)


# ================================================================ Recurrence Relations & Proofs
ANALYSIS = {
    "Fractional Knapsack (Greedy)": {
        "recurrence": "T(n) = T_sort(n) + n  (no recursion)",
        "solution": "Theta(n log n)",
        "method": "Sorting dominates: n log n + n = Theta(n log n)",
        "proof": ("Greedy-choice (exchange argument): if an optimal solution takes weight eps of item j "
                  "while a higher-ratio item i (r_i >= r_j) is not full, moving eps from j to i changes the "
                  "value by eps*(r_i - r_j) >= 0. So taking items by descending ratio is optimal."),
    },
    "Knapsack 0/1 (Dynamic Programming)": {
        "recurrence": "dp[i][c] = max(dp[i-1][c], dp[i-1][c-w_i] + v_i)",
        "solution": "Theta(n*W) time, Theta(n*W) space",
        "method": "n*(W+1) subproblems, each solved in O(1)",
        "proof": ("Optimal substructure: the best solution on the first i items is either the best on i-1 items "
                  "(item i skipped) or v_i + the best on i-1 items with capacity c-w_i (item i taken). "
                  "Correctness follows by induction on i. Pseudo-polynomial: W is exponential in its bit-length."),
    },
    "Knapsack 0/1 (Recursive)": {
        "recurrence": "T(n) = 2T(n-1) + 1,  T(0) = 1",
        "solution": "T(n) = 2^(n+1) - 1 = Theta(2^n) calls in the worst case",
        "method": "Unrolling / Substitution",
        "proof": ("T(n) = 2T(n-1)+1 = 2^k T(n-k) + (2^k - 1). Put k = n: T(n) = 2^n*1 + 2^n - 1 = 2^(n+1) - 1. "
                  "Each item has two branches (take / skip). Branches that do not fit are cut, so the measured "
                  "number of calls is at most this bound."),
    },
    "Exhaustive Search (Brute Force)": {
        "recurrence": "T(n) = 2^n * O(n)",
        "solution": "Theta(n * 2^n)",
        "method": "Counting: 2^n subsets, each evaluated in O(n)",
        "proof": "A set of n items has exactly 2^n subsets, and checking value/weight of one subset costs O(n).",
    },
    "Branch & Bound (Greedy bound + Recursion)": {
        "recurrence": "N(n) = 2N(n-1) + 1 nodes (worst case, no pruning); each node costs O(n) for the bound",
        "solution": "N(n) <= 2^(n+1) - 1 nodes  ->  O(n * 2^n) worst case (+ O(n log n) sort); usually far fewer nodes",
        "method": "Prune a node only when UB(node) <= best, with UB = greedy fractional bound in EXACT arithmetic",
        "proof": ("Exactness. (1) Items are sorted by the exact ratio (cross-multiplication), so the greedy fill is the "
                  "optimum of the LP relaxation of the remaining sub-problem (exchange argument) and therefore "
                  "UB >= value of every 0/1 completion of the node. (2) Integer data: every completion is an integer, "
                  "so it is <= floor(UB); the code compares floor(UB) <= best using integer arithmetic. "
                  "(3) Float data: numbers are converted to Fractions (their exact binary values), so every "
                  "comparison is mathematically exact. (4) Hence a pruned node can never contain a value > best, and "
                  "the unpruned tree contains every feasible solution: the result is the optimum. "
                  "There is deliberately NO epsilon: the earlier test `UB <= best + 1e-9` is unsafe, because a node "
                  "with UB in (best, best + 1e-9] may hold a better solution (found: values 1.0000000008 vs "
                  "1.000000001 -> result lower than the optimum by 4e-10; see test_bnb_no_epsilon). "
                  "Complexity: bound is weak when ratios are nearly equal (subset-sum-like), then nothing is pruned "
                  "(see benchmark_branch_and_bound_worst_case)."),
    },
    "Meet-in-the-Middle (Exact 0/1)": {
        "recurrence": "G(m) = G(m-1) + Theta(2^(m-1)) to build the sorted subsets of m = n/2 items",
        "solution": "G(m) = Theta(2^m), so total Theta(2^(n/2)) time and Theta(2^(n/2)) space",
        "method": "Divide & Conquer (2 halves) + exhaustive subsets per half + linear merge + two-pointer combine",
        "proof": ("Any solution is X = X_L + X_R. For a fixed X_L the best X_R is the best-value subset of the right "
                  "half with weight <= C - w(X_L): a prefix maximum over the weight-sorted right list. As w(X_L) "
                  "grows the allowed budget shrinks, so the pointer only moves down (two-pointer, linear). "
                  "Adding one item merges two sorted lists of size 2^(k-1), which costs Theta(2^k); the sum over "
                  "k = 1..m is Theta(2^m). Every candidate pair is covered, so the result is exact. "
                  "This is NOT the task's Hybrid (it has a single kind of item)."),
    },
    "Hybrid (Indivisible subsets + Greedy divisible)": {
        "recurrence": "E(k) = 2E(k-1) + O(1) DFS nodes over the k indivisible items; leaf cost O(log m); sort O(m log m)",
        "solution": "T(k, m) = O(m log m + 2^k log m)   (at most 2^k leaves, 2^(k+1) - 1 nodes)",
        "method": "Enumerate feasible subsets S of indivisible items; complete each with Greedy on divisible items",
        "proof": ("Let (S*, f*) be optimal (S* indivisible subset, f* in [0,1]^m fractions). For the fixed set S* the "
                  "remaining capacity is r = C - w(S*), and the best f is the optimum of a fractional knapsack with "
                  "capacity r, which Greedy by descending ratio solves exactly (exchange argument). So "
                  "val(S*) + G(r) >= value(S*, f*). The DFS visits every S with w(S) <= C (a branch with w(S) > C "
                  "is cut; weights are > 0, so every superset is infeasible too), hence max_S [val(S) + G(C - w(S))] "
                  "equals the optimum: the algorithm is exact. G(r) = pv[t] + partial fraction, where t is the largest "
                  "index with prefix weight pw[t] <= r (binary search, O(log m)). At most ONE divisible item is "
                  "fractional. Special cases: no divisible items -> exact 0/1; no indivisible items -> Fractional Knapsack."),
    },
    "Min-Max (Divide and Conquer)": {
        "recurrence": "T(n) = T(ceil(n/2)) + T(floor(n/2)) + 2,  T(1) = 0,  T(2) = 1   (as implemented)",
        "solution": "3n/2 - 2 <= T(n) <= 5n/3 - 2 for n >= 2  =>  Theta(n);  T(n) = 3n/2 - 2 exactly when n = 2^k",
        "method": "Master Theorem: a=2, b=2, f(n)=Theta(1) = O(n^(log_2 2 - e)) with e=1 -> Case 1 -> Theta(n)",
        "proof": ("Lower/upper bounds by induction (n >= 4, both halves >= 2): T(n) = T(a) + T(b) + 2 with a + b = n, so "
                  "T(n) >= (3a/2 - 2) + (3b/2 - 2) + 2 = 3n/2 - 2 and T(n) <= (5a/3 - 2) + (5b/3 - 2) + 2 = 5n/3 - 2; "
                  "bases T(2) = 1, T(3) = 3 satisfy both. For n = 2^k the halves are equal and T(n) = 2T(n/2) + 2 "
                  "gives 3n/2 - 2. The upper bound is reached when n = 3*2^k. A naive scan needs 2(n-1) comparisons. "
                  "Note: the information-theoretic optimum is ceil(3n/2) - 2; this split is optimal for n = 2^k only "
                  "(e.g. n = 6 needs 8 instead of 7). Empty input: 0 comparisons, min = max = None."),
    },
    "Fibonacci (Naive Recursive)": {
        "recurrence": "T(n) = T(n-1) + T(n-2) + 1,  T(0) = T(1) = 1  (T = number of calls)",
        "solution": "T(n) = 2F(n+1) - 1 = Theta(phi^n),  phi = (1+sqrt(5))/2 ~ 1.618",
        "method": "Characteristic equation x^2 = x + 1 -> x = phi or (1-sqrt(5))/2; the dominant root is phi",
        "proof": ("Induction: T(2) = 3 = 2F(3)-1. If T(k) = 2F(k+1)-1 for k<n, then "
                  "T(n) = (2F(n)-1) + (2F(n-1)-1) + 1 = 2F(n+1) - 1. And F(n) = Theta(phi^n) (Binet)."),
    },
    "Fibonacci (Memoization - Top-down DP)": {
        "recurrence": "T(n) = T(n-1) + O(1)  (the F(n-2) call is a table lookup)",
        "solution": "Theta(n) time, Theta(n) space; measured exactly: calls = 2n-1, cache hits = n, additions = n-1 (n >= 1)",
        "method": "Only n+1 distinct subproblems, each computed once",
        "proof": "Overlapping subproblems: F(k) is computed once and reused, so total work = number of distinct states = n+1.",
    },
    "Fibonacci (Bottom-up DP)": {
        "recurrence": "T(n) = T(n-1) + O(1)",
        "solution": "Theta(n) time, Theta(1) space",
        "method": "Single loop keeping only the last two values",
        "proof": "The loop runs n times with O(1) work per iteration.",
    },
}


def get_analysis(name=None):
    return ANALYSIS if name is None else ANALYSIS[name]


def print_analysis():
    for name, a in ANALYSIS.items():
        print(f"\n=== {name} ===")
        for k in ("recurrence", "solution", "method", "proof"):
            print(f"  {k:>10}: {a[k]}")


# ================================================================ Benchmarking
def _table(rows, headers):
    widths = [max(len(str(h)), *(len(str(r[i])) for r in rows)) for i, h in enumerate(headers)]
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    fmt = "| " + " | ".join("{:<%d}" % w for w in widths) + " |"
    out = [line, fmt.format(*headers), line]
    out += [fmt.format(*[str(c) for c in r]) for r in rows]
    out.append(line)
    return "\n".join(out)


def _fmt_counters(d):
    return ", ".join(f"{k}={v}" for k, v in d.items())


def _problem_kind(algorithm):
    """Fractional / 0-1 / Hybrid are three DIFFERENT problems (different constraints), see BENCHMARK_NOTES."""
    if algorithm.startswith("Fractional"):
        return "Fractional (items divisible)"
    if algorithm.startswith("Hybrid"):
        return "Hybrid (both kinds)"
    return "0/1 (items indivisible)"


BENCHMARK_NOTES = {
    "timing": (f"Every time is the MEDIAN of {BENCH_REPEATS} runs after {BENCH_WARMUP} discarded warm-up run(s), "
               "on identical data (fixed seeds, the same instance is given to every algorithm of a row group)."),
    "fractional_vs_01": ("Fractional Knapsack and 0/1 Knapsack solve two DIFFERENT problems: fractional lets an item "
                         "be split (so its optimum is an UPPER BOUND of the 0/1 optimum), 0/1 takes an item whole or "
                         "not at all. They are NOT interchangeable algorithms; they are timed side by side only to "
                         "show the price of the stricter 0/1 constraint (O(n log n) vs O(n*W))."),
    "branch_and_bound": ("Branch & Bound is fast on RANDOM data because pruning is strong, but its worst case is still "
                         "exponential: O(n*2^n). The number of nodes depends on the data and on the quality of the "
                         "bound. See 'bnb_worst_case' (subset-sum-like instances) where nothing can be pruned and "
                         "nodes grow like 2^n; a node_limit that stops the search gives exact=False."),
    "precision": ("max_value of Fractional / Hybrid is exact (int or Fraction); the tables round it for display only."),
}


def _knap_row(r, **extra):
    row = dict(extra)
    row.update({"algorithm": r["algorithm"], "problem": _problem_kind(r["algorithm"]),
                "max_value": r["result"]["max_value"],
                "exact": r["result"].get("exact", True), "time_s": r["execution_time"],
                "comparisons": r["comparisons"],
                "counters": _fmt_counters(r["result"].get("counters", {}))})
    return row


def _random_items(n, rng):
    return [(rng.randint(1, 100), rng.randint(1, 30)) for _ in range(n)]


def _hard_items(n, rng):
    """Subset-sum-like instance (value = weight, even weights, odd capacity): the greedy bound is
    always equal to the capacity, so Branch & Bound can never prune."""
    weights = [2 * rng.randint(5, 15) for _ in range(n)]
    cap = sum(weights) // 2 | 1
    return [(w, w) for w in weights], cap


def benchmark_knapsack(sizes=(8, 12, 16, 18), seed=42, repeats=BENCH_REPEATS, warmup=BENCH_WARMUP):
    """Small sizes: every exact solution (they must all return the same optimal value)."""
    import random
    rng = random.Random(seed)
    rows = []
    for n in sizes:
        items = _random_items(n, rng)
        cap = sum(w for _, w in items) // 2
        results = compare_knapsack_solutions(items, cap, repeats=repeats, warmup=warmup)
        assert len({r["result"]["max_value"] for r in results}) == 1
        rows += [_knap_row(r, n=n, capacity=cap) for r in results]
    return rows


def benchmark_large(sizes=(50, 100, 200, 400), seed=7, node_limit=2_000_000,
                    repeats=BENCH_REPEATS, warmup=BENCH_WARMUP):
    """Large RANDOM instances (the easy case for pruning): Greedy, DP, Branch & Bound.
    NOTE: Fractional (divisible items) is a different, relaxed problem: its value is an upper bound of the 0/1
    optimum, so it is shown with its own 'problem' label and is not an alternative algorithm for 0/1."""
    import random
    rng = random.Random(seed)
    rows = []
    for n in sizes:
        items = _random_items(n, rng)
        cap = sum(w for _, w in items) // 2
        fr = _timed(fractional_knapsack, items, cap, repeats=repeats, warmup=warmup)
        dp = _timed(knapsack_01_dp, items, cap, repeats=repeats, warmup=warmup)
        bb = _timed(knapsack_01_branch_and_bound, items, cap, node_limit, repeats=repeats, warmup=warmup)
        assert fr["result"]["max_value"] >= dp["result"]["max_value"]      # relaxation >= 0/1 optimum
        rows += [_knap_row(r, n=n, capacity=cap) for r in (fr, dp, bb)]
    return rows


def benchmark_meet_in_middle(sizes=(20, 24, 28, 32, 36), seed=11, repeats=BENCH_REPEATS, warmup=BENCH_WARMUP):
    """Meet-in-the-Middle vs Branch & Bound vs DP on random instances."""
    import random
    rng = random.Random(seed)
    rows = []
    for n in sizes:
        items = _random_items(n, rng)
        cap = sum(w for _, w in items) // 2
        rs = [_timed(f, items, cap, repeats=repeats, warmup=warmup)
              for f in (knapsack_01_meet_in_middle, knapsack_01_branch_and_bound, knapsack_01_dp)]
        assert len({r["result"]["max_value"] for r in rs}) == 1
        rows += [_knap_row(r, n=n, capacity=cap) for r in rs]
    return rows


def benchmark_branch_and_bound_worst_case(sizes=(10, 12, 14, 16, 18), seed=5, node_limit=600_000,
                                          repeats=BENCH_REPEATS, warmup=BENCH_WARMUP):
    """Hard (subset-sum-like) instances: Branch & Bound explores ~2^n nodes, Meet-in-the-Middle ~2^(n/2)."""
    import random
    rng = random.Random(seed)
    rows = []
    for n in sizes:
        items, cap = _hard_items(n, rng)
        bnb = _timed(knapsack_01_branch_and_bound, items, cap, node_limit, repeats=repeats, warmup=warmup)
        hyb = _timed(knapsack_01_meet_in_middle, items, cap, repeats=repeats, warmup=warmup)
        dp = _timed(knapsack_01_dp, items, cap, repeats=repeats, warmup=warmup)
        assert hyb["result"]["max_value"] == dp["result"]["max_value"]
        if bnb["result"]["exact"]:
            assert bnb["result"]["max_value"] == dp["result"]["max_value"]
        rows += [_knap_row(r, n=n, capacity=cap) for r in (bnb, hyb, dp)]
    return rows


def benchmark_hybrid_task(ks=(8, 12, 14, 16, 18), m=500, seed=21, repeats=BENCH_REPEATS, warmup=BENCH_WARMUP):
    """Task Hybrid (indivisible subsets + greedy divisible): time should double when k grows by 1
    (2^k leaves) and grow only ~log m with the number of divisible items m."""
    import random
    rng = random.Random(seed)
    rows = []
    for k in ks:
        ind, div = _random_items(k, rng), _random_items(m, rng)
        cap = sum(w for _, w in ind) // 2 + 50
        r = _timed(knapsack_hybrid, ind, div, cap, repeats=repeats, warmup=warmup)
        relax = fractional_knapsack(ind + div, cap)["result"]["max_value"]   # everything divisible (upper bound)
        assert r["result"]["max_value"] <= relax                              # exact comparison, no tolerance
        rows.append({"k_indivisible": k, "m_divisible": m, "capacity": cap, "max_value": r["result"]["max_value"],
                     "all_divisible_bound": relax, "time_s": r["execution_time"], "comparisons": r["comparisons"],
                     "counters": _fmt_counters(r["result"]["counters"])})
    return rows


def benchmark_hybrid_task_vs_m(ms=(100, 1000, 10000, 100000), k=10, seed=22,
                               repeats=BENCH_REPEATS, warmup=BENCH_WARMUP):
    """Fixed k = 10 (1024 leaves): growth with the number of divisible items m (sort m log m + 2^k log m)."""
    import random
    rng = random.Random(seed)
    rows = []
    for m_ in ms:
        ind, div = _random_items(k, rng), _random_items(m_, rng)
        cap = sum(w for _, w in ind) // 2 + 50
        r = _timed(knapsack_hybrid, ind, div, cap, repeats=repeats, warmup=warmup)
        rows.append({"k_indivisible": k, "m_divisible": m_, "time_s": r["execution_time"],
                     "comparisons": r["comparisons"], "counters": _fmt_counters(r["result"]["counters"])})
    return rows


def benchmark_fibonacci(ns=(10, 20, 25, 30), repeats=BENCH_REPEATS, warmup=BENCH_WARMUP):
    rows = []
    for n in ns:
        for r in compare_fibonacci(n, repeats=repeats, warmup=warmup):
            rows.append({"n": n, "algorithm": r["algorithm"], "value": r["result"]["value"],
                         "time_s": r["execution_time"], "comparisons": r["comparisons"],
                         "counters": _fmt_counters(r["result"]["counters"])})
    return rows


def benchmark_min_max(sizes=(100, 1000, 10000, 100000), seed=3, repeats=BENCH_REPEATS, warmup=BENCH_WARMUP):
    import random
    rng = random.Random(seed)
    rows = []
    for n in sizes:
        arr = [rng.randint(-10**6, 10**6) for _ in range(n)]
        r = _timed(min_max, arr, repeats=repeats, warmup=warmup)
        assert (r["result"]["min"], r["result"]["max"]) == (min(arr), max(arr))
        rows.append({"n": n, "time_s": r["execution_time"], "comparisons": r["comparisons"],
                     "naive_2(n-1)": 2 * (n - 1), "complexity": r["complexity"]})
    return rows


def empirical_fib_growth(ns=range(15, 27)):
    """calls(n+1)/calls(n) should approach phi = 1.618 (experimental check of the recurrence)."""
    calls = {n: fibonacci_recursive(n)["result"]["counters"]["calls"] for n in list(ns) + [max(ns) + 1]}
    return [(n, calls[n], round(calls[n + 1] / calls[n], 4)) for n in ns]


def run_all_benchmarks(verbose=True, repeats=BENCH_REPEATS, warmup=BENCH_WARMUP):
    """All benchmarks with ONE timing rule: `warmup` discarded runs + median of `repeats` runs (default 1 + 7)."""
    kw = {"repeats": repeats, "warmup": warmup}
    data = {
        "knapsack_small": benchmark_knapsack(**kw),
        "knapsack_large_random": benchmark_large(**kw),
        "meet_in_middle_vs_bnb": benchmark_meet_in_middle(**kw),
        "bnb_worst_case": benchmark_branch_and_bound_worst_case(**kw),
        "hybrid_task": benchmark_hybrid_task(**kw),
        "hybrid_task_vs_m": benchmark_hybrid_task_vs_m(**kw),
        "fibonacci": benchmark_fibonacci(**kw),
        "min_max": benchmark_min_max(**kw),
        "fib_growth": empirical_fib_growth(),
    }
    if verbose:
        for name, text in BENCHMARK_NOTES.items():
            print(f"[note:{name}] {text}")
        for key, rows in data.items():
            print(f"\n##### {key} #####")
            if key == "fib_growth":
                print(_table([list(r) for r in rows], ["n", "calls(n)", "calls(n+1)/calls(n)"]))
            else:
                headers = list(rows[0].keys())
                print(_table([[to_display(r[h]) for h in headers] for r in rows], headers))   # rounding: display only
    return data


# ================================================================ Tests
def _expect(exc, fn, *args, **kw):
    try:
        fn(*args, **kw)
    except exc:
        return
    raise AssertionError(f"{fn.__name__}{args} should raise {exc.__name__}")


def run_correctness_tests():
    import random
    rng = random.Random(1)

    # 1) random integer instances: every exact solution agrees and every "chosen" set is valid
    for _ in range(60):
        n = rng.randint(0, 11)
        items = [(rng.randint(0, 50), rng.randint(1, 15)) for _ in range(n)]
        cap = rng.randint(0, 40)
        results = compare_knapsack_solutions(items, cap)
        assert len({r["result"]["max_value"] for r in results}) == 1, (items, cap)
        for r in results:
            ch = r["result"].get("chosen")
            if ch is not None:
                assert len(set(ch)) == len(ch)
                assert sum(items[i][1] for i in ch) <= cap
                assert sum(items[i][0] for i in ch) == r["result"]["max_value"], r["algorithm"]

    # 2) float weights (no DP): Meet-in-the-Middle, Branch & Bound, Exhaustive agree
    for _ in range(40):
        n = rng.randint(1, 11)
        items = [(rng.randint(1, 50), round(rng.uniform(0.5, 9), 2)) for _ in range(n)]
        cap = round(rng.uniform(1, 30), 2)
        vals = {knapsack_01_exhaustive(items, cap)["result"]["max_value"],
                knapsack_01_branch_and_bound(items, cap)["result"]["max_value"],
                knapsack_01_meet_in_middle(items, cap)["result"]["max_value"]}
        assert len(vals) == 1, (items, cap, vals)

    # 3) hard instances: B&B, Meet-in-the-Middle and DP agree
    for n in (8, 10, 12):
        items, cap = _hard_items(n, rng)
        assert (knapsack_01_branch_and_bound(items, cap)["result"]["max_value"]
                == knapsack_01_meet_in_middle(items, cap)["result"]["max_value"]
                == knapsack_01_dp(items, cap)["result"]["max_value"])

    # 4) known cases and empty input
    cl = [(60, 10), (100, 20), (120, 30)]
    assert fractional_knapsack(cl, 50)["result"]["max_value"] == 240.0
    assert knapsack_01_dp(cl, 50)["result"]["max_value"] == 220
    assert knapsack_01_meet_in_middle(cl, 50)["result"]["chosen"] == [1, 2]
    for fn in (fractional_knapsack, knapsack_01_dp, knapsack_01_recursive, knapsack_01_exhaustive,
               knapsack_01_branch_and_bound, knapsack_01_meet_in_middle):
        assert fn([], 10)["result"]["max_value"] == 0, fn.__name__
        assert fn(cl, 0)["result"]["max_value"] == 0, fn.__name__

    # 5) input validation (done before any value / weight ratio is computed)
    for fn in (fractional_knapsack, knapsack_01_dp, knapsack_01_recursive, knapsack_01_exhaustive,
               knapsack_01_branch_and_bound, knapsack_01_meet_in_middle):
        _expect(ValueError, fn, [(10, 0)], 5)          # zero weight
        _expect(ValueError, fn, [(10, -3)], 5)         # negative weight
        _expect(ValueError, fn, [(-10, 3)], 5)         # negative value
        _expect(ValueError, fn, [(10, 3)], -1)         # negative capacity
        _expect(ValueError, fn, [(10, 3, 1)], 5)       # malformed item
        _expect(TypeError, fn, [("a", 3)], 5)          # non-number
        _expect(TypeError, fn, [(10, float("nan"))], 5)
        _expect(TypeError, fn, "items", 5)
        _expect(TypeError, fn, [(10, 3)], None)
    _expect(ValueError, knapsack_01_dp, [(10, 2.5)], 5)  # DP needs integer weights

    # 6) comparison counters follow one definition
    fk = fractional_knapsack(cl, 50)
    c = fk["result"]["counters"]
    assert fk["comparisons"] == c["sort_comparisons"] + c["fit_checks"]
    assert knapsack_01_exhaustive(cl, 50)["result"]["counters"]["subsets_evaluated"] == 8
    assert knapsack_01_recursive(cl, 50)["result"]["counters"]["calls"] <= 2 ** 4 - 1

    # 7) Branch & Bound node limit
    items, cap = _hard_items(14, rng)
    lim = knapsack_01_branch_and_bound(items, cap, node_limit=100)
    assert lim["result"]["exact"] is False and lim["result"]["counters"]["nodes"] == 101

    # 8) Fibonacci: 3 versions agree, naive calls = 2F(n+1) - 1, no data comparisons
    for n in range(0, 21):
        assert len({r["result"]["value"] for r in compare_fibonacci(n)}) == 1
    f = [0, 1]
    for _ in range(95):
        f.append(f[-1] + f[-2])
    for n in range(0, 25):
        r = fibonacci_recursive(n)
        assert r["result"]["counters"]["calls"] == 2 * f[n + 1] - 1
        assert r["comparisons"] == 0
    assert fibonacci_dp(90)["result"]["value"] == f[90]
    assert fibonacci_memo(90)["result"]["value"] == f[90]
    _expect(ValueError, fibonacci_recursive, -1)
    _expect(ValueError, fibonacci_recursive, 41)
    _expect(ValueError, fibonacci_memo, 901)
    _expect(TypeError, fibonacci_dp, 3.5)
    _expect(TypeError, fibonacci_dp, True)

    # 9) Min-Max: normal, single, duplicates, negatives, EMPTY list
    r = min_max([3, 9, -2, 7, 5])["result"]
    assert (r["min"], r["max"]) == (-2, 9)
    r = min_max([4])
    assert (r["result"]["min"], r["result"]["max"], r["comparisons"]) == (4, 4, 0)
    r = min_max([5, 5, 5])["result"]
    assert (r["min"], r["max"]) == (5, 5)
    for empty in ([], ()):
        r = min_max(empty)
        assert (r["result"]["min"], r["result"]["max"], r["comparisons"]) == (None, None, 0)
    _expect(TypeError, min_max, None)
    _expect(TypeError, min_max, "abc")
    for n in (2, 4, 8, 16, 64, 1024):
        assert min_max(list(range(n)))["comparisons"] == 3 * n // 2 - 2

    # 10) EPSILON / exactness of Branch & Bound  (point 2 of the review)
    #     Reference = plain brute force with Fractions, written independently of _exactify.
    def ref01(its, cap):
        best = Fraction(0)
        for mask in range(1 << len(its)):
            v = w = Fraction(0)
            for i, (iv, iw) in enumerate(its):
                if mask >> i & 1:
                    v += Fraction(iv)
                    w += Fraction(iw)
            if w <= Fraction(cap) and v > best:
                best = v
        return best

    exact_solvers = (knapsack_01_branch_and_bound, knapsack_01_meet_in_middle,
                     knapsack_01_exhaustive, knapsack_01_recursive)
    # 10a) regression: with the old `bound <= best + 1e-9` rule this instance returned 2.000000001 (< optimum)
    tricky = [(1.0000000008, 2), (1.0000000004, 2), (1.0000000002, 4), (1.0000000004, 1), (1.0000000006, 1)]
    want = ref01(tricky, 3)                                           # exact Fraction
    assert float(want) == 2.0000000014
    for fn in exact_solvers:
        got = fn(tricky, 3)["result"]["max_value"]
        assert got == want, (fn.__name__, got, want)
    # 10b) fuzz: values that differ by ~1e-10 (all inside the old tolerance), float and decimal weights
    for _ in range(400):
        n = rng.randint(2, 8)
        its = [(1 + rng.randint(0, 6) * 2e-10, rng.choice([1, 2, 3, 4, 0.5, 1.5, 0.1, 0.2, 0.3])) for _ in range(n)]
        cap = rng.choice([1, 2, 3, 3.5, 0.3, 0.6, 5])
        want = ref01(its, cap)
        for fn in exact_solvers:
            assert fn(its, cap)["result"]["max_value"] == want, (fn.__name__, its, cap)
    # 10c) decimals: floats are exact binary values (0.1 + 0.2 > 0.3 exactly); Fraction("0.1") is an exact decimal
    d = [(5, 0.1), (7, 0.2)]
    assert knapsack_01_branch_and_bound(d, 0.3)["result"]["max_value"] == 7       # both do not fit (as floats)
    dq = [(5, Fraction("0.1")), (7, Fraction("0.2"))]
    for fn in exact_solvers:
        assert fn(dq, Fraction("0.3"))["result"]["max_value"] == 12, fn.__name__  # both fit exactly
    # 10d) integers with huge values: no float is involved at all
    big = [(10**18 + 1, 3), (10**18, 2), (10**18 + 2, 4)]
    assert knapsack_01_branch_and_bound(big, 5)["result"]["max_value"] == 2 * 10**18 + 1 == \
        knapsack_01_meet_in_middle(big, 5)["result"]["max_value"]

    # 10e) exact solvers never return a float: big numbers, Fraction and float inputs keep the exact value
    M = 10 ** 18
    big_i = [(M + 1, 3), (M, 2), (M + 2, 4), (M + 3, 3)]
    for fn in exact_solvers:                                         # integers: plain int, exact
        v = fn(big_i, 6)["result"]["max_value"]
        assert type(v) is int and v == ref01(big_i, 6), fn.__name__
    big_f = [(Fraction(M + 1, 3), Fraction(1, 3)), (Fraction(M, 7), Fraction(2, 7)), (Fraction(2 * M + 1, 9), Fraction(5, 9))]
    for fn in exact_solvers:                                         # Fractions: exact Fraction, not rounded
        v = fn(big_f, Fraction(7, 9))["result"]["max_value"]
        assert type(v) is Fraction and v == ref01(big_f, Fraction(7, 9)), fn.__name__
        assert v != float(v)                                         # a float could not hold this value
    big_fl = [(1e18 + 1024, 0.1), (3.5e17, 0.2), (2.0 ** -30, 0.5), (1e-10, 0.3)]
    for fn in exact_solvers:                                         # floats: exact sum of the binary values
        v = fn(big_fl, 0.7)["result"]["max_value"]
        assert type(v) is Fraction and v == ref01(big_fl, 0.7), fn.__name__
    mixed = [(M + 1, Fraction(1, 3)), (7, 0.5), (5, 2)]              # int + Fraction + float in one instance
    for fn in exact_solvers:
        v = fn(mixed, 3)["result"]["max_value"]
        assert type(v) is Fraction and v == ref01(mixed, 3), fn.__name__
    # the old behaviour (float(x)) really lost digits on this kind of value
    assert float(ref01(big_f, Fraction(7, 9))) != ref01(big_f, Fraction(7, 9))
    # display layer is the only rounding point
    d = to_display_result(knapsack_01_branch_and_bound(big_f, Fraction(7, 9)))
    assert isinstance(d["result"]["max_value"], float)

    # 11) HYBRID as defined in the task: indivisible subsets + greedy over divisible items
    def ref_hybrid(ind, div, cap):
        order = sorted(range(len(div)), key=lambda j: Fraction(div[j][0]) / Fraction(div[j][1]), reverse=True)
        best = Fraction(0)
        for mask in range(1 << len(ind)):
            v = w = Fraction(0)
            for i, (iv, iw) in enumerate(ind):
                if mask >> i & 1:
                    v += Fraction(iv)
                    w += Fraction(iw)
            rem = Fraction(cap) - w
            if rem < 0:
                continue
            for j in order:
                dv, dw = Fraction(div[j][0]), Fraction(div[j][1])
                take = min(rem, dw)
                v += dv * take / dw
                rem -= take
                if rem == 0:
                    break
            best = max(best, v)
        return best

    def check_hybrid_solution(ind, div, cap, r):
        res = r["result"]
        chosen, taken = res["chosen_indivisible"], res["divisible_taken"]
        assert len(set(chosen)) == len(chosen) and all(0 <= i < len(ind) for i in chosen)
        assert len({j for j, _ in taken}) == len(taken)
        assert all(0 < f <= 1 for _, f in taken)
        assert sum(1 for _, f in taken if f < 1) <= 1                    # at most one fractional item
        weight = sum(Fraction(ind[i][1]) for i in chosen) + sum(Fraction(div[j][1]) * Fraction(f) for j, f in taken)
        value = sum(Fraction(ind[i][0]) for i in chosen) + sum(Fraction(div[j][0]) * Fraction(f) for j, f in taken)
        assert weight <= Fraction(cap), (weight, cap)                          # exact: no slack needed any more
        assert value == res["max_value"], (value, res["max_value"])            # exact: no tolerance
        assert type(res["max_value"]) in (int, Fraction)                       # never a float

    cases = 0
    for trial in range(300):
        k, m = rng.randint(0, 8), rng.randint(0, 6)
        if trial % 2:        # integer data
            ind = [(rng.randint(0, 40), rng.randint(1, 12)) for _ in range(k)]
            div = [(rng.randint(0, 40), rng.randint(1, 12)) for _ in range(m)]
            cap = rng.randint(0, 45)
        else:                # decimal data
            ind = [(round(rng.uniform(0, 40), 2), round(rng.uniform(0.5, 12), 2)) for _ in range(k)]
            div = [(round(rng.uniform(0, 40), 2), round(rng.uniform(0.5, 12), 2)) for _ in range(m)]
            cap = round(rng.uniform(0, 45), 2)
        r = knapsack_hybrid(ind, div, cap)
        want = ref_hybrid(ind, div, cap)
        assert r["result"]["max_value"] == want, (ind, div, cap, r["result"], want)      # exact equality
        check_hybrid_solution(ind, div, cap, r)
        assert r["result"]["counters"]["indivisible_subsets_evaluated"] <= 2 ** k
        cases += 1
    # 11b) known case. Indivisible: (60,10), (100,20); divisible: (120,30); C = 50 -> 60 + 100 + 120*(20/30) = 240
    r = knapsack_hybrid([(60, 10), (100, 20)], [(120, 30)], 50)
    assert r["result"]["max_value"] == 240 and r["result"]["chosen_indivisible"] == [0, 1]
    assert type(r["result"]["max_value"]) is int                                  # integer inputs -> int result
    assert r["result"]["divisible_taken"] == [(0, Fraction(2, 3))]                # exact fraction, not 0.6666...
    # 11c) the hybrid differs from "greedy on everything": a high-ratio indivisible item that does not fit
    #      must NOT be split. indivisible (30, 6) ratio 5, divisible (8, 4) ratio 2, C = 5 -> only the divisible
    #      item fits (whole, value 8); splitting the indivisible one would wrongly give 30*(5/6) = 25
    r = knapsack_hybrid([(30, 6)], [(8, 4)], 5)
    assert r["result"]["max_value"] == 8 and r["result"]["chosen_indivisible"] == []
    assert r["result"]["divisible_taken"] == [(0, 1)]
    assert fractional_knapsack([(30, 6), (8, 4)], 5)["result"]["max_value"] == 25.0   # (invalid) relaxation
    # 11d) degenerate cases
    cl2 = [(60, 10), (100, 20), (120, 30)]
    assert knapsack_hybrid(cl2, [], 50)["result"]["max_value"] == knapsack_01_dp(cl2, 50)["result"]["max_value"]
    assert knapsack_hybrid([], cl2, 50)["result"]["max_value"] == fractional_knapsack(cl2, 50)["result"]["max_value"]
    assert knapsack_hybrid([], [], 50)["result"]["max_value"] == 0.0
    assert knapsack_hybrid(cl2, cl2, 0)["result"]["max_value"] == 0.0
    # 11e) validation
    _expect(ValueError, knapsack_hybrid, [(1, 0)], [], 5)
    _expect(ValueError, knapsack_hybrid, [], [(1, -2)], 5)
    _expect(ValueError, knapsack_hybrid, [(1, 1)] * 30, [], 5)       # 2^30 subsets: refused
    _expect(TypeError, knapsack_hybrid, [(1, 1)], "x", 5)

    # 11f) FRACTIONAL knapsack: exact ratio comparison (cross multiplication) with nearly equal ratios / huge numbers
    N = 10 ** 18
    #   ratios: a = (N+1)/N = 1 + 1e-18  >  b = (N+2)/(N+1) = 1 + 1/(N+1).  float division gives 1.0 for both (a TIE),
    #   so a float comparison keeps the wrong order [b, a].  Correct: a first, taken whole, optimum = N + 1.
    assert (N + 1) / N == (N + 2) / (N + 1)                                       # the float trap really exists
    fr = fractional_knapsack([(N + 2, N + 1), (N + 1, N)], N)
    assert fr["result"]["max_value"] == N + 1 and type(fr["result"]["max_value"]) is int
    assert fr["result"]["taken"] == [(1, 1)]
    #   same instance with a fractional part: capacity N + 1 -> a whole + part of b
    fr = fractional_knapsack([(N + 2, N + 1), (N + 1, N)], N + 1)
    assert fr["result"]["max_value"] == (N + 1) + Fraction((N + 2) * 1, N + 1)
    assert isinstance(fr["result"]["max_value"], Fraction)                        # exact Fraction, not a float

    def ref_fractional(its, cap):
        best, rem = Fraction(0), Fraction(cap)
        for v, w in sorted(its, key=lambda t: Fraction(t[0]) / Fraction(t[1]), reverse=True):
            take = min(rem, Fraction(w))
            best += Fraction(v) * take / Fraction(w)
            rem -= take
        return best

    for _ in range(300):                      # fuzz: ratios that differ by ~1e-20 (float division cannot see it)
        n = rng.randint(1, 8)
        its = [(10 ** 20 + rng.randint(0, 6), 10 ** 20 + rng.randint(0, 6)) for _ in range(n)]
        cap = rng.randint(0, 10 ** 20 * n)
        got = fractional_knapsack(its, cap)["result"]["max_value"]
        assert got == ref_fractional(its, cap), (its, cap)
    its = [(1 + rng.randint(0, 5) * 2e-10, rng.choice([1, 2, 0.5, 0.1])) for _ in range(6)]      # float input
    assert fractional_knapsack(its, 2.5)["result"]["max_value"] == ref_fractional(its, 2.5)
    fq = [(Fraction(1, 3), Fraction(1, 2)), (Fraction(2, 7), Fraction(3, 5))]                     # Fraction input
    got = fractional_knapsack(fq, Fraction(1))["result"]["max_value"]
    assert isinstance(got, Fraction) and got == ref_fractional(fq, Fraction(1))
    # ordering of equal ratios and exact ties does not change the value
    assert fractional_knapsack([(2, 1), (4, 2), (6, 3)], 4)["result"]["max_value"] == 8

    # 11g) HYBRID keeps the exact number: Integer, Fraction and Float inputs (no float inside, none in the result)
    huge_i = ([(N + 1, 3), (N, 2)], [(N + 2, 4), (N + 1, 3)], 7)
    r = knapsack_hybrid(*huge_i)["result"]["max_value"]
    assert r == ref_hybrid(*huge_i) and type(r) in (int, Fraction)
    #   integer data whose optimum is a non-integral fraction: float(...) would lose digits, the Fraction does not
    r = knapsack_hybrid([], [(N + 1, 3)], 1)["result"]["max_value"]
    assert r == Fraction(N + 1, 3) and isinstance(r, Fraction) and r != float(r)
    r = knapsack_hybrid([(N + 1, 1)], [], 1)["result"]["max_value"]                # integral -> plain int, exact
    assert r == N + 1 and type(r) is int and r != float(N + 1)
    fq_ind = [(Fraction(1, 3), Fraction(1, 2)), (Fraction(5, 7), Fraction(2, 3))]
    fq_div = [(Fraction(2, 7), Fraction(3, 5)), (Fraction(1, 9), Fraction(1, 4))]
    r = knapsack_hybrid(fq_ind, fq_div, Fraction(11, 10))
    assert type(r["result"]["max_value"]) is Fraction
    assert r["result"]["max_value"] == ref_hybrid(fq_ind, fq_div, Fraction(11, 10))
    check_hybrid_solution(fq_ind, fq_div, Fraction(11, 10), r)
    fl_ind, fl_div, fl_cap = [(1.1, 0.1), (2.2, 0.2)], [(3.3, 0.7), (0.1, 0.3)], 0.3
    r = knapsack_hybrid(fl_ind, fl_div, fl_cap)
    assert type(r["result"]["max_value"]) is Fraction                              # float input -> exact Fraction
    assert r["result"]["max_value"] == ref_hybrid(fl_ind, fl_div, fl_cap)
    check_hybrid_solution(fl_ind, fl_div, fl_cap, r)
    assert r["result"]["exact"] is True
    #   the float 0.1 + 0.2 is > 0.3 exactly, so only one of the two indivisible items fits
    r = knapsack_hybrid([(5, 0.1), (7, 0.2)], [], 0.3)["result"]
    assert r["max_value"] == 7 and r["chosen_indivisible"] == [1]
    r = knapsack_hybrid([(5, Fraction("0.1")), (7, Fraction("0.2"))], [], Fraction("0.3"))["result"]
    assert r["max_value"] == 12 and r["chosen_indivisible"] == [0, 1]              # both fit with exact decimals

    # 11h) the display layer is the ONLY place that rounds; the exact output is not modified
    out = knapsack_hybrid([], [(N + 1, 3)], 1)
    shown = to_display_result(out, 4)
    assert isinstance(out["result"]["max_value"], Fraction)                        # original untouched
    assert isinstance(shown["result"]["max_value"], float)
    import json
    json.dumps(shown)                                                              # serialisable for the dashboard
    assert to_display(Fraction(7, 2)) == 3.5 and to_display(Fraction(8, 2)) == 4 and type(to_display(Fraction(8, 2))) is int
    assert to_display(5) == 5

    # 11i) every Optimization function returns the agreed output format (read by the dashboard)
    cl3 = [(60, 10), (100, 20), (120, 30)]
    outs = [fractional_knapsack(cl3, 50), knapsack_01_dp(cl3, 50), knapsack_01_recursive(cl3, 50),
            knapsack_01_exhaustive(cl3, 50), knapsack_01_branch_and_bound(cl3, 50),
            knapsack_01_meet_in_middle(cl3, 50), knapsack_hybrid(cl3[:2], cl3[2:], 50), min_max([3, 1, 2]),
            min_max([]), fibonacci_recursive(10), fibonacci_memo(10), fibonacci_dp(10)]
    for o in outs:
        assert list(o.keys()) == ["algorithm", "result", "execution_time", "comparisons", "complexity"], o["algorithm"]
        assert isinstance(o["algorithm"], str) and isinstance(o["result"], dict)
        assert isinstance(o["execution_time"], float) and isinstance(o["comparisons"], int)
        assert isinstance(o["complexity"], str)
        assert isinstance(o["result"].get("counters", {}), dict), o["algorithm"]      # extra counters live here
        assert "counters" in o["result"], o["algorithm"]

    # 11j) "exact" is True only when the search really finished (Branch & Bound node_limit)
    hard, hcap = _hard_items(14, rng)
    full = knapsack_01_branch_and_bound(hard, hcap)
    n_full = full["result"]["counters"]["nodes"]
    opt = full["result"]["max_value"]
    assert full["result"]["exact"] is True and opt == knapsack_01_dp(hard, hcap)["result"]["max_value"]
    assert knapsack_01_branch_and_bound(hard, hcap, node_limit=n_full)["result"]["exact"] is True     # just enough
    cut = knapsack_01_branch_and_bound(hard, hcap, node_limit=n_full - 1)
    assert cut["result"]["exact"] is False and cut["result"]["counters"]["nodes"] == n_full            # stopped early
    for lim in (1, 10, 100, n_full // 2):
        r = knapsack_01_branch_and_bound(hard, hcap, node_limit=lim)["result"]
        assert r["exact"] is False
        assert sum(hard[i][1] for i in r["chosen"]) <= hcap and r["max_value"] <= opt     # feasible, never above optimum
    for fn in (knapsack_01_dp, knapsack_01_recursive, knapsack_01_exhaustive, knapsack_01_meet_in_middle):
        assert fn(hard[:10], hcap)["result"].get("exact", True) is True              # complete searches: exact (or absent)
    assert knapsack_hybrid(cl3[:2], cl3[2:], 50)["result"]["exact"] is True

    # 11k) timing helper: warm-up runs are discarded, `repeats` runs are measured, the median is reported
    calls = [0]
    def fake(x):
        calls[0] += 1
        return {"algorithm": "fake", "result": {}, "execution_time": [9.0, 0.3, 0.1, 0.2, 0.5, 0.4, 0.6, 0.7][calls[0] % 8],
                "comparisons": 0, "complexity": "O(1)"}
    calls[0] = 0
    out = _timed(fake, 1, repeats=7, warmup=1)
    assert calls[0] == 8                                  # 1 warm-up + 7 measured
    times = [[9.0, 0.3, 0.1, 0.2, 0.5, 0.4, 0.6, 0.7][k % 8] for k in range(2, 9)]
    assert out["execution_time"] == sorted(times)[3]      # the median (4th of 7), not the minimum
    assert BENCH_REPEATS >= 7 and BENCH_WARMUP >= 1

    # 12) the analysis (ANALYSIS) matches the implementation: measured counts vs formulas
    assert [fibonacci_memo(n)["result"]["counters"] for n in (1, 2, 10)] == [
        {"calls": 2 * n - 1, "cache_hits": n, "additions": n - 1} for n in (1, 2, 10)]
    for n in range(2, 600):                                               # 3n/2 - 2 <= T(n) <= 5n/3 - 2
        c = min_max(list(range(n)))["comparisons"]
        assert 3 * n / 2 - 2 <= c <= 5 * n / 3 - 2 + 1e-9, (n, c)
    for n in (3, 6, 12, 24, 48):                                          # upper bound attained at n = 3*2^k
        assert min_max(list(range(n)))["comparisons"] == 5 * n // 3 - 2
    for n in range(2, 300):                                               # exact recurrence
        c = min_max(list(range(n)))["comparisons"]
        a, b = (n + 1) // 2, n // 2
        ca = 0 if a == 1 else min_max(list(range(a)))["comparisons"]
        cb = 0 if b == 1 else min_max(list(range(b)))["comparisons"]
        assert c == ca + cb + (2 if n > 2 else 1), n
    for n in range(0, 13):                                                # recursion trees <= 2^(n+1) - 1
        its = [(rng.randint(1, 30), rng.randint(1, 6)) for _ in range(n)]
        assert knapsack_01_recursive(its, 20)["result"]["counters"]["calls"] <= 2 ** (n + 1) - 1
        assert knapsack_01_branch_and_bound(its, 20)["result"]["counters"]["nodes"] <= 2 ** (n + 1) - 1
        mm = knapsack_01_meet_in_middle(its, 20)["result"]["counters"]
        assert mm["left_subsets"] <= 2 ** (n // 2) and mm["right_subsets"] <= 2 ** (n - n // 2)
    return True


if __name__ == "__main__":
    import json
    print("Tests passed:", run_correctness_tests())
    items = [(60, 10), (100, 20), (120, 30)]
    print(json.dumps(to_display_result(knapsack_hybrid([(60, 10), (100, 20)], [(120, 30)], 50)), indent=4))
    print(json.dumps(min_max([]), indent=4))
    print_analysis()
    run_all_benchmarks()
