# Sorting & Searching Benchmark

## Requirements
- Python 3
- matplotlib (only for `run_all.py`): `python -m pip install -r requirements.txt`

## How to run
1. Extract the whole ZIP into a folder. Do not run files from inside the ZIP.
2. Open a terminal in that folder (VS Code: File > Open Folder).
3. Run:

        python sorting.py      # sorting tests
        python searching.py    # searching tests
        python run_all.py      # tests + benchmarks, CSV files, charts, report

Keep all `.py` files from the same ZIP together; mixing old and new copies causes import errors.
`run_all.py` overwrites the CSV files, charts and `BENCHMARK_REPORT.md`. Timings differ between machines.

## Contents
- `sorting.py`: Insertion, Selection, Merge and Quick Sort, duplicate detection, merging, automatic selection.
- `searching.py`: Linear Search, Binary Search, automatic selection.
- `run_all.py`: regenerates all results.
- `BENCHMARK_REPORT.md`: method, results and known limitations.
- `*.csv`, `*.png`: results and charts (`*_summary.csv` combines the seeds).

## Not included
An Optimization module is not part of this package.
