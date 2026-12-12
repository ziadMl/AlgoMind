"""
Theoretical analysis shown in the dashboard and used in the report.

Knapsack / Fibonacci / Min-Max entries come from the team's optimization module
(optimization.ANALYSIS). Sorting and searching entries are added here in the same
format: recurrence, solution, method, proof.
"""
from .algorithms import optimization as opt
from .algorithms.min_max_iterative import ANALYSIS as MIN_MAX_LINEAR

SORT_SEARCH = {
    "Insertion Sort": {
        "recurrence": "C(n) = C(n-1) + (comparisons to insert element n);  best 1, worst n-1",
        "solution": "Best n-1 = Theta(n) (sorted);  worst n(n-1)/2 = Theta(n^2) (reverse);  average ~ n^2/4",
        "method": "Sum over i of the comparisons made while inserting element i",
        "proof": ("Element i is compared with the sorted prefix until a smaller key is found. Sorted input: 1 comparison "
                  "each -> n-1. Reverse input: i-1 comparisons each -> sum_{i=1..n} (i-1) = n(n-1)/2. Each adjacent "
                  "inversion removed costs one shift, so the work is Theta(n + I), I = number of inversions. Stable, in place."),
    },
    "Selection Sort": {
        "recurrence": "C(n) = C(n-1) + (n-1),  C(1) = 0",
        "solution": "C(n) = n(n-1)/2 = Theta(n^2) for EVERY input; at most n-1 swaps",
        "method": "Unrolling: (n-1) + (n-2) + ... + 1",
        "proof": ("Pass i scans the n-i remaining elements to find the minimum: n-i-1 comparisons, independent of the data, "
                  "so the sum is n(n-1)/2 in the best, average and worst case. Few writes (<= n-1 swaps). Not stable."),
    },
    "Merge Sort": {
        "recurrence": "T(n) = 2T(n/2) + (n - 1) comparisons (worst merge),  T(1) = 0",
        "solution": "T(n) = n log2 n - n + 1 = Theta(n log n) for n = 2^k (best case ~ (n/2) log2 n)",
        "method": "Master Theorem: a = 2, b = 2, f(n) = Theta(n) = Theta(n^(log_2 2)) -> Case 2 -> Theta(n log n)",
        "proof": ("Unrolling: log2 n levels, each level merges lists of total length n with at most n - (number of lists) "
                  "comparisons; summing gives n log2 n - n + 1. Extra space Theta(n) for the merge buffers. Stable."),
    },
    "Quick Sort": {
        "recurrence": "Best/average: T(n) = 2T(n/2) + Theta(n);  worst: T(n) = T(n-1) + (n-1)",
        "solution": "Best/average Theta(n log n) (average ~ 1.39 n log2 n);  worst n(n-1)/2 = Theta(n^2)",
        "method": "Master Theorem (balanced split) / unrolling (most unbalanced split)",
        "proof": ("Partitioning n elements costs n-1 comparisons. Balanced splits give log2 n levels -> Theta(n log n). If "
                  "every pivot is an extreme value the sizes are n-1, n-2, ... -> sum = n(n-1)/2. Median-of-three avoids this "
                  "on sorted / reverse input, but with this two-way partition ALL-EQUAL input is still quadratic "
                  "(see run_quick_sort_worst_case_tests). In place (O(log n) stack, smaller side first). Not stable."),
    },
    "Linear Search": {
        "recurrence": "T(n) = T(n-1) + 1,  T(0) = 0",
        "solution": "Best 1;  worst n (last or missing);  average (n+1)/2 if present at a uniform position -> Theta(n)",
        "method": "Unrolling",
        "proof": "Each element is compared once until the target is found; a missing target needs all n comparisons. "
                 "Works on unsorted data, O(1) extra space.",
    },
    "Binary Search (Iterative)": {
        "recurrence": "T(n) = T(n/2) + O(1),  T(0) = 0",
        "solution": "Theta(log n): at most floor(log2 n) + 1 iterations, <= 2 comparisons each",
        "method": "Master Theorem: a = 1, b = 2, f(n) = Theta(1) = Theta(n^0) -> Case 2 -> Theta(log n)",
        "proof": ("Every iteration halves the range [low, high]; after k iterations at most n / 2^k elements remain, so the "
                  "loop stops when k > log2 n. This version keeps searching LEFT after a match, so it returns the FIRST "
                  "index of the target. It also checks the order first (O(n) validation_comparisons). Needs sorted data."),
    },
    "Binary Search (Recursive)": {
        "recurrence": "T(n) = T(n/2) + O(1),  T(0) = 0",
        "solution": "Theta(log n) time, Theta(log n) call stack (one frame per halving)",
        "method": "Master Theorem: a = 1, b = 2, f(n) = Theta(1) -> Case 2 -> Theta(log n)",
        "proof": ("Same halving argument as the iterative version, and the SAME comparisons on every input (tested). The only "
                  "difference is memory: the iterative loop is O(1) extra space, recursion keeps O(log n) frames."),
    },
    "Merge Sort + Binary Search": {
        "recurrence": "T(n, k) = T_sort(n) + k * T_search(n)",
        "solution": "Theta(n log n + k log n) for k searches  vs  Theta(k n) for k Linear Searches",
        "method": "Cost comparison: sorting pays off when k is large enough (about k > log2 n)",
        "proof": ("k Linear Searches cost about k*n comparisons. Sorting once costs about n log2 n, then every search costs "
                  "about log2 n. So sort-then-search wins when n log2 n + k log2 n < k n, i.e. roughly when k > log2 n. "
                  "For ONE search on unsorted data, Linear Search is always cheaper."),
    },
}


def get_theory(algorithm_name):
    """Return {recurrence, solution, method, proof} for an algorithm name, or None."""
    table = {**opt.ANALYSIS, **MIN_MAX_LINEAR, **SORT_SEARCH}
    if algorithm_name.startswith("Merge Sort + Binary"):
        return table["Merge Sort + Binary Search"]
    if algorithm_name == "Binary Search":
        return table["Binary Search (Iterative)"]
    return table.get(algorithm_name)
