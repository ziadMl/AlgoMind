"""
Recursive Binary Search (the second version required by the plan).

Same rules as binary_search() in searching.py, so the two can be compared fairly:
- the data must be sorted ascending (validated first, O(n));
- it returns the FIRST index of the target (leftmost match), or -1;
- comparisons are counted exactly like the iterative version;
- recursive calls are reported in "recursive_calls".
"""
from time import perf_counter
from .searching import _make_output, _check_sorted


def binary_search_recursive(data, target):
    start = perf_counter()
    arr = list(data)
    is_sorted, validation_comparisons = _check_sorted(arr)
    if not is_sorted:
        raise ValueError("Binary Search requires data sorted in ascending order.")

    comparisons = operations = calls = 0

    def search(low, high, found):
        nonlocal comparisons, operations, calls
        calls += 1
        if low > high:                       # base case: empty range
            return found
        middle = (low + high) // 2
        operations += 1
        comparisons += 1
        if arr[middle] == target:
            operations += 1
            return search(low, middle - 1, middle)   # keep looking to the left
        comparisons += 1
        operations += 1
        if arr[middle] < target:
            return search(middle + 1, high, found)
        return search(low, middle - 1, found)

    index = search(0, len(arr) - 1, -1)
    return _make_output("Binary Search (Recursive)",
        {"target": target, "index": index, "found": index != -1},
        start, comparisons, operations,
        "O(log n) search + O(log n) call stack; O(n) validation",
        validation_comparisons=validation_comparisons,
        search_comparisons=comparisons,
        recursive_calls=calls)


def run_recursive_search_tests():
    import random
    from .searching import binary_search
    rng = random.Random(3)
    cases = [[], [5], [1, 2, 3], [2, 2, 2, 2], [1, 3, 3, 3, 7, 9]]
    cases += [sorted(rng.randint(-50, 50) for _ in range(rng.randint(0, 200))) for _ in range(50)]
    for arr in cases:
        targets = set(arr) | {-1000, 1000}
        for t in targets:
            rec = binary_search_recursive(arr, t)
            it = binary_search(arr, t)
            # same answer AND same number of comparisons as the iterative version
            assert rec["result"] == it["result"], (arr, t)
            assert rec["comparisons"] == it["comparisons"], (arr, t)
            assert rec["result"]["index"] == (arr.index(t) if t in arr else -1)
    try:
        binary_search_recursive([3, 1, 2], 1)
        raise AssertionError("unsorted input must raise ValueError")
    except ValueError:
        pass
    return "All recursive search tests passed."


if __name__ == "__main__":
    print(run_recursive_search_tests())
