# Algorithm Benchmark Report

## Experimental setup
- Sorting sizes: 100, 500, 1,000. Patterns: random, sorted, reverse, nearly sorted (one adjacent swap in the middle).
- Searching sizes: 100, 1,000, 5,000.
- Seeds: 42, 7, 123, 2024, 99. Every case is repeated 7 times per seed.
- **Median calculation:** first the median of the 7 repeats for each seed, then the median of those 5 per-seed medians.
- Counters are deterministic for the same data. They can differ between seeds, so the summary CSVs give median, minimum and maximum.
- Timings use `perf_counter` and **depend on the machine, Python version and system load**. Compare trends rather than exact values.
- This run: Python 3.12.3. Code fingerprints (SHA-256 prefix): sorting.py `9134695f5fa1`, searching.py `3a921309889a`.

## Sorting

### Results at n = 1,000
| Pattern | Algorithm | Median time (ms) | Comparisons (median) | Operations (median) |
|---|---|---|---|---|
| random | Insertion Sort | 17.404 | 251,467 | 251,471 |
| random | Selection Sort | 18.277 | 499,500 | 1,984 |
| random | Merge Sort | 1.207 | 8,720 | 9,976 |
| random | Quick Sort | 0.949 | 10,670 | 10,476 |
| sorted | Insertion Sort | 0.072 | 999 | 999 |
| sorted | Selection Sort | 18.933 | 499,500 | 0 |
| sorted | Merge Sort | 0.950 | 4,932 | 9,976 |
| sorted | Quick Sort | 0.660 | 9,052 | 2,088 |
| reverse | Insertion Sort | 35.030 | 499,500 | 500,470 |
| reverse | Selection Sort | 19.142 | 499,500 | 1,028 |
| reverse | Merge Sort | 0.955 | 5,060 | 9,976 |
| reverse | Quick Sort | 1.128 | 15,711 | 17,440 |
| nearly_sorted | Insertion Sort | 0.071 | 1,000 | 1,000 |
| nearly_sorted | Selection Sort | 17.664 | 499,500 | 2 |
| nearly_sorted | Merge Sort | 0.989 | 4,933 | 9,976 |
| nearly_sorted | Quick Sort | 0.610 | 9,059 | 2,078 |

### Automatic selection: rule priority
The first matching rule wins:

1. `stable_required=True` -> Merge Sort (even for small, nearly sorted or low-memory input).
2. n <= 32 -> Insertion Sort.
3. Nearly sorted (at most 5% adjacent inversions) -> Insertion Sort.
4. `low_memory=True` -> Quick Sort.
5. Otherwise -> Merge Sort.

So `low_memory` has an effect only when rules 1-3 do not apply. Insertion Sort is also stable, but a stability request always selects Merge Sort.

Note on memory: Quick Sort partitions in place, but like the other functions here it first copies the input, so total extra memory is still O(n). The saving is in auxiliary working storage (an O(log n) stack instead of merge buffers).

### Nearly Sorted is an estimate, not a guarantee (n = 1,000)
| Case | Adjacent inversions | Auto choice | Insertion comparisons | Merge comparisons |
|---|---|---|---|---|
| adjacent_swap | 1 | Insertion Sort | 1,000 | 4,933 |
| far_swap | 2 | Insertion Sort | 2,994 | 5,930 |
| first_to_end | 1 | Insertion Sort | 1,997 | 4,941 |
| last_to_front | 1 | Insertion Sort | 1,997 | 5,922 |
| swapped_pairs_every_10 | 100 | Merge Sort | 1,098 | 4,984 |
| halves_swapped | 1 | Insertion Sort | 250,998 | 4,932 |

The heuristic counts neighbouring pairs that are out of order; it does not measure how far elements are from their final positions. Moving one element end to end is still cheap for Insertion Sort. **`halves_swapped` is a counterexample:** it has a single adjacent inversion, so Insertion Sort is chosen, yet it needs far more comparisons than Merge Sort. The choice is therefore not a promise of best performance. The rule was left unchanged.

### Quick Sort worst case
Median-of-three improves pivot choice but **does not remove the O(n^2) worst case**. Quick Sort here uses two-way partitioning that sends values equal to the pivot to one side, so heavily duplicated data is a bad case.

Results at n = 1,000:

| Pattern | Algorithm | Median time (ms) | Comparisons (median) |
|---|---|---|---|
| random | Merge Sort | 1.146 | 8,698 |
| random | Quick Sort | 0.859 | 11,001 |
| few_unique | Merge Sort | 1.069 | 8,175 |
| few_unique | Quick Sort | 5.208 | 105,212 |
| all_equal | Merge Sort | 0.952 | 4,932 |
| all_equal | Quick Sort | 21.368 | 502,497 |
| organ_pipe | Merge Sort | 0.929 | 5,487 |
| organ_pipe | Quick Sort | 6.483 | 85,433 |

