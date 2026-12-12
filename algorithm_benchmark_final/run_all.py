"""Regenerate every CSV, chart and the report from the current code.

Usage: python run_all.py        (needs matplotlib)
"""
import csv
import hashlib
import platform
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sorting
import searching

HERE = Path(__file__).resolve().parent
REPEATS = 7
SEEDS = sorting.DEFAULT_SEEDS


def write_csv(name, rows):
    with open(HERE / name, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def read_csv(name):
    with open(HERE / name, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def summarize(rows, keys, time_columns, counters):
    """Median of the per-seed medians; median/min/max of each counter."""
    groups = {}
    for row in rows:
        groups.setdefault(tuple(row[k] for k in keys), []).append(row)
    summary = []
    for key, items in groups.items():
        out = dict(zip(keys, key))
        out["seeds"] = len(items)
        out["repeats_per_seed"] = items[0]["repeats"]
        for column in time_columns:
            values = [r[column] for r in items if r[column] != ""]
            out[column] = statistics.median(values) if values else ""
        for column in counters:
            values = [r[column] for r in items]
            out[column + "_median"] = statistics.median(values)
            out[column + "_min"] = min(values)
            out[column + "_max"] = max(values)
        summary.append(out)
    return summary


def line_chart(filename, title, ylabel, series, log=False):
    plt.figure(figsize=(8, 5))
    for label, points in series.items():
        plt.plot([p[0] for p in points], [p[1] for p in points], marker="o", label=label)
    if log:
        plt.yscale("log")
    plt.title(title)
    plt.xlabel("Input size (number of elements)")
    plt.ylabel(ylabel)
    plt.grid(alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig(HERE / filename, dpi=160)
    plt.close()


def series_from(rows, filter_key, filter_value, label_key, y_key):
    series = {}
    for r in rows:
        if r[filter_key] == filter_value:
            series.setdefault(r[label_key], []).append((int(r["size"]), float(r[y_key])))
    return series


def make_charts():
    rows = read_csv("sorting_benchmark_summary.csv")
    for pattern in ("random", "sorted", "reverse", "nearly_sorted"):
        title = f"Sorting: {pattern.replace('_', ' ').title()} data ({len(SEEDS)} seeds)"
        line_chart(f"sorting_{pattern}_time.png", title, "Median execution time (seconds)",
                   series_from(rows, "pattern", pattern, "algorithm", "median_execution_time_seconds"))
        line_chart(f"sorting_{pattern}_comparisons.png", title, "Comparisons (median across seeds)",
                   series_from(rows, "pattern", pattern, "algorithm", "comparisons_median"))
    rows = read_csv("searching_benchmark_summary.csv")
    for case in ("original_first", "original_middle", "original_last", "missing"):
        line_chart(f"searching_{case}.png",
                   f"Searching: {case.replace('_', ' ')} ({len(SEEDS)} seeds, log scale)",
                   "Median total time (seconds, log scale)",
                   series_from(rows, "target_case", case, "scenario", "total_time_median_seconds"),
                   log=True)
    rows = read_csv("quick_sort_stress_summary.csv")
    for r in rows:
        r["label"] = f"{r['algorithm']} - {r['pattern']}"
        r["group"] = "all"
    line_chart("quick_sort_stress_comparisons.png", "Quick Sort vs Merge Sort: stress patterns",
               "Comparisons (log scale)",
               series_from([r for r in rows if r["algorithm"] == "Quick Sort"]
                           + [r for r in rows if r["algorithm"] == "Merge Sort" and r["pattern"] == "random"],
                           "group", "all", "label", "comparisons_median"), log=True)


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def num(text):
    return f"{float(text):,.0f}"


def ms(text):
    return f"{float(text) * 1000:.3f}"


def make_report():
    sort_rows = read_csv("sorting_benchmark_summary.csv")
    search_rows = read_csv("searching_benchmark_summary.csv")
    stress = read_csv("quick_sort_stress_summary.csv")
    nearly = read_csv("nearly_sorted_cases.csv")
    largest = max(int(r["size"]) for r in sort_rows)
    largest_search = max(int(r["size"]) for r in search_rows)

    sort_table = table(
        ["Pattern", "Algorithm", "Median time (ms)", "Comparisons (median)", "Operations (median)"],
        [[r["pattern"], r["algorithm"], ms(r["median_execution_time_seconds"]),
          num(r["comparisons_median"]), num(r["operations_median"])]
         for r in sort_rows if int(r["size"]) == largest])
    nearly_table = table(
        ["Case", "Adjacent inversions", "Auto choice", "Insertion comparisons", "Merge comparisons"],
        [[r["case"], r["adjacent_inversions"], r["auto_choice"],
          num(r["insertion_comparisons"]), num(r["merge_comparisons"])] for r in nearly])
    stress_table = table(
        ["Pattern", "Algorithm", "Median time (ms)", "Comparisons (median)"],
        [[r["pattern"], r["algorithm"], ms(r["median_execution_time_seconds"]),
          num(r["comparisons_median"])] for r in stress if int(r["size"]) == largest])
    search_table = table(
        ["Target case", "Scenario", "Search", "Sorting", "Validation", "Total", "Median total (ms)"],
        [[r["target_case"], r["scenario"], num(r["search_comparisons_median"]),
          num(r["sorting_comparisons_median"]), num(r["validation_comparisons_median"]),
          num(r["total_comparisons_median"]), ms(r["total_time_median_seconds"])]
         for r in search_rows if int(r["size"]) == largest_search])
    copy_table = table(
        ["n", "With copy (us)", "Without copy (us)"],
        [[f"{n:,}",
          *(f"{statistics.median(float(r[c]) for r in search_rows if int(r['size']) == n and r['scenario'].startswith('Binary')) * 1e6:.2f}"
            for c in ("total_time_median_seconds", "search_time_no_copy_median_seconds"))]
         for n in sorted({int(r["size"]) for r in search_rows})])
    code_id = {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest()[:12]
               for n in ("sorting.py", "searching.py")}

    report = f"""# Algorithm Benchmark Report

## Experimental setup
- Sorting sizes: 100, 500, 1,000. Patterns: random, sorted, reverse, nearly sorted (one adjacent swap in the middle).
- Searching sizes: 100, 1,000, 5,000.
- Seeds: {", ".join(map(str, SEEDS))}. Every case is repeated {REPEATS} times per seed.
- **Median calculation:** first the median of the {REPEATS} repeats for each seed, then the median of those {len(SEEDS)} per-seed medians.
- Counters are deterministic for the same data. They can differ between seeds, so the summary CSVs give median, minimum and maximum.
- Timings use `perf_counter` and **depend on the machine, Python version and system load**. Compare trends rather than exact values.
- This run: Python {platform.python_version()}. Code fingerprints (SHA-256 prefix): sorting.py `{code_id['sorting.py']}`, searching.py `{code_id['searching.py']}`.

## Sorting

### Results at n = {largest:,}
{sort_table}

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
{nearly_table}

The heuristic counts neighbouring pairs that are out of order; it does not measure how far elements are from their final positions. Moving one element end to end is still cheap for Insertion Sort. **`halves_swapped` is a counterexample:** it has a single adjacent inversion, so Insertion Sort is chosen, yet it needs far more comparisons than Merge Sort. The choice is therefore not a promise of best performance. The rule was left unchanged.

### Quick Sort worst case
Median-of-three improves pivot choice but **does not remove the O(n^2) worst case**. Quick Sort here uses two-way partitioning that sends values equal to the pivot to one side, so heavily duplicated data is a bad case.

Results at n = {largest:,}:

{stress_table}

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

### Comparisons and time at n = {largest_search:,}
Total = Search + Sorting + Validation, and each stage is counted once. A test with an instrumented value type confirms that the totals equal the comparisons actually executed.

{search_table}

Values are medians across seeds.

### Interpretation
- For a single lookup, Merge Sort + Binary Search costs more than one linear scan, because sorting is O(n log n). Sorting pays off when the same sorted data is searched many times.
- Linear Search cost depends on the target's position in the original list: 1, about n/2, or n comparisons.
- Binary Search makes O(log n) comparisons. See the copy-cost table below for its time.
- Selection Sort always makes n(n-1)/2 comparisons. Insertion Sort is close to linear on sorted data and quadratic on reverse data.

### Binary Search time: with and without the list copy
`binary_search_prevalidated(data, target)` copies the list by default, so that time includes O(n) work. `copy=False` searches the given sequence directly and measures the O(log n) search only. Pre-sorted scenario, median across seeds and target cases:

{copy_table}

The main timing columns and charts keep the copy, so that all scenarios are measured the same way. The no-copy time is in the `search_time_no_copy_median_seconds` column.

## Known limitations
- **Nearly Sorted:** the heuristic only counts adjacent inversions. It can pick Insertion Sort for unsuitable input such as `halves_swapped`. It is deliberately left unchanged; a displacement-aware measure is a possible improvement.
- **Quick Sort:** Median-of-Three does not prevent the O(n^2) worst case, especially on duplicate-heavy input. Three-Way Partitioning is a possible future improvement.

## Files
- `sorting_benchmark.csv`, `searching_benchmark.csv`, `quick_sort_stress.csv`: one row per seed and case.
- `*_summary.csv`: results combined across seeds.
- `nearly_sorted_cases.csv`: heuristic experiment.
- `run_all.py`: runs the tests and regenerates all CSV files, charts and this report.
"""
    (HERE / "BENCHMARK_REPORT.md").write_text(report, encoding="utf-8")


def main():
    print(sorting.run_sorting_tests())
    print(searching.run_searching_tests())

    rows = sorting.benchmark_sorting(seeds=SEEDS, repeats=REPEATS)
    write_csv("sorting_benchmark.csv", rows)
    write_csv("sorting_benchmark_summary.csv", summarize(
        rows, ["size", "pattern", "algorithm"],
        ["median_execution_time_seconds"], ["comparisons", "operations"]))

    rows = sorting.benchmark_quick_sort_stress(seeds=SEEDS, repeats=REPEATS)
    write_csv("quick_sort_stress.csv", rows)
    write_csv("quick_sort_stress_summary.csv", summarize(
        rows, ["size", "pattern", "algorithm"],
        ["median_execution_time_seconds"], ["comparisons", "operations"]))

    rows = searching.benchmark_searching(seeds=SEEDS, repeats=REPEATS)
    write_csv("searching_benchmark.csv", rows)
    write_csv("searching_benchmark_summary.csv", summarize(
        rows, ["size", "target_case", "scenario"],
        ["sorting_time_median_seconds", "search_time_median_seconds", "total_time_median_seconds",
         "search_time_no_copy_median_seconds"],
        ["search_comparisons", "sorting_comparisons", "validation_comparisons",
         "total_comparisons", "operations"]))

    cases = []
    for name, values in sorting.nearly_sorted_cases(1000).items():
        cases.append({
            "case": name, "size": len(values),
            "adjacent_inversions": sum(a > b for a, b in zip(values, values[1:])),
            "auto_choice": sorting.choose_sorting_algorithm(values),
            "insertion_comparisons": sorting.insertion_sort(values)["comparisons"],
            "merge_comparisons": sorting.merge_sort(values)["comparisons"]})
    write_csv("nearly_sorted_cases.csv", cases)

    make_charts()
    make_report()


if __name__ == "__main__":
    main()
