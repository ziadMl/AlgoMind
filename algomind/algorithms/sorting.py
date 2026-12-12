"""
Sorting module.

Counter contract:
- comparisons: value-to-value comparisons performed by the named algorithm.
  Quick Sort includes median-of-three pivot comparisons.
  Merge Operations includes validation and merge comparisons; validation
  comparisons are also exposed separately as validation_comparisons.
- operations: writes/moves of data values (not index arithmetic).
- membership_checks: set membership probes in duplicate_detection.
- selection_time: automatic-selection overhead, separate from sorting time.
"""
from time import perf_counter
import random
import statistics


def _make_output(algorithm, result, start, comparisons, operations, complexity, **extra):
    output = {
        "algorithm": algorithm, "result": result,
        "execution_time": perf_counter() - start,
        "comparisons": comparisons, "operations": operations,
        "complexity": complexity,
    }
    output.update(extra)
    return output


def insertion_sort(data):
    start = perf_counter()
    arr = list(data)
    comparisons = operations = 0
    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0:
            comparisons += 1
            if arr[j] > key:
                arr[j + 1] = arr[j]
                operations += 1
                j -= 1
            else:
                break
        arr[j + 1] = key
        operations += 1
    return _make_output("Insertion Sort", arr, start, comparisons, operations,
                        "Best: O(n); Average/Worst: O(n^2)")


def selection_sort(data):
    start = perf_counter()
    arr = list(data)
    comparisons = operations = 0
    for i in range(len(arr)):
        min_index = i
        for j in range(i + 1, len(arr)):
            comparisons += 1
            if arr[j] < arr[min_index]:
                min_index = j
        if min_index != i:
            arr[i], arr[min_index] = arr[min_index], arr[i]
            operations += 2
    return _make_output("Selection Sort", arr, start, comparisons, operations,
                        "Best/Average/Worst: O(n^2)")


def merge_sort(data):
    start = perf_counter()
    comparisons = operations = 0

    def sort(items):
        nonlocal comparisons, operations
        if len(items) <= 1:
            return items
        mid = len(items) // 2
        left, right = sort(items[:mid]), sort(items[mid:])
        merged, i, j = [], 0, 0
        while i < len(left) and j < len(right):
            comparisons += 1
            if left[i] <= right[j]:
                merged.append(left[i]); i += 1
            else:
                merged.append(right[j]); j += 1
            operations += 1
        while i < len(left):
            merged.append(left[i]); i += 1; operations += 1
        while j < len(right):
            merged.append(right[j]); j += 1; operations += 1
        return merged

    result = sort(list(data))
    return _make_output("Merge Sort", result, start, comparisons, operations,
                        "Best/Average/Worst: O(n log n); Extra space: O(n)")


def _median_of_three(arr, low, mid, high):
    """Return pivot index and exact number of value comparisons."""
    a, b, c = arr[low], arr[mid], arr[high]
    comparisons = 0
    comparisons += 1
    if a < b:
        comparisons += 1
        if b < c:
            return mid, comparisons
        comparisons += 1
        return (high if a < c else low), comparisons
    comparisons += 1
    if a < c:
        return low, comparisons
    comparisons += 1
    return (high if b < c else mid), comparisons


def quick_sort(data):
    """Iterative Quick Sort with counted median-of-three pivot selection."""
    start = perf_counter()
    arr = list(data)
    comparisons = operations = 0
    stack = [(0, len(arr) - 1)] if arr else []
    while stack:
        low, high = stack.pop()
        if low >= high:
            continue
        mid = (low + high) // 2
        pivot_index, pivot_comparisons = _median_of_three(arr, low, mid, high)
        comparisons += pivot_comparisons
        pivot = arr[pivot_index]
        if pivot_index != high:
            arr[pivot_index], arr[high] = arr[high], arr[pivot_index]
            operations += 2
        i = low - 1
        for j in range(low, high):
            comparisons += 1
            if arr[j] <= pivot:
                i += 1
                if i != j:
                    arr[i], arr[j] = arr[j], arr[i]
                    operations += 2
        final = i + 1
        if final != high:
            arr[final], arr[high] = arr[high], arr[final]
            operations += 2
        left, right = (low, final - 1), (final + 1, high)
        if left[1] - left[0] > right[1] - right[0]:
            if left[0] < left[1]: stack.append(left)
            if right[0] < right[1]: stack.append(right)
        else:
            if right[0] < right[1]: stack.append(right)
            if left[0] < left[1]: stack.append(left)
    return _make_output("Quick Sort", arr, start, comparisons, operations,
                        "Best/Average: O(n log n); Worst: O(n^2)")


