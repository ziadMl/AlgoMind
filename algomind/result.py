"""
Unified result format for AlgoMind.

The algorithm modules (sorting, searching, optimization) were written by
different team members and return slightly different dictionaries.
normalize() converts any of them into ONE shape, without changing the
original modules:

{
    "algorithm":      str,          # e.g. "Merge Sort"
    "problem":        str,          # "sorting" / "searching" / "knapsack" / "recursion"
    "result":         any,          # the answer itself (sorted list, index, max_value ...)
    "execution_time": float,        # seconds
    "comparisons":    int,          # data comparisons (each module documents its rule)
    "operations":     int | None,   # data moves/writes; None if the module does not count them
    "complexity":     str,          # theoretical Big-O
    "counters":       dict,         # every other numeric counter (calls, nodes, table_cells ...)
    "notes":          dict,         # text info (selection_reason, counter_note ...)
}
"""

CORE_KEYS = ("algorithm", "result", "execution_time", "comparisons", "operations", "complexity")


def normalize(raw, problem):
    """Return a NEW dict in the unified format. `raw` is not modified."""
    result = raw.get("result")
    counters, notes = {}, {}

    # optimization module: extra counters live inside result["counters"]
    if isinstance(result, dict) and "counters" in result:
        counters.update(result["counters"])
        result = {k: v for k, v in result.items() if k != "counters"}

    # sorting / searching modules: extra fields live at the top level
    for key, value in raw.items():
        if key in CORE_KEYS:
            continue
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            counters[key] = value
        else:
            notes[key] = value

    return {
        "algorithm": raw["algorithm"],
        "problem": problem,
        "result": result,
        "execution_time": raw["execution_time"],
        "comparisons": raw["comparisons"],
        "operations": raw.get("operations"),
        "complexity": raw["complexity"],
        "counters": counters,
        "notes": notes,
    }
