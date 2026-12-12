"""
Searching module.

Counter contract:
- comparisons: value comparisons made by the search procedure only.
- validation_comparisons: adjacent-value comparisons used to check sortedness.
- operations: index/boundary updates and inspected search positions.
- total_comparisons: search + validation comparisons (+ sorting comparisons
  in the benchmark's sort-then-search scenario).
- execution_time includes conversion (list copy) and validation where applicable.
"""
from time import perf_counter
import random
from .sorting import merge_sort, quick_sort, insertion_sort, DEFAULT_SEEDS


def _make_output(algorithm, result, start, comparisons, operations, complexity, **extra):
    output = {"algorithm": algorithm, "result": result,
              "execution_time": perf_counter() - start,
              "comparisons": comparisons, "operations": operations,
              "complexity": complexity}
    output.update(extra)
    output.setdefault("validation_comparisons", 0)
    output.setdefault("search_comparisons", comparisons)
    output["total_comparisons"] = comparisons + output["validation_comparisons"]
    return output


def _check_sorted(arr):
    checks = 0
    for i in range(len(arr) - 1):
        checks += 1
        if arr[i] > arr[i + 1]:
            return False, checks
    return True, checks


def linear_search(data, target):
    start = perf_counter()
    arr = list(data)
    comparisons = operations = 0
    for index, value in enumerate(arr):
        operations += 1
        comparisons += 1
        if value == target:
            return _make_output("Linear Search",
                {"target": target, "index": index, "found": True},
                start, comparisons, operations, "Best: O(1); Average/Worst: O(n)")
    return _make_output("Linear Search",
        {"target": target, "index": -1, "found": False},
        start, comparisons, operations, "Best: O(1); Average/Worst: O(n)")


def _binary_search_sorted(arr, target, start, validation_comparisons=0):
    low, high = 0, len(arr) - 1
    comparisons = operations = 0
    found_index = -1
    while low <= high:
        middle = (low + high) // 2
        operations += 1
        comparisons += 1
        if arr[middle] == target:
            found_index = middle
            high = middle - 1
            operations += 1
        else:
            comparisons += 1
            if arr[middle] < target:
                low = middle + 1
            else:
                high = middle - 1
            operations += 1
    return _make_output("Binary Search",
        {"target": target, "index": found_index, "found": found_index != -1},
        start, comparisons, operations,
        "O(log n) search; O(n) validation; O(n) total",
        validation_comparisons=validation_comparisons,
        search_comparisons=comparisons)


def binary_search(data, target):
    start = perf_counter()
    arr = list(data)
    is_sorted, validation_comparisons = _check_sorted(arr)
    if not is_sorted:
        raise ValueError("Binary Search requires data sorted in ascending order.")
    return _binary_search_sorted(arr, target, start, validation_comparisons)


def binary_search_prevalidated(data, target, copy=True):
    """Binary Search for callers that guarantee ascending order.

    This version skips the O(n) validation, so it makes O(log n) comparisons.
    With copy=True (default) the measured time includes an O(n) list copy.
    With copy=False, data must be an indexable sequence (list, tuple, range); it
    is searched directly and never modified, so the time covers the O(log n)
    search only. Passing unsorted input violates this function's precondition.
    """
    start = perf_counter()
    arr = list(data) if copy else data
    return _binary_search_sorted(arr, target, start, 0)


def auto_search(data, target):
    start = perf_counter()
    arr = list(data)
    is_sorted, validation_comparisons = _check_sorted(arr)
    if is_sorted:
        output = _binary_search_sorted(arr, target, start, validation_comparisons)
        output["selection_reason"] = "Input is sorted; Binary Search selected."
        output["complexity"] = "O(n) validation + O(log n) search = O(n) total"
    else:
        comparisons = operations = 0
        for index, value in enumerate(arr):
            operations += 1
            comparisons += 1
            if value == target:
                output = _make_output("Linear Search",
                    {"target": target, "index": index, "found": True},
                    start, comparisons, operations, "O(n) validation + O(n) linear search = O(n) total")
                break
        else:
            output = _make_output("Linear Search",
                {"target": target, "index": -1, "found": False},
                start, comparisons, operations, "O(n) validation + O(n) linear search = O(n) total")
        output["validation_comparisons"] = validation_comparisons
        output["total_comparisons"] = comparisons + validation_comparisons
        output["selection_reason"] = "Input is not sorted; Linear Search selected."
    return output