def duplicate_detection(data):
    start = perf_counter()
    seen, reported, duplicates = set(), set(), []
    membership_checks = operations = 0
    for value in data:
        membership_checks += 1
        if value in seen:
            membership_checks += 1
            if value not in reported:
                duplicates.append(value); operations += 1
                reported.add(value); operations += 1
        else:
            seen.add(value); operations += 1
    return _make_output("Duplicate Detection", duplicates, start, 0, operations,
                        "O(n) average time; O(n) extra space",
                        membership_checks=membership_checks,
                        counter_note="comparisons counts value comparisons; set lookups are membership_checks")


def _validate_sorted(values):
    checks = 0
    for i in range(len(values) - 1):
        checks += 1
        if values[i] > values[i + 1]:
            return False, checks
    return True, checks


def merge_operations(first, second):
    first, second = list(first), list(second)
    start = perf_counter()
    first_ok, first_checks = _validate_sorted(first)
    second_ok, second_checks = _validate_sorted(second)
    validation_comparisons = first_checks + second_checks
    if not first_ok:
        raise ValueError("The first list must be sorted in ascending order.")
    if not second_ok:
        raise ValueError("The second list must be sorted in ascending order.")
    comparisons = operations = 0
    i = j = 0
    merged = []
    while i < len(first) and j < len(second):
        comparisons += 1
        if first[i] <= second[j]:
            merged.append(first[i]); i += 1
        else:
            merged.append(second[j]); j += 1
        operations += 1
    while i < len(first):
        merged.append(first[i]); i += 1; operations += 1
    while j < len(second):
        merged.append(second[j]); j += 1; operations += 1
    return _make_output("Merge Operations", merged, start,
                        comparisons + validation_comparisons, operations,
                        "O(n + m) including validation",
                        validation_comparisons=validation_comparisons,
                        merge_comparisons=comparisons)


def _is_nearly_sorted(data, max_disorder_ratio=0.05):
    """Heuristic: fraction of adjacent inversions; useful estimate, not a guarantee.

    It does not measure how far elements are from their sorted positions. For
    example, swapping the two halves of a sorted list creates only one adjacent
    inversion, although Insertion Sort then needs O(n^2) work.
    """
    n = len(data)
    if n < 2:
        return True
    descents = sum(data[i] > data[i + 1] for i in range(n - 1))
    return descents / (n - 1) <= max_disorder_ratio


def _choose_sorting_algorithm(data, stable_required=False, low_memory=False):
    """Apply the rules in priority order; the first matching rule wins.

    1. stable_required -> Merge Sort
    2. n <= 32         -> Insertion Sort
    3. nearly sorted   -> Insertion Sort (heuristic)
    4. low_memory      -> Quick Sort
    5. otherwise       -> Merge Sort
    """
    n = len(data)
    if stable_required:
        return "Merge Sort", "Stable sorting requested; Merge Sort is stable."
    if n <= 32:
        return "Insertion Sort", "Small input; Insertion Sort has low overhead."
    nearly = _is_nearly_sorted(data)
    if nearly:
        return "Insertion Sort", "Adjacent-inversion heuristic estimates nearly sorted input."
    if low_memory:
        return "Quick Sort", "Low-memory mode; in-place Quick Sort uses less auxiliary data storage."
    return "Merge Sort", "General input; Merge Sort provides O(n log n) worst-case time."


def choose_sorting_algorithm(data, stable_required=False, low_memory=False):
    return _choose_sorting_algorithm(data, stable_required, low_memory)[0]


def auto_sort(data, stable_required=False, low_memory=False):
    total_start = perf_counter()
    selection_start = perf_counter()
    chosen, reason = _choose_sorting_algorithm(data, stable_required, low_memory)
    selection_time = perf_counter() - selection_start
    algorithms = {"Insertion Sort": insertion_sort, "Merge Sort": merge_sort,
                  "Quick Sort": quick_sort}
    output = algorithms[chosen](data)
    sorting_time = output["execution_time"]
    output["sorting_time"] = sorting_time
    output["selection_time"] = selection_time
    output["total_execution_time"] = perf_counter() - total_start
    output["selection_reason"] = reason
    output["selection_note"] = "Selection uses input size, stability, memory preference, and an adjacent-inversion heuristic."
    return output


