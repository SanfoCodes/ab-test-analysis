"""Charts for the report."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from . import config

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#9a9a9a"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update(
    {
        "figure.dpi": 150, "savefig.bbox": "tight", "font.size": 10,
        "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "axes.titlecolor": INK,
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.axisbelow": True,
        "grid.color": GRID, "grid.linewidth": 0.8, "xtick.color": MUTED, "ytick.color": MUTED, "legend.frameon": False,
    }
)


def _save(fig, name):
    config.FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(config.FIGURES / name)
    plt.close(fig)


def retention_bars(results, name):
    """results: {label: compare_rates output}."""
    fig, ax = plt.subplots(figsize=(7.0, 3.6))
    labels = list(results)
    x = np.arange(len(labels))
    control = [results[k]["rate_control"] * 100 for k in labels]
    treatment = [results[k]["rate_treatment"] * 100 for k in labels]
    for offset, values, colour, label in [(-0.2, control, GREY, "Gate at level 30 (current)"), (0.2, treatment, BLUE, "Gate at level 40 (tested)")]:
        bars = ax.bar(x + offset, values, width=0.38, color=colour, label=label)
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, value + 0.8, f"{value:.1f}%", ha="center", fontsize=9, color=INK)
    ax.set_xticks(x, labels)
    ax.set_title("Share of players who came back")
    ax.set_ylabel("Retention (%)")
    ax.set_ylim(0, max(control) * 1.25)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right")
    _save(fig, name)


def effect_intervals(results, name):
    """The estimated change for each metric with its 95% interval. An interval that crosses zero is inconclusive."""
    fig, ax = plt.subplots(figsize=(7.0, 2.6))
    labels = list(results)[::-1]
    for i, label in enumerate(labels):
        r = results[label]
        ax.plot([r["ci_low"] * 100, r["ci_high"] * 100], [i, i], color=BLUE, linewidth=3, solid_capstyle="round")
        ax.scatter([r["difference"] * 100], [i], color=INK, s=45, zorder=3)
        ax.text(r["ci_high"] * 100 + 0.04, i, f"{r['difference'] * 100:+.2f} pts", va="center", color=INK, fontsize=9)
    ax.axvline(0, color=MUTED, linewidth=1, linestyle="--")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_ylim(-0.6, len(labels) - 0.4)
    ax.set_xlim(None, 0.6)
    ax.set_title("Change from moving the gate to level 40, with 95% intervals")
    ax.set_xlabel("Change in retention (percentage points). Left of zero = worse")
    ax.grid(axis="y", visible=False)
    _save(fig, name)


def posterior(draw_diff, name):
    fig, ax = plt.subplots(figsize=(7.0, 3.3))
    ax.hist(draw_diff * 100, bins=80, color=BLUE)
    ax.axvline(0, color=INK, linewidth=1, linestyle="--")
    ax.set_title("Plausible values for the true change in 7-day retention")
    ax.set_xlabel("Change in 7-day retention (percentage points)")
    ax.set_yticks([])
    ax.grid(axis="y", visible=False)
    _save(fig, name)


def permutation(diffs, observed, name):
    fig, ax = plt.subplots(figsize=(7.0, 3.3))
    ax.hist(diffs * 100, bins=60, color=GREY)
    for value in (observed * 100, -observed * 100):
        ax.axvline(value, color=ORANGE, linewidth=2)
    ax.text(observed * 100, ax.get_ylim()[1] * 0.92, " observed gap", color=INK, ha="left", fontsize=9)
    ax.set_title("Gaps produced by chance alone, against the gap observed")
    ax.set_xlabel("Difference in 7-day retention when group labels are shuffled (percentage points)")
    ax.set_yticks([])
    ax.grid(axis="y", visible=False)
    _save(fig, name)


def rounds_distribution(control, treatment, name):
    fig, ax = plt.subplots(figsize=(7.0, 3.5))
    bins = np.arange(0, 205, 5)
    ax.hist(np.clip(control, 0, 200), bins=bins, color=GREY, alpha=0.9, label="Gate at level 30")
    ax.hist(np.clip(treatment, 0, 200), bins=bins, histtype="step", color=BLUE, linewidth=1.8, label="Gate at level 40")
    ax.set_title("Rounds played in the first 14 days")
    ax.set_xlabel("Rounds played (players over 200 shown at 200)")
    ax.set_ylabel("Number of players")
    ax.legend(loc="upper right")
    _save(fig, name)


def early_play_gap(table, name):
    """Gap between the groups in the share of players reaching each number of rounds."""
    fig, ax = plt.subplots(figsize=(7.0, 3.5))
    ax.axvspan(0, 30, color=GRID, alpha=0.6, lw=0)
    ax.plot(table["rounds"], table["difference"] * 100, color=BLUE, linewidth=2)
    ax.axhline(0, color=MUTED, linewidth=1, linestyle="--")
    ax.text(1.5, ax.get_ylim()[1] * 0.80, "No player has met a gate yet:\nboth groups have the same game", color=INK, fontsize=9, va="top")
    ax.set_title("Gap between the groups in how far players get")
    ax.set_xlabel("Played at least this many rounds")
    ax.set_ylabel("Gate 40 minus gate 30 (percentage points)")
    _save(fig, name)


def raw_and_adjusted(results, name):
    """results: {label: (raw, adjusted)}. Shows how the estimate moves once early play is accounted for."""
    fig, ax = plt.subplots(figsize=(7.0, 3.2))
    labels = list(results)[::-1]
    for i, label in enumerate(labels):
        for offset, r, colour in [(0.16, results[label][0], GREY), (-0.16, results[label][1], BLUE)]:
            ax.plot([r["ci_low"] * 100, r["ci_high"] * 100], [i + offset, i + offset], color=colour, linewidth=3, solid_capstyle="round")
            ax.scatter([r["difference"] * 100], [i + offset], color=INK, s=40, zorder=3)
            ax.text(r["ci_high"] * 100 + 0.04, i + offset, f"{r['difference'] * 100:+.2f} pts", va="center", color=INK, fontsize=9)
    ax.plot([], [], color=GREY, linewidth=3, label="As measured")
    ax.plot([], [], color=BLUE, linewidth=3, label="Comparing players with the same early play")
    ax.axvline(0, color=MUTED, linewidth=1, linestyle="--")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_ylim(-0.6, len(labels) + 0.15)
    ax.set_xlim(None, 1.0)
    ax.set_title("The estimated change, before and after accounting for early play")
    ax.set_xlabel("Change in retention from moving the gate to level 40 (percentage points)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper left", fontsize=8.5, ncol=2)
    _save(fig, name)
