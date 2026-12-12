# AlgoMind

Smart algorithm selection and performance analysis. The user picks a problem and an input;
AlgoMind analyzes the input, chooses a suitable algorithm with written rules, explains why,
runs every alternative on the same input, verifies the results and shows the measurements
and the theoretical complexity.

Problems: Sorting, Searching, Knapsack (0/1, fractional, hybrid), Fibonacci (recursion vs DP),
Min-Max (Divide & Conquer vs linear scan).

## Install

Python 3.10 – 3.13 is recommended (Streamlit needs pandas / pyarrow wheels; if
`pip install` fails on a very new Python such as 3.15, install Python 3.13 and use it).

    python -m pip install -r requirements.txt

## Run

Open a terminal in the project folder (the one that contains `app.py`):

    python -m streamlit run app.py   # dashboard in the browser
    python -m pytest -q           # all tests

Each module also runs its own tests, e.g. `python -m algomind.algorithms.sorting`.
Always use `python -m ...` from the project folder (not `python file.py`), because the
modules import each other as a package.

## Structure

    app.py                              Streamlit dashboard
    algomind/
      ui.py                             palette, fonts, entrance page, HTML helpers
      result.py                         unified result format: normalize()
      registry.py                       every algorithm, one call style, size limits
      theory.py                         recurrences, solutions and proofs
      algorithms/
        sorting.py                      Insertion, Selection, Merge, Quick Sort   (Task 1)
        searching.py                    Linear, Binary Search (iterative)         (Task 1)
        searching_recursive.py          Binary Search (recursive)
        optimization.py                 Knapsack, Fibonacci, Min-Max D&C          (Task 2)
        min_max_iterative.py            Min-Max linear scan (baseline)
      engine/
        input_analyzer.py               features of the input (size, order, kind ...)
        decision_engine.py              rules that choose one algorithm + reason
      benchmark/
        generators.py                   reproducible test data (fixed seeds)
        runner.py                       solve / run / compare / scaling + verification
      tests/test_algomind.py            pytest suite (includes the original tests)

The Task 1 and Task 2 modules are kept as written; the only change is a package import in
`searching.py` (`from .sorting import ...`).

## How a run works

1. **Input Analyzer** describes the input (it does not choose).
2. **Decision Engine** applies the first matching rule and returns the choice, the reason
   with the actual numbers, the alternatives and the ones skipped (with why).
3. **Benchmarking Engine** runs the chosen algorithm and every alternative on the same input:
   1 warm-up run + median of N runs; comparisons are counted inside the algorithms.
4. Every result is **verified** (sorted output, first index, min/max, F(n), knapsack
   feasibility, agreement of the exact knapsack algorithms) before it is shown.

## Selection rules

| Problem | Rule (first match wins) | Choice |
|---|---|---|
| Sorting | stable sort required | Merge Sort |
| | n <= 32 | Insertion Sort |
| | sorted or nearly sorted (<= 5% adjacent inversions) | Insertion Sort |
| | low memory | Quick Sort |
| | otherwise | Merge Sort (O(n log n) worst case) |
| Searching | data sorted | Binary Search |
| | unsorted, k searches, k*n <= n log n + k log n | Linear Search |
| | unsorted, many searches | Merge Sort once + Binary Search |
| Knapsack | items divisible | Fractional Greedy (value/weight) |
| | divisible + indivisible | Hybrid (subsets + greedy) |
| | 0/1, integer weights, n*(W+1) <= 5,000,000 | Dynamic Programming |
| | 0/1, n <= 40 | Meet-in-the-Middle |
| | 0/1, otherwise | Branch & Bound |
| Fibonacci | always | Bottom-up DP |
| Min-Max | n >= 2 | Divide & Conquer (fewer comparisons) |

Only algorithms that solve the same problem are compared: fractional, 0/1 and hybrid
knapsack are different problems and are never compared with each other.

## Known limitations

- "Nearly sorted" is a heuristic on adjacent pairs (two swapped halves look nearly sorted).
- Quick Sort with this two-way partition is quadratic on all-equal input.
- Times depend on the machine and Python version; compare trends and counters.
- Slow algorithms are skipped above a size limit (see `registry.py`) to keep the dashboard responsive.
