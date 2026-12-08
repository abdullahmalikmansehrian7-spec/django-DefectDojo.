#!/usr/bin/env python3
"""Draw the Ishikawa (fishbone) diagrams for the two root-cause analyses."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

DIAGRAMS = {
    "docs/sqe/img/fishbone_def04.png": ("DEF-04: active duplicate\nafter reopen", {
        "Requirements": ["no state model in docs", "BR2 not stated for UI actions"],
        "Design": ["rule copied in 5 places", "no model-level invariant"],
        "Code": ["reopen sets active=True only", "view bypasses serializer/form"],
        "Testing": ["no cross-path invariant test", "status actions untested"],
        "People/process": ["review focused on API path", "UI actions seen as trivial"],
        "Data/DB": ["no DB check constraint", "flags stored independently"],
    }),
    "docs/sqe/img/fishbone_def05.png": ("DEF-05: orphan / duplicate\nclosing note", {
        "Requirements": ["atomicity not specified", "retry behaviour not specified"],
        "Design": ["no transaction per action", "JIRA call before DB save"],
        "Code": ["note created before save", "no 'already closed' check"],
        "Testing": ["integrations always mocked OK", "no failure injection"],
        "People/process": ["no 'after commit' checklist", "shared helper, many callers"],
        "Environment": ["ATOMIC_REQUESTS=False", "external JIRA can time out"],
    }),
}


def draw(path, effect, causes):
    fig, ax = plt.subplots(figsize=(13, 5.6), dpi=150)
    ax.set_xlim(0, 15.5)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.annotate("", xy=(12.6, 3), xytext=(0.4, 3), arrowprops=dict(arrowstyle="-|>", lw=2.5, color="#333"))
    ax.text(14.1, 3, effect, ha="center", va="center", fontsize=11, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.5", fc="#f8d7da", ec="#a33"))
    cats = list(causes.items())
    xs = [3.6, 7.6, 11.6]
    for i, (cat, items) in enumerate(cats):
        top = i % 2 == 0
        x = xs[i // 2]
        y_end = 5.4 if top else 0.6
        ax.plot([x - 1.0, x + 0.4], [y_end, 3], color="#555", lw=1.6)
        ax.text(x - 1.05, y_end + (0.15 if top else -0.15), cat, ha="center", va="bottom" if top else "top",
                fontsize=10, fontweight="bold", color="#1f4e79")
        for j, item in enumerate(items):
            frac = 0.3 + 0.35 * j
            yy = y_end + (3 - y_end) * frac
            xx = (x - 1.0) + 1.4 * frac
            ax.plot([xx - 0.6, xx], [yy, yy], color="#999", lw=1)
            ax.text(xx - 0.65, yy, item, ha="right", va="center", fontsize=8,
                    bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
    fig.tight_layout()
    fig.savefig(path)
    print("wrote", path)


for p, (effect, causes) in DIAGRAMS.items():
    draw(p, effect, causes)
