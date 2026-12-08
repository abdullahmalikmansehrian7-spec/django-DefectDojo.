#!/usr/bin/env python3
"""Draw the 5x5 likelihood x impact matrix with the register's risk ids (docs/sqe/img/risk_matrix.png)."""
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RISKS = {  # id: (likelihood, impact)  - keep in sync with docs/sqe/04_risk_register.md
    "PR1": (4, 5), "PR2": (3, 5), "PR5": (3, 5), "PR4": (4, 3), "PR8": (3, 4), "PR10": (3, 4),
    "PR3": (2, 5), "PR7": (3, 3), "PR6": (2, 4), "PR9": (4, 2), "PJ2": (3, 5), "PJ1": (4, 3), "PJ3": (3, 3),
}


def colour(score):
    return "#e45756" if score >= 15 else "#f2b447" if score >= 8 else "#7fbf7b"


def main(out):
    cells = defaultdict(list)
    for rid, (lik, imp) in RISKS.items():
        cells[(lik, imp)].append(rid)
    fig, ax = plt.subplots(figsize=(7.5, 6.2), dpi=150)
    for lik in range(1, 6):
        for imp in range(1, 6):
            score = lik * imp
            ax.add_patch(plt.Rectangle((imp - 0.5, lik - 0.5), 1, 1, facecolor=colour(score),
                                       edgecolor="white", linewidth=2))
            ax.text(imp + 0.38, lik - 0.38, str(score), ha="right", va="bottom", fontsize=7, color="#333333")
            ids = cells.get((lik, imp), [])
            if ids:
                ax.text(imp, lik, "\n".join(ids), ha="center", va="center", fontsize=9, fontweight="bold")
    ax.set_xlim(0.5, 5.5)
    ax.set_ylim(0.5, 5.5)
    ax.set_xticks(range(1, 6), ["1 negligible", "2 minor", "3 moderate", "4 major", "5 severe"], fontsize=8)
    ax.set_yticks(range(1, 6), ["1 rare", "2 unlikely", "3 possible", "4 likely", "5 almost certain"], fontsize=8)
    ax.set_xlabel("Impact")
    ax.set_ylabel("Likelihood")
    ax.set_title("Risk register - likelihood x impact (High >= 15, Medium 8-14, Low <= 7)", fontsize=10)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(out)
    print(f"wrote {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "docs/sqe/img/risk_matrix.png")
