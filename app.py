"""
AlgoMind dashboard.   Run from the project folder:   python -m streamlit run app.py
"""
import csv
import io
from fractions import Fraction

import altair as alt
import pandas as pd
import streamlit as st

from algomind import ui
from algomind.benchmark import runner
from algomind.benchmark.generators import make_inputs, PATTERNS
from algomind.algorithms.optimization import to_display_result
from algomind.registry import label
from algomind.theory import get_theory

st.set_page_config(page_title="AlgoMind · Think Beyond Algorithm", page_icon="✦", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown(ui.BASE_CSS + ui.LOGO_CSS, unsafe_allow_html=True)

PROBLEMS = {
    "Sorting": "sorting",
    "Searching": "searching",
    "Knapsack": "knapsack",
    "Fibonacci": "fibonacci",
    "Min-Max": "min_max",
}
PROBLEM_HINT = {
    "sorting": "Put a list of numbers in order. Compares Insertion, Selection, Merge and Quick Sort.",
    "searching": "Find a value in a list. Compares Linear Search with Binary Search (iterative and recursive).",
    "knapsack": "Fill a bag of capacity W with the most valuable items: 0/1, fractional or hybrid items.",
    "fibonacci": "Compute F(n). Compares naive recursion with memoization and bottom-up dynamic programming.",
    "min_max": "Find the smallest and largest value. Compares a linear scan with Divide & Conquer.",
}
MAX_N = {"sorting": 20_000, "searching": 200_000, "min_max": 200_000, "fibonacci": 5_000, "knapsack": 300}
DEFAULT_N = {"sorting": 500, "searching": 1_000, "min_max": 1_000, "fibonacci": 25, "knapsack": 16}
SCALING_SIZES = {
    "sorting": [100, 250, 500, 1000, 2000],
    "searching": [1_000, 5_000, 20_000, 50_000],
    "min_max": [1_000, 10_000, 50_000, 100_000],
    "fibonacci": [5, 10, 15, 20, 25, 30],
    "knapsack": [8, 10, 12, 14, 16, 18],
}
VERIFY_TEXT = {True: "✓ Verified", False: "✕ Wrong result", None: "! Partly verified"}

# ------------------------------------------------------------ entrance page  (?page=start opens the app)
if st.query_params.get("page") != "start":
    st.markdown(ui.HOME_CSS + ui.HOME_HTML, unsafe_allow_html=True)
    st.stop()


# ------------------------------------------------------------ parsing helpers
def parse_number(text):
    text = text.strip()
    try:
        return int(text)
    except ValueError:
        return float(text)


def parse_list(text):
    parts = text.replace("\n", ",").replace(";", ",").replace(" ", ",").split(",")
    return [parse_number(p) for p in parts if p.strip()]


def exact(text):
    """Knapsack numbers: '0.1' becomes the exact Fraction 1/10 (not the float 0.1)."""
    q = Fraction(text.strip())
    return q.numerator if q.denominator == 1 else q


def parse_items(text):
    """One item per line:  value, weight   or   value, weight, d   (d = divisible)."""
    items, divisible = [], []
    for n, line in enumerate(text.strip().splitlines(), 1):
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) not in (2, 3):
            raise ValueError(f"line {n}: write 'value, weight' or 'value, weight, d'")
        item = (exact(parts[0]), exact(parts[1]))
        (divisible if len(parts) == 3 and parts[2].lower() in ("d", "1", "yes", "true") else items).append(item)
    return items, divisible


def read_csv_column(file):
    rows = list(csv.reader(io.StringIO(file.getvalue().decode("utf-8-sig"))))
    values = []
    for row in rows:
        for cell in row:
            try:
                values.append(parse_number(cell))
                break
            except ValueError:
                continue                          # header or text cell
    return values


def read_csv_items(file):
    rows = list(csv.DictReader(io.StringIO(file.getvalue().decode("utf-8-sig"))))
    items, divisible = [], []
    for r in rows:
        r = {k.strip().lower(): (v or "").strip() for k, v in r.items()}
        item = (exact(r["value"]), exact(r["weight"]))
        (divisible if r.get("divisible", "0").lower() in ("1", "yes", "true", "d") else items).append(item)
    return items, divisible


