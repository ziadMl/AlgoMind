"""Reproducible test data (fixed seeds), so every algorithm sees the same input."""
import random

PATTERNS = ("random", "sorted", "reverse", "nearly_sorted", "few_unique")


def make_list(n, pattern="random", seed=42):
    rng = random.Random(seed)
    if pattern == "few_unique":
        return [rng.randint(0, 4) for _ in range(n)]
    data = [rng.randint(-10_000, 10_000) for _ in range(n)]
    if pattern == "random":
        return data
    data.sort()
    if pattern == "sorted":
        return data
    if pattern == "reverse":
        return data[::-1]
    if pattern == "nearly_sorted":            # 1% of positions get an adjacent swap
        for _ in range(max(1, n // 100)):
            if n > 1:
                i = rng.randrange(n - 1)
                data[i], data[i + 1] = data[i + 1], data[i]
        return data
    raise ValueError(f"unknown pattern {pattern!r}; choose one of {PATTERNS}")


def make_items(n, seed=42, max_value=100, max_weight=30):
    rng = random.Random(seed)
    return [(rng.randint(1, max_value), rng.randint(1, max_weight)) for _ in range(n)]


def default_capacity(items):
    """Half of the total weight: some items fit, some do not (the interesting case)."""
    return max(1, sum(w for _, w in items) // 2)


def make_inputs(problem, n, pattern="random", seed=42, **extra):
    """Inputs for one problem at size n (used by the scaling benchmark)."""
    if problem == "sorting":
        return {"data": make_list(n, pattern, seed), **extra}
    if problem == "searching":
        data = make_list(n, pattern, seed)
        target = extra.pop("target", data[n // 2] if n else 0)
        return {"data": data, "target": target, "queries": extra.pop("queries", 1), **extra}
    if problem == "min_max":
        return {"data": make_list(n, pattern, seed)}
    if problem == "fibonacci":
        return {"n": n}
    if problem == "knapsack":
        kind = extra.get("kind", "0/1")
        items = make_items(n, seed)
        cap = default_capacity(items)
        if kind == "fractional":
            return {"items": [], "divisible_items": items, "capacity": cap}
        if kind == "hybrid":
            half = n // 2
            return {"items": items[:half], "divisible_items": items[half:], "capacity": cap}
        return {"items": items, "divisible_items": [], "capacity": cap}
    raise ValueError(f"unknown problem {problem!r}")