- `all_equal` is quadratic: about n^2/2 comparisons.
- `few_unique` (values 0-4) also grows quadratically, because each distinct value forms a large block of duplicates.
- `organ_pipe` (rising then falling) is a harder shape for median-of-three; see the table for its measured cost.
- `auto_sort(..., low_memory=True)` can pick Quick Sort for duplicate-heavy data, because the selection rules do not check for duplicates.
- Possible future improvement (not implemented): three-way partitioning.

## Searching

### What each scenario measures
- **Linear Search (unsorted):** scans the original unsorted list.
- **Merge Sort + Binary Search:** includes both the sorting cost and the search cost.
- **Binary Search (pre-sorted input):** does **not** include sorting cost, because sorted input is a precondition of this scenario.

The two Binary Search scenarios skip sortedness validation, so their validation comparisons are 0. `binary_search` and `auto_search` do validate, and report it in `validation_comparisons`.

### Target case names
`original_first`, `original_middle` and `original_last` describe the target's position in the **original unsorted list only**. After sorting, the same target can be anywhere. The CSV records `target_index_in_original` and `target_index_in_sorted` (-1 means absent). Tests for the first, middle and last positions of the **sorted** list, and for missing values, check both `found` and `index`.

### Comparisons and time at n = 5,000
Total = Search + Sorting + Validation, and each stage is counted once. A test with an instrumented value type confirms that the totals equal the comparisons actually executed.

| Target case | Scenario | Search | Sorting | Validation | Total | Median total (ms) |
|---|---|---|---|---|---|---|
| original_first | Linear Search (unsorted) | 1 | 0 | 0 | 1 | 0.007 |
| original_first | Merge Sort + Binary Search | 23 | 55,203 | 0 | 55,228 | 7.450 |
| original_first | Binary Search (pre-sorted input) | 23 | 0 | 0 | 23 | 0.006 |
| original_middle | Linear Search (unsorted) | 2,501 | 0 | 0 | 2,501 | 0.123 |
| original_middle | Merge Sort + Binary Search | 25 | 55,203 | 0 | 55,228 | 7.599 |
| original_middle | Binary Search (pre-sorted input) | 25 | 0 | 0 | 25 | 0.006 |
| original_last | Linear Search (unsorted) | 5,000 | 0 | 0 | 5,000 | 0.242 |
| original_last | Merge Sort + Binary Search | 23 | 55,203 | 0 | 55,226 | 7.605 |
| original_last | Binary Search (pre-sorted input) | 23 | 0 | 0 | 23 | 0.006 |
| missing | Linear Search (unsorted) | 5,000 | 0 | 0 | 5,000 | 0.241 |
| missing | Merge Sort + Binary Search | 26 | 55,203 | 0 | 55,229 | 7.389 |
| missing | Binary Search (pre-sorted input) | 26 | 0 | 0 | 26 | 0.006 |

Values are medians across seeds.

### Interpretation
- For a single lookup, Merge Sort + Binary Search costs more than one linear scan, because sorting is O(n log n). Sorting pays off when the same sorted data is searched many times.
- Linear Search cost depends on the target's position in the original list: 1, about n/2, or n comparisons.
- Binary Search makes O(log n) comparisons. See the copy-cost table below for its time.
- Selection Sort always makes n(n-1)/2 comparisons. Insertion Sort is close to linear on sorted data and quadratic on reverse data.

### Binary Search time: with and without the list copy
`binary_search_prevalidated(data, target)` copies the list by default, so that time includes O(n) work. `copy=False` searches the given sequence directly and measures the O(log n) search only. Pre-sorted scenario, median across seeds and target cases:

| n | With copy (us) | Without copy (us) |
|---|---|---|
| 100 | 0.86 | 0.77 |
| 1,000 | 2.02 | 1.22 |
| 5,000 | 5.77 | 1.49 |

The main timing columns and charts keep the copy, so that all scenarios are measured the same way. The no-copy time is in the `search_time_no_copy_median_seconds` column.

## Known limitations
- **Nearly Sorted:** the heuristic only counts adjacent inversions. It can pick Insertion Sort for unsuitable input such as `halves_swapped`. It is deliberately left unchanged; a displacement-aware measure is a possible improvement.
- **Quick Sort:** Median-of-Three does not prevent the O(n^2) worst case, especially on duplicate-heavy input. Three-Way Partitioning is a possible future improvement.

## Files
- `sorting_benchmark.csv`, `searching_benchmark.csv`, `quick_sort_stress.csv`: one row per seed and case.
- `*_summary.csv`: results combined across seeds.
- `nearly_sorted_cases.csv`: heuristic experiment.
- `run_all.py`: runs the tests and regenerates all CSV files, charts and this report.