def preview(values, k=20):
    return ", ".join(map(str, values[:k])) + (f", ... ({len(values):,} values)" if len(values) > k else "")


def show(x):
    return to_display_result(x) if isinstance(x, (dict, list, tuple)) else to_display_result([x])[0]



# ------------------------------------------------------------ charts (palette)
def _style(chart):
    return (chart.configure_view(strokeWidth=0).configure(background="transparent")
            .configure_axis(labelColor=ui.MOCHA, titleColor=ui.MOCHA_SOFT, gridColor=ui.SAND_DARK,
                            domainColor=ui.SAND_DARK, labelFont="Jost", titleFont="Jost", labelFontSize=12)
            .configure_legend(labelColor=ui.MOCHA, titleColor=ui.MOCHA_SOFT, labelFont="Jost", orient="bottom",
                              columns=2, labelLimit=260))


def bar_chart(df, value, title):
    base = alt.Chart(df).encode(
        y=alt.Y("algorithm:N", sort="x", title=None),
        x=alt.X(f"{value}:Q", title=title),
        color=alt.condition(alt.datum.chosen, alt.value(ui.PINK), alt.value(ui.MOCHA)),
        tooltip=["algorithm", alt.Tooltip(f"{value}:Q", format=",")])
    return _style(base.mark_bar(cornerRadiusEnd=6, height=22).properties(height=60 + 38 * len(df)))


def line_chart(df, value, title, chosen_name):
    names = list(dict.fromkeys(df["algorithm"]))
    others = [c for c in ui.SERIES if c != ui.PINK]
    colors = [ui.PINK if n == chosen_name else others[i % len(others)] for i, n in enumerate(names)]
    chart = alt.Chart(df).mark_line(point=alt.OverlayMarkDef(size=60, filled=True), strokeWidth=2.5).encode(
        x=alt.X("n:Q", title="input size n"), y=alt.Y(f"{value}:Q", title=title),
        color=alt.Color("algorithm:N", scale=alt.Scale(domain=names, range=colors), title=None),
        tooltip=["algorithm", "n", alt.Tooltip(f"{value}:Q", format=",.4~f")])
    return _style(chart.properties(height=330))


# ------------------------------------------------------------ header
st.markdown(ui.topbar(), unsafe_allow_html=True)

# ------------------------------------------------------------ step 1: problem
st.markdown('<div class="am-step"><b>Step 1</b> · choose a problem</div>', unsafe_allow_html=True)
problem_name = st.segmented_control("Problem", list(PROBLEMS), default="Sorting", label_visibility="collapsed",
                                    key="problem_name") or "Sorting"
problem = PROBLEMS[problem_name]
st.markdown(f'<div class="am-note" style="margin:.2rem 0 1.4rem">{ui.e(PROBLEM_HINT[problem])}</div>',
            unsafe_allow_html=True)

