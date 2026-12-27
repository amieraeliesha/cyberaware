"""Scoring, storage and statistics for CyberAware.

Run `python analysis.py` after collecting data. It prints the tables for the
report, and saves chart.png if matplotlib is installed.
"""
import csv
import math
import os
import statistics as st

from questions import TOPICS

RESULTS_FILE = "results.csv"
PER_TOPIC = 3
TOTAL = PER_TOPIC * len(TOPICS)
FIELDS = (["participant", "first_form"]
          + [f"pre: {t}" for t in TOPICS]
          + [f"post: {t}" for t in TOPICS])


def score(form, answers):
    """Count the correct answers in each topic."""
    marks = dict.fromkeys(TOPICS, 0)
    for (topic, _, correct, _), answer in zip(form, answers):
        marks[topic] += answer == correct
    return marks


def load(path=RESULTS_FILE):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for field in FIELDS[2:]:
            row[field] = int(row[field])
    return rows


def save(first_form, pre, post, path=RESULTS_FILE):
    """Add one anonymous participant and return their number."""
    number = len(load(path)) + 1
    is_new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(FIELDS)
        writer.writerow([f"P{number:02d}", first_form]
                        + [pre[t] for t in TOPICS]
                        + [post[t] for t in TOPICS])
    return f"P{number:02d}"


def t_test_p(t, df):
    """Two-sided p-value: the area in both tails of the t distribution.

    The substitution x = sqrt(df) * tan(a) turns the infinite tail into a
    finite range, which Simpson's rule then adds up.
    """
    steps = 2000
    start = math.atan(abs(t) / math.sqrt(df))
    h = (math.pi / 2 - start) / steps
    area = 0.0
    for i in range(steps + 1):
        weight = 1 if i in (0, steps) else (4 if i % 2 else 2)
        area += weight * max(math.cos(start + i * h), 0.0) ** (df - 1)
    area *= h / 3
    constant = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2))
    return min(1.0, 2 * constant / math.sqrt(math.pi) * area)


def summarise(rows):
    """Return the figures needed for Result and Analysis."""
    pre = [sum(r[f"pre: {t}"] for t in TOPICS) for r in rows]
    post = [sum(r[f"post: {t}"] for t in TOPICS) for r in rows]
    gains = [b - a for a, b in zip(pre, post)]
    n = len(rows)
    out = {
        "n": n,
        "pre_mean": st.mean(pre), "post_mean": st.mean(post),
        "gain_mean": st.mean(gains),
        "improved": sum(g > 0 for g in gains),
        "same": sum(g == 0 for g in gains),
        "worse": sum(g < 0 for g in gains),
        "topics": {t: (100 * st.mean(r[f"pre: {t}"] for r in rows) / PER_TOPIC,
                       100 * st.mean(r[f"post: {t}"] for r in rows) / PER_TOPIC)
                   for t in TOPICS},
    }
    if n > 1:
        out["pre_sd"], out["post_sd"] = st.stdev(pre), st.stdev(post)
        spread = st.stdev(gains)
        if spread > 0:
            out["t"] = out["gain_mean"] / (spread / math.sqrt(n))
            out["p"] = t_test_p(out["t"], n - 1)
            out["d"] = out["gain_mean"] / spread
    return out


def report_text(s):
    lines = [f"Participants: {s['n']}",
             f"Pre-test mean:  {s['pre_mean']:.2f} / {TOTAL}",
             f"Post-test mean: {s['post_mean']:.2f} / {TOTAL}",
             f"Mean gain:      {s['gain_mean']:+.2f} marks",
             f"Improved {s['improved']}, same {s['same']}, worse {s['worse']}"]
    if "pre_sd" in s:
        lines.append(f"SD: pre {s['pre_sd']:.2f}, post {s['post_sd']:.2f}")
    if "t" in s:
        p = "< 0.001" if s["p"] < 0.001 else f"= {s['p']:.3f}"
        lines.append(f"Paired t-test: t({s['n'] - 1}) = {s['t']:.2f}, p {p}")
        lines.append(f"Effect size (Cohen's dz): {s['d']:.2f}")
    else:
        lines.append("t-test: needs two or more people with different gains")
    lines += ["", f"{'Topic':<22}{'Pre %':>8}{'Post %':>8}{'Change':>8}"]
    for topic, (a, b) in s["topics"].items():
        lines.append(f"{topic:<22}{a:>8.1f}{b:>8.1f}{b - a:>+8.1f}")
    return "\n".join(lines)


def save_chart(s, path="chart.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    x = range(len(TOPICS))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for shift, i, label, colour in ((-0.2, 0, "Pre-test", "#9AA8B5"),
                                    (0.2, 1, "Post-test", "#0B5C6B")):
        bars = ax.bar([v + shift for v in x],
                      [s["topics"][t][i] for t in TOPICS], 0.38,
                      label=label, color=colour)
        ax.bar_label(bars, fmt="%.0f")
    ax.set_xticks(list(x), TOPICS)
    ax.set_ylim(0, 110)
    ax.set_ylabel("Correct answers (%)")
    ax.set_title(f"Score by topic before and after the lesson (n = {s['n']})")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=200, bbox_inches="tight")


if __name__ == "__main__":
    data = load()
    if not data:
        print("No results yet. Run app.py with some participants first.")
    else:
        summary = summarise(data)
        print(report_text(summary))
        try:
            save_chart(summary)
            print("\nSaved chart.png")
        except ImportError:
            print("\nFor a chart, run: pip install matplotlib")
