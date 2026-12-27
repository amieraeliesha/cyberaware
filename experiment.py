"""Tests the checker against the familiar 8-character rule.

Run `python experiment.py`. It prints the table for the report, and saves
chart.png if matplotlib is installed. The same passwords are made every time.
"""
import random
import string

import checker

SIZE = 200


def make_groups():
    pick = random.Random(662)
    leaked = checker.read("test_leaked.txt")
    words = [w for w in leaked if w.isalpha() and w.islower() and len(w) >= 6]
    endings = ["1!", "123!", "@123", "2024!", "@99", "#1"]
    phrase = checker.read("phrase_words.txt")
    letters = string.ascii_letters + string.digits + string.punctuation
    return {
        "Real leaked passwords": leaked,
        "Leaked word + capital, number, symbol":
            [w.capitalize() + pick.choice(endings) for w in pick.sample(words, SIZE)],
        "Five random words":
            [" ".join(pick.choices(phrase, k=5)) for _ in range(SIZE)],
        "16 random characters":
            ["".join(pick.choices(letters, k=16)) for _ in range(SIZE)],
    }


def run():
    """For each group: how many there are, the share passing the rule, and the levels."""
    rows = []
    for name, passwords in make_groups().items():
        levels = [checker.check(p)["level"] for p in passwords]
        rows.append({
            "group": name, "n": len(passwords),
            "rule": 100 * sum(map(checker.old_rule, passwords)) / len(passwords),
            "levels": [100 * levels.count(i) / len(levels) for i in range(5)]})
    return rows


def save_chart(rows, path="chart.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = [r["group"].replace(" + ", " +\n") for r in rows]
    good = [sum(r["levels"][3:]) for r in rows]
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    for shift, values, label, colour in (
            (-0.2, [r["rule"] for r in rows], "Passes the 8-character rule", "#FFD02E"),
            (0.2, good, "Rated Good or Strong by the checker", "#1F3FD6")):
        bars = ax.barh([i + shift for i in range(len(rows))], values, 0.38,
                       label=label, color=colour)
        ax.bar_label(bars, fmt="%.0f%%", padding=4)
    ax.set_yticks(range(len(rows)), names)
    ax.invert_yaxis()
    ax.set_xlim(0, 112)
    ax.set_xlabel("Share of passwords accepted (%)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.15), ncol=2, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=200, bbox_inches="tight")


if __name__ == "__main__":
    results = run()
    names = [name for _, name in checker.LEVELS]
    print(f"{'Group':<40}{'n':>6}{'Rule %':>8}" + "".join(f"{n:>11}" for n in names))
    for r in results:
        print(f"{r['group']:<40}{r['n']:>6}{r['rule']:>8.1f}"
              + "".join(f"{v:>11.1f}" for v in r["levels"]))
    try:
        save_chart(results)
        print("\nSaved chart.png")
    except ImportError:
        print("\nFor a chart, run: pip install matplotlib")