DEFAULT_SEEDS = (42, 7, 123, 2024, 99)


def _measure(algorithm, values, repeats):
    """Run one algorithm repeatedly; return the last result and all timings."""
    times, result = [], None
    for _ in range(repeats):
        result = algorithm(values)
        times.append(result["execution_time"])
    assert result["result"] == sorted(values)
    return result, times


def _row(size, pattern, seed, repeats, result, times):
    return {"size": size, "pattern": pattern, "seed": seed,
            "algorithm": result["algorithm"], "repeats": repeats,
            "median_execution_time_seconds": statistics.median(times),
            "mean_execution_time_seconds": statistics.mean(times),
            "comparisons": result["comparisons"],
            "operations": result["operations"],
            "complexity": result["complexity"]}


def benchmark_sorting(sizes=(100, 500, 1000), seeds=DEFAULT_SEEDS, repeats=7):
    """Benchmark every input pattern for every seed.

    Returns one row per (seed, size, pattern, algorithm). Counters are
    deterministic for the same data, but may differ between seeds.
    """
    if repeats < 1:
        raise ValueError("repeats must be at least 1")
    report = []
    algorithms = (insertion_sort, selection_sort, merge_sort, quick_sort)
    for seed in seeds:
        rng = random.Random(seed)
        for n in sizes:
            source = [rng.randint(-10000, 10000) for _ in range(n)]
            patterns = {"random": source, "sorted": sorted(source),
                        "reverse": sorted(source, reverse=True),
                        "nearly_sorted": sorted(source)}
            if n > 1:
                mid = n // 2
                patterns["nearly_sorted"][mid], patterns["nearly_sorted"][mid - 1] = (
                    patterns["nearly_sorted"][mid - 1], patterns["nearly_sorted"][mid])
            for pattern, values in patterns.items():
                for algorithm in algorithms:
                    if algorithm in (insertion_sort, selection_sort) and n > 2000:
                        continue
                    result, times = _measure(algorithm, values, repeats)
                    report.append(_row(n, pattern, seed, repeats, result, times))
    return report


def _organ_pipe(n):
    """Values that rise to the middle and then fall."""
    return [min(i, n - 1 - i) for i in range(n)]


def benchmark_quick_sort_stress(sizes=(100, 500, 1000), seeds=DEFAULT_SEEDS, repeats=7):
    """Compare Quick Sort and Merge Sort on duplicate-heavy and hard patterns."""
    if repeats < 1:
        raise ValueError("repeats must be at least 1")
    report = []
    for seed in seeds:
        rng = random.Random(seed)
        for n in sizes:
            patterns = {
                "random": [rng.randint(-10000, 10000) for _ in range(n)],
                "few_unique": [rng.randint(0, 4) for _ in range(n)],
                "all_equal": [5] * n,
                "organ_pipe": _organ_pipe(n),
            }
            for pattern, values in patterns.items():
                for algorithm in (merge_sort, quick_sort):
                    result, times = _measure(algorithm, values, repeats)
                    report.append(_row(n, pattern, seed, repeats, result, times))
    return report