def benchmark_searching(sizes=(100, 1000, 5000), seeds=DEFAULT_SEEDS, repeats=7):
    """Compare identical data/targets across scenarios; report median timings.

    Scenarios:
      1) Linear Search on the original unsorted data.
      2) Merge Sort + prevalidated Binary Search (sorting cost included).
      3) Binary Search on data already sorted before the timed search.
    Each seed and size tests the targets found at the first/middle/last index of
    the ORIGINAL unsorted list, plus a missing target. Those names say nothing
    about the position after sorting, so both indices are reported (-1 = absent).
    """
    import statistics
    if repeats < 1:
        raise ValueError("repeats must be at least 1")
    report = []
    for seed in seeds:
        rng = random.Random(seed)
        for n in sizes:
            # Unique values ensure the selected positions are unambiguous.
            values = list(range(n))
            rng.shuffle(values)
            ordered = sorted(values)
            target_cases = {
                "original_first": values[0] if n else -1,
                "original_middle": values[n // 2] if n else -1,
                "original_last": values[-1] if n else -1,
                "missing": n + 10,
            }
            for case_name, target in target_cases.items():
                info = {
                    "size": n, "seed": seed, "target_case": case_name,
                    "target": target,
                    "target_index_in_original": values.index(target) if target in values else -1,
                    "target_index_in_sorted": ordered.index(target) if target in ordered else -1,
                }
                # Scenario 1: linear scan of unsorted data.
                linear_times = []
                linear_result = None
                for _ in range(repeats):
                    linear_result = linear_search(values, target)
                    linear_times.append(linear_result["execution_time"])
                report.append({
                    **info,
                    "scenario": "Linear Search (unsorted)", "repeats": repeats,
                    "sorting_time_median_seconds": 0.0,
                    "search_time_median_seconds": statistics.median(linear_times),
                    "total_time_median_seconds": statistics.median(linear_times),
                    "search_time_no_copy_median_seconds": "",
                    "search_comparisons": linear_result["comparisons"],
                    "validation_comparisons": 0, "sorting_comparisons": 0,
                    "total_comparisons": linear_result["comparisons"],
                    "operations": linear_result["operations"],
                    "found": linear_result["result"]["found"],
                })

                # Scenario 2: sort and then binary-search without redundant validation.
                sort_times, search_times = [], []
                sort_result = binary_result = None
                for _ in range(repeats):
                    sort_result = merge_sort(values)
                    sort_times.append(sort_result["execution_time"])
                    binary_result = binary_search_prevalidated(sort_result["result"], target)
                    search_times.append(binary_result["execution_time"])
                sort_median = statistics.median(sort_times)
                search_median = statistics.median(search_times)
                report.append({
                    **info,
                    "scenario": "Merge Sort + Binary Search", "repeats": repeats,
                    "sorting_time_median_seconds": sort_median,
                    "search_time_median_seconds": search_median,
                    "total_time_median_seconds": sort_median + search_median,
                    "search_time_no_copy_median_seconds": "",
                    "search_comparisons": binary_result["comparisons"],
                    "validation_comparisons": 0,
                    "sorting_comparisons": sort_result["comparisons"],
                    "total_comparisons": sort_result["comparisons"] + binary_result["comparisons"],
                    "operations": sort_result["operations"] + binary_result["operations"],
                    "found": binary_result["result"]["found"],
                })

                # Scenario 3: input is already sorted; only search is timed.
                presorted_times, presorted_result = [], None
                for _ in range(repeats):
                    presorted_result = binary_search_prevalidated(ordered, target)
                    presorted_times.append(presorted_result["execution_time"])
                presorted_median = statistics.median(presorted_times)
                no_copy_times = []
                for _ in range(repeats):
                    no_copy_result = binary_search_prevalidated(ordered, target, copy=False)
                    no_copy_times.append(no_copy_result["execution_time"])
                assert no_copy_result["result"] == presorted_result["result"]
                assert no_copy_result["comparisons"] == presorted_result["comparisons"]
                report.append({
                    **info,
                    "scenario": "Binary Search (pre-sorted input)", "repeats": repeats,
                    "sorting_time_median_seconds": 0.0,
                    "search_time_median_seconds": presorted_median,
                    "total_time_median_seconds": presorted_median,
                    "search_time_no_copy_median_seconds": statistics.median(no_copy_times),
                    "search_comparisons": presorted_result["comparisons"],
                    "validation_comparisons": 0, "sorting_comparisons": 0,
                    "total_comparisons": presorted_result["comparisons"],
                    "operations": presorted_result["operations"],
                    "found": presorted_result["result"]["found"],
                })
                # The target is expected for first/middle/last, absent for missing.
                expected_found = case_name != "missing"
                assert linear_result["result"]["found"] == expected_found
                assert binary_result["result"]["found"] == expected_found
                assert presorted_result["result"]["found"] == expected_found
                assert linear_result["result"]["index"] == info["target_index_in_original"]
                assert binary_result["result"]["index"] == info["target_index_in_sorted"]
                assert presorted_result["result"]["index"] == info["target_index_in_sorted"]
                for row in report[-3:]:
                    assert row["total_comparisons"] == (row["search_comparisons"]
                        + row["sorting_comparisons"] + row["validation_comparisons"])
    return report


class _Counted:
    """Integer wrapper that counts every value comparison actually executed."""
    calls = 0

    def __init__(self, value): self.value = value

    def _count(self):
        _Counted.calls += 1

    def __eq__(self, other): self._count(); return self.value == other.value
    def __lt__(self, other): self._count(); return self.value < other.value
    def __le__(self, other): self._count(); return self.value <= other.value
    def __gt__(self, other): self._count(); return self.value > other.value


def _assert_found_at(data, target, index):
    for search in (binary_search, binary_search_prevalidated, auto_search):
        result = search(data, target)["result"]
        assert result["found"] is (index != -1), (search.__name__, target)
        assert result["index"] == index, (search.__name__, target)


def run_sorted_position_tests():
    """Targets at the first/middle/last index of the SORTED data, and missing."""
    for original in ([50, 10, 90, 30, 70], [60, 20, 80, 10, 50, 40]):
        ordered = merge_sort(original)["result"]
        for index in (0, len(ordered) // 2, len(ordered) - 1):
            _assert_found_at(ordered, ordered[index], index)
        # Below the minimum, between two values, above the maximum.
        for missing in (ordered[0] - 1, ordered[0] + 1, ordered[-1] + 1):
            _assert_found_at(ordered, missing, -1)


def run_comparison_count_tests():
    """total_comparisons must equal the comparisons that really happened."""
    values = list(range(200))
    random.Random(3).shuffle(values)
    for target in (values[0], values[-1], 0, 199, 500):
        wrapped = [_Counted(v) for v in values]
        _Counted.calls = 0
        sorted_result = merge_sort(wrapped)
        found = binary_search_prevalidated(sorted_result["result"], _Counted(target))
        assert _Counted.calls == sorted_result["comparisons"] + found["total_comparisons"]

        _Counted.calls = 0
        assert linear_search(wrapped, _Counted(target))["total_comparisons"] == _Counted.calls

        _Counted.calls = 0
        assert auto_search(wrapped, _Counted(target))["total_comparisons"] == _Counted.calls

        ordered = [_Counted(v) for v in range(200)]
        _Counted.calls = 0
        assert binary_search(ordered, _Counted(target))["total_comparisons"] == _Counted.calls


def run_no_copy_tests():
    ordered = [1, 3, 5, 7, 9]
    for target in (1, 5, 9, 4):
        copied = binary_search_prevalidated(ordered, target)
        direct = binary_search_prevalidated(ordered, target, copy=False)
        assert direct["result"] == copied["result"]
        assert direct["comparisons"] == copied["comparisons"]
    assert ordered == [1, 3, 5, 7, 9]


def run_searching_tests():
    assert linear_search([], 1)["result"]["found"] is False
    assert linear_search([7], 7)["result"]["index"] == 0
    assert linear_search([4,8,2], 8)["result"]["index"] == 1
    assert linear_search([4,8,2], 9)["result"]["found"] is False
    assert binary_search([], 1)["result"]["found"] is False
    assert binary_search([7], 7)["result"]["index"] == 0
    assert binary_search([1,3,5,7,9], 1)["result"]["index"] == 0
    assert binary_search([1,3,5,7,9], 9)["result"]["index"] == 4
    assert binary_search([1,3,5,7,9], 4)["result"]["found"] is False
    assert binary_search([1,2,2,2,3], 2)["result"]["index"] == 1
    assert binary_search([4,4,4,4], 4)["result"]["index"] == 0
    assert binary_search([4,4,4,4], 3)["result"]["found"] is False
    assert binary_search([4,4,4,4], 5)["result"]["found"] is False
    assert binary_search_prevalidated([1,3,5,7], 7)["result"]["index"] == 3
    try:
        binary_search([3,1,2], 1)
        raise AssertionError("Binary Search should reject unsorted input.")
    except ValueError:
        pass
    checked = auto_search([1,3,5,7], 5)
    assert checked["algorithm"] == "Binary Search"
    assert checked["validation_comparisons"] == 3
    assert auto_search([7,1,5], 5)["algorithm"] == "Linear Search"
    large = list(range(5000))
    assert binary_search(large, 4999)["result"]["index"] == 4999
    assert linear_search(large, 4999)["result"]["index"] == 4999
    run_sorted_position_tests()
    run_no_copy_tests()
    run_comparison_count_tests()
    return "All searching tests passed."


if __name__ == "__main__":
    print(run_searching_tests())