# ------------------------------------------------------------ step 2: data
st.markdown('<div class="am-step"><b>Step 2</b> · enter your data</div>', unsafe_allow_html=True)
inputs, error = None, None
with st.container(border=True):
    modes = ["Generate", "Type it", "Upload CSV"] if problem != "fibonacci" else ["Type it"]
    mode = st.segmented_control("Input", modes, default=modes[0], key=f"mode_{problem}") or modes[0]
    try:
        if problem in ("sorting", "searching", "min_max"):
            if mode == "Generate":
                c1, c2, c3 = st.columns(3)
                n = c1.number_input("Number of values n", 0, MAX_N[problem], DEFAULT_N[problem], step=100)
                pattern = c2.selectbox("Pattern", PATTERNS)
                seed = c3.number_input("Seed (same seed = same data)", 0, 10**6, 42)
                data = make_inputs("sorting", int(n), pattern, int(seed))["data"]
            elif mode == "Type it":
                data = parse_list(st.text_area("Values (separated by commas)", "38, 27, 43, 3, 9, 82, 10"))
            else:
                up = st.file_uploader("CSV file with one column of numbers", type="csv")
                data = read_csv_column(up) if up else []
            inputs = {"data": data}

            if problem == "sorting":
                o1, o2 = st.columns(2)
                inputs["stable_required"] = o1.toggle("Stable sort required")
                inputs["low_memory"] = o2.toggle("Low memory")
            if problem == "searching":
                t1, t2, t3 = st.columns(3)
                choice = t1.selectbox("Target", ["middle value", "first value", "last value", "missing", "custom"])
                if choice == "custom":
                    target = parse_number(t2.text_input("Custom target", "43"))
                elif not data or choice == "missing":
                    target = (max(data) + 1) if data else 0
                else:
                    target = data[{"middle value": len(data) // 2, "first value": 0, "last value": -1}[choice]]
                queries = t3.number_input("Expected number of searches", 1, 10**6, 1,
                                          help="Sorting once can pay off when you search many times.")
                inputs.update(target=target, queries=int(queries))

        elif problem == "fibonacci":
            inputs = {"n": int(st.number_input("n", 0, MAX_N["fibonacci"], DEFAULT_N["fibonacci"]))}

        elif problem == "knapsack":
            if mode == "Generate":
                c1, c2, c3 = st.columns(3)
                kind = c2.selectbox("Items", ["0/1 (indivisible)", "fractional (divisible)", "hybrid (both)"])
                max_items = 40 if kind.startswith("hybrid") else MAX_N["knapsack"]     # hybrid: half are 0/1, 2^k
                n = c1.number_input("Number of items", 0, max_items, min(DEFAULT_N["knapsack"], max_items),
                                    help="Hybrid: half of the items are indivisible and every subset of them is "
                                         "tried (2^k), so at most 40 items." if kind.startswith("hybrid") else None)
                seed = c3.number_input("Seed (same seed = same data)", 0, 10**6, 42)
                inputs = make_inputs("knapsack", int(n), seed=int(seed), kind=kind.split()[0])
                default_cap = inputs["capacity"]
            else:
                if mode == "Type it":
                    items, divisible = parse_items(st.text_area(
                        "Items: one per line 'value, weight' (add ', d' if the item can be split)",
                        "60, 10\n100, 20\n120, 30"))
                else:
                    up = st.file_uploader("CSV with columns value, weight[, divisible]", type="csv")
                    items, divisible = read_csv_items(up) if up else ([], [])
                total = sum(w for _, w in items + divisible)
                default_cap = max(1, int(total // 2)) if total else 50
                inputs = {"items": items, "divisible_items": divisible}
            inputs["capacity"] = exact(st.text_input("Capacity W", str(default_cap)))
    except Exception as exc:                          # bad typing / CSV: show it, do not crash
        error = f"Could not read the input: {exc}"

    with st.expander("Advanced"):
        repeats = st.slider("Repeats per measurement (the median is reported)", 1, 15, 5)

    if error:
        st.error(error)
    elif problem in ("sorting", "searching", "min_max"):
        st.markdown(f'<div class="am-out">{ui.e(preview(inputs["data"], 40))}</div>', unsafe_allow_html=True)

# ------------------------------------------------------------ step 3: analyze
st.markdown('<div class="am-step" style="margin-top:1.4rem"><b>Step 3</b> · let AlgoMind decide</div>',
            unsafe_allow_html=True)
_, mid, _ = st.columns([1, 1.2, 1])
go = mid.button("Analyze & choose the best algorithm", type="primary", width="stretch", disabled=bool(error))
if error:
    st.stop()

signature = repr((problem, inputs, repeats))
if go:
    try:
        with st.spinner("Analyzing, choosing and measuring ..."):
            solved = runner.solve(problem, inputs, repeats=repeats, warmup=1)
            compared, skipped = runner.compare(problem, inputs, repeats=repeats, warmup=1)
        st.session_state.update(run={"sig": signature, "problem": problem, "inputs": inputs, "repeats": repeats,
                                     "solved": solved, "compared": compared}, scaling=None)
    except (ValueError, TypeError) as exc:
        st.error(str(exc))
        st.stop()

state = st.session_state.get("run")
if not state or state["problem"] != problem:
    st.stop()
if state["sig"] != signature:
    st.warning("The data changed. Press **Analyze** again to update the results below.")

solved, compared, run_inputs = state["solved"], state["compared"], state["inputs"]
features, decision, result = solved["features"], solved["decision"], solved["result"]

# ------------------------------------------------------------ 01 analysis
st.markdown(ui.section(1, "Input analysis"), unsafe_allow_html=True)
pairs = [(k.replace("_", " "), "—" if v is None else (f"{v:,}" if isinstance(v, int) and not isinstance(v, bool)
                                                       else show(v)))
         for k, v in features.items() if k not in ("problem", "note")]
st.markdown(ui.chips(pairs), unsafe_allow_html=True)
if features.get("note"):
    st.markdown(f'<div class="am-note">Note · {ui.e(features["note"])}</div>', unsafe_allow_html=True)

# ------------------------------------------------------------ 02 decision
st.markdown(ui.section(2, "Decision"), unsafe_allow_html=True)
st.markdown(ui.decision_card(decision["label"], decision["reason"], decision["rule"].replace("_", " ")),
            unsafe_allow_html=True)
labels = [label(k) for k in decision["alternatives"]]
html = '<div class="am-label">Alternatives measured on the same input</div>' + ui.tags(labels, decision["label"])
if decision["skipped"]:
    html += '<div class="am-label">Not run on this input</div>' + "".join(
        f'<div class="am-skip">— {ui.e(label(k))}: {ui.e(why)}</div>' for k, why in decision["skipped"].items())
if len(labels) == 1:
    html += ('<div class="am-note">Only one algorithm in the library solves this exact problem, '
             'so there is nothing to compare it with.</div>')
st.markdown(html, unsafe_allow_html=True)

# ------------------------------------------------------------ 03 result
st.markdown(ui.section(3, "Result"), unsafe_allow_html=True)
st.markdown(ui.stats([
    ("Time · median", f"{result['execution_time'] * 1000:.3f} ms", f"{state['repeats']} runs after 1 warm-up"),
    ("Comparisons", f"{result['comparisons']:,}", "counted inside the algorithm"),
    ("Operations", f"{result['operations']:,}" if result["operations"] is not None else "—",
     "data moves / writes" if result["operations"] is not None else "not counted by this module"),
    ("Complexity", result["complexity"].split(";")[0], "theoretical"),
]), unsafe_allow_html=True)
r = result["result"]
out = preview(r, 60) if isinstance(r, list) else ", ".join(f"{k} = {v}" for k, v in show(r).items())
st.markdown(f'<span class="am-ok{" bad" if result["verified"] is False else ""}">'
            f'{VERIFY_TEXT[result["verified"]]} · {ui.e(result["verify_message"])}</span>'
            f'<div class="am-out">{ui.e(out)}</div>', unsafe_allow_html=True)
if result["counters"]:
    extra = " · ".join(f"{k.replace('_', ' ')} = {v:,}" if isinstance(v, int) else f"{k.replace('_', ' ')} = {v:.6f}"
                       for k, v in result["counters"].items())
    st.markdown(f'<div class="am-note">{ui.e(extra)}</div>', unsafe_allow_html=True)

# ------------------------------------------------------------ 04 comparison
st.markdown(ui.section(4, "Comparison of the alternatives"), unsafe_allow_html=True)
rows, chart_rows, chosen_index = [], [], None
queries = run_inputs.get("queries", 1)
for i, res in enumerate(compared):
    chosen = res["key"] == decision["chosen"]
    chosen_index = i if chosen else chosen_index
    row = {"algorithm": res["algorithm"],
           "time (ms)": f"{res['execution_time'] * 1000:,.4f}",
           "comparisons": f"{res['comparisons']:,}",
           "operations": "—" if res["operations"] is None else f"{res['operations']:,}"}
    if state["problem"] == "searching" and queries > 1:
        row[f"est. for {queries} searches"] = f"{runner.searching_projection(res, queries):,}"
    for c in ("calls", "recursive_calls", "nodes", "table_cells", "subsets_evaluated", "cache_hits", "sort_comparisons"):
        if any(c in x["counters"] for x in compared):
            v = res["counters"].get(c)
            row[c.replace("_", " ")] = "—" if v is None else f"{v:,}"
    row["verified"] = VERIFY_TEXT[res["verified"]].split()[0]
    rows.append(row)
    chart_rows.append({"algorithm": res["algorithm"], "time_ms": res["execution_time"] * 1000,
                       "comparisons": res["comparisons"], "chosen": chosen})
numeric = {h for h in rows[0] if h not in ("algorithm", "verified")}
st.markdown(ui.table(rows, chosen_index, numeric), unsafe_allow_html=True)
st.markdown(f'<div class="am-caption">Pink row = chosen by the Decision Engine. Every algorithm got the same input; '
            f'time = median of {state["repeats"]} runs after 1 warm-up. Times depend on the machine, '
            f'comparisons do not.</div>', unsafe_allow_html=True)
if len(rows) > 1:
    cdf = pd.DataFrame(chart_rows)
    g1, g2 = st.columns(2)
    g1.altair_chart(bar_chart(cdf, "time_ms", "time (ms)"), width="stretch")
    g2.altair_chart(bar_chart(cdf, "comparisons", "comparisons"), width="stretch")

# ------------------------------------------------------------ 05 scaling
st.markdown(ui.section(5, "Growth with input size"), unsafe_allow_html=True)
c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
sizes_text = c1.text_input("Sizes n", ", ".join(map(str, SCALING_SIZES[state["problem"]])))
if c2.button("Run experiment", width="stretch"):
    try:
        sizes = [int(x) for x in parse_list(sizes_text)]
        extra = {"kind": features["kind"]} if state["problem"] == "knapsack" else {}
        with st.spinner("Measuring every size ..."):
            st.session_state["scaling"] = runner.scaling(state["problem"], decision["alternatives"], sizes,
                                                         repeats=3, **extra)
    except (ValueError, TypeError) as exc:
        st.error(str(exc))
rows_s = st.session_state.get("scaling")
if rows_s:
    df = pd.DataFrame(rows_s)
    chosen_name = next((x["algorithm"] for x in compared if x["key"] == decision["chosen"]), None)
    s1, s2 = st.columns(2)
    s1.altair_chart(line_chart(df, "time_ms", "time (ms)", chosen_name), width="stretch")
    s2.altair_chart(line_chart(df, "comparisons", "comparisons", chosen_name), width="stretch")
    with st.expander("Raw scaling data"):
        st.dataframe(df, width="stretch", hide_index=True)
        st.download_button("Download CSV", df.to_csv(index=False), f"algorithmmind_{state['problem']}_scaling.csv")
    st.markdown('<div class="am-caption">Random inputs of each size, same seed. Slow algorithms are left out '
                'automatically above their size limit.</div>', unsafe_allow_html=True)
else:
    st.markdown('<div class="am-caption">Runs every alternative at each size and plots how time and comparisons '
                'grow. This is the experimental side of the Big-O below.</div>', unsafe_allow_html=True)

# ------------------------------------------------------------ 06 theory
st.markdown(ui.section(6, "Theoretical complexity"), unsafe_allow_html=True)
for res in compared:
    t = get_theory(res["algorithm"])
    is_chosen = res["key"] == decision["chosen"]
    with st.expander(("✦  " if is_chosen else "") + res["algorithm"], expanded=is_chosen):
        body = f"<b>Complexity</b> · {ui.e(res['complexity'])}"
        if t:
            body += (f"<br><br><b>Recurrence</b> · <code>{ui.e(t['recurrence'])}</code>"
                     f"<br><br><b>Solution</b> · {ui.e(t['solution'])}"
                     f"<br><br><b>Method</b> · {ui.e(t['method'])}"
                     f"<br><br><b>Proof</b> · {ui.e(t['proof'])}")
        st.markdown(f'<div class="am-theory">{body}</div>', unsafe_allow_html=True)