def nearly_sorted_cases(n=1000):
    """Deterministic shapes of 'almost sorted' data (and one counterexample)."""
    base = list(range(n))
    adjacent = base[:]
    adjacent[n // 2 - 1], adjacent[n // 2] = adjacent[n // 2], adjacent[n // 2 - 1]
    far = base[:]
    far[0], far[-1] = far[-1], far[0]
    many_pairs = base[:]
    for i in range(0, n - 1, 10):
        many_pairs[i], many_pairs[i + 1] = many_pairs[i + 1], many_pairs[i]
    return {
        "adjacent_swap": adjacent,
        "far_swap": far,
        "first_to_end": base[1:] + base[:1],
        "last_to_front": base[-1:] + base[:-1],
        "swapped_pairs_every_10": many_pairs,
        "halves_swapped": base[n // 2:] + base[:n // 2],
    }


class _Record:
    """Compares by key only, so that stability can be observed."""
    def __init__(self, key, label):
        self.key, self.label = key, label

    def __lt__(self, other): return self.key < other.key
    def __le__(self, other): return self.key <= other.key
    def __gt__(self, other): return self.key > other.key


def run_nearly_sorted_tests():
    cases = nearly_sorted_cases(1000)
    expected_choice = {
        "adjacent_swap": "Insertion Sort",
        "far_swap": "Insertion Sort",
        "first_to_end": "Insertion Sort",
        "last_to_front": "Insertion Sort",
        # About 10% of adjacent pairs are inverted: above the 5% threshold.
        "swapped_pairs_every_10": "Merge Sort",
        # Known limitation: one descent, but elements are very far from home.
        "halves_swapped": "Insertion Sort",
    }
    for name, values in cases.items():
        output = auto_sort(values)
        assert output["result"] == list(range(1000)), name
        assert output["algorithm"] == expected_choice[name], name
    # Document the limitation: the heuristic's choice is far from optimal here.
    halves = cases["halves_swapped"]
    assert insertion_sort(halves)["comparisons"] > 20 * merge_sort(halves)["comparisons"]

    # Threshold boundary: 100 adjacent pairs, so 5 descents is exactly 5%.
    for swaps, expected in ((5, True), (6, False)):
        values = list(range(101))
        for k in range(swaps):
            values[10 * k], values[10 * k + 1] = values[10 * k + 1], values[10 * k]
        assert _is_nearly_sorted(values) is expected


def run_auto_selection_tests():
    general = list(range(200))
    random.Random(11).shuffle(general)
    nearly = list(range(200))
    nearly[50], nearly[150] = nearly[150], nearly[50]
    small = list(range(20, 0, -1))
    choose = choose_sorting_algorithm

    # General case.
    assert choose(general, low_memory=False) == "Merge Sort"
    assert choose(general, low_memory=True) == "Quick Sort"
    # Stability has the highest priority.
    for data in (general, nearly, small):
        for low_memory in (False, True):
            assert choose(data, True, low_memory) == "Merge Sort"
    # Small and nearly sorted inputs are decided before low_memory.
    for data in (small, nearly):
        for low_memory in (False, True):
            assert choose(data, False, low_memory) == "Insertion Sort"
    # Size boundary.
    assert choose(list(range(32, 0, -1))) == "Insertion Sort"
    assert choose(list(range(33, 0, -1))) == "Merge Sort"
    # The stable choice really preserves the order of equal keys.
    rng = random.Random(5)
    records = [_Record(rng.randint(0, 4), i) for i in range(100)]
    output = auto_sort(records, stable_required=True, low_memory=True)
    assert [(r.key, r.label) for r in output["result"]] == sorted(
        (r.key, r.label) for r in records)


def run_quick_sort_worst_case_tests():
    # All-equal input is quadratic with this two-way partitioning.
    for n in (100, 500):
        result = quick_sort([5] * n)
        assert result["result"] == [5] * n
        assert result["comparisons"] >= n * (n - 1) // 2


def run_sorting_tests():
    rng = random.Random(7)
    cases = [[], [5], [4,3,2,1], [1,2,3], [8,3,5,3,1],
             [-5,0,7,-2,7], list(range(300)), list(range(299,-1,-1)),
             [5] * 100]
    cases += [[rng.randint(-100,100) for _ in range(250)] for _ in range(5)]
    for values in cases:
        expected = sorted(values)
        for algorithm in (insertion_sort, selection_sort, merge_sort, quick_sort):
            assert algorithm(values)["result"] == expected
    assert duplicate_detection([10,20,30,20,10,10])["result"] == [20,10]
    assert duplicate_detection([1,2,3])["result"] == []
    assert duplicate_detection([1,1])["membership_checks"] == 3
    merged = merge_operations([1,4,7], [2,3,8])
    assert merged["result"] == [1,2,3,4,7,8]
    assert merged["comparisons"] == merged["validation_comparisons"] + merged["merge_comparisons"]
    assert auto_sort([9,2,5])["result"] == [2,5,9]
    assert auto_sort([9,2,5], stable_required=True)["algorithm"] == "Merge Sort"
    assert choose_sorting_algorithm(list(range(100,0,-1)), low_memory=True) == "Quick Sort"
    assert choose_sorting_algorithm(list(range(100,0,-1)), low_memory=False) == "Merge Sort"
    run_nearly_sorted_tests()
    run_auto_selection_tests()
    run_quick_sort_worst_case_tests()
    return "All sorting tests passed."


if __name__ == "__main__":
    print(run_sorting_tests())
