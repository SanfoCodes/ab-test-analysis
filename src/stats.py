"""The statistics, written out in full so each step can be read and checked by hand."""
import numpy as np
from scipy import stats

from . import config


# ---------- Is the experiment healthy? ----------

def sample_ratio_check(n_control: int, n_treatment: int, expected_share_control: float = 0.5) -> dict:
    """Sample ratio mismatch: is the split between groups what the design intended?

    A chi-square test of the observed group sizes against the planned split.
    A very small p-value means players were not assigned the way the design says,
    which can bias everything that follows.
    """
    total = n_control + n_treatment
    expected = [total * expected_share_control, total * (1 - expected_share_control)]
    chi2, p = stats.chisquare([n_control, n_treatment], f_exp=expected)
    return {
        "control": int(n_control), "treatment": int(n_treatment),
        "share_control": round(n_control / total, 5),
        "chi_square": round(float(chi2), 3), "p_value": float(p),
        "mismatch": bool(p < config.SRM_ALPHA),
    }


# ---------- Rates (retention) ----------

def compare_rates(control, treatment, alpha: float = config.ALPHA) -> dict:
    """Difference between two rates, with a confidence interval and a two-sided z-test."""
    control, treatment = np.asarray(control), np.asarray(treatment)
    n_c, n_t = len(control), len(treatment)
    p_c, p_t = control.mean(), treatment.mean()
    diff = p_t - p_c

    # Confidence interval: uses each group's own rate.
    se = np.sqrt(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t)
    z_crit = stats.norm.ppf(1 - alpha / 2)

    # Test: assumes no difference, so uses the pooled rate.
    pooled = (control.sum() + treatment.sum()) / (n_c + n_t)
    se_pooled = np.sqrt(pooled * (1 - pooled) * (1 / n_c + 1 / n_t))
    z = diff / se_pooled
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))

    return {
        "rate_control": float(p_c), "rate_treatment": float(p_t),
        "difference": float(diff), "relative_change": float(diff / p_c),
        "ci_low": float(diff - z_crit * se), "ci_high": float(diff + z_crit * se),
        "z": float(z), "p_value": float(p_value),
    }


def permutation_test(control, treatment, n: int = config.PERMUTATIONS, seed: int = config.SEED) -> dict:
    """The same question with no formula: if the group labels meant nothing, how often
    would shuffling them produce a gap at least as large as the one observed?"""
    rng = np.random.default_rng(seed)
    control, treatment = np.asarray(control), np.asarray(treatment)
    observed = treatment.mean() - control.mean()
    n_t, total, successes = len(treatment), len(control) + len(treatment), int(control.sum() + treatment.sum())
    # Shuffling labels on yes/no outcomes is the same as drawing how many "yes" land in the treatment group.
    in_treatment = rng.hypergeometric(successes, total - successes, n_t, size=n)
    diffs = in_treatment / n_t - (successes - in_treatment) / (total - n_t)
    return {"observed_difference": float(observed), "p_value": float((np.abs(diffs) >= abs(observed) - 1e-12).mean()), "shuffles": n}


def probability_treatment_is_worse(control, treatment, draws: int = config.POSTERIOR_DRAWS, seed: int = config.SEED) -> dict:
    """A Bayesian reading: given the data, how likely is it that the treatment's true rate is lower?

    Each rate gets a Beta posterior starting from a flat prior (every rate equally likely beforehand).
    """
    rng = np.random.default_rng(seed)
    control, treatment = np.asarray(control), np.asarray(treatment)
    post_c = rng.beta(1 + control.sum(), 1 + len(control) - control.sum(), draws)
    post_t = rng.beta(1 + treatment.sum(), 1 + len(treatment) - treatment.sum(), draws)
    diff = post_t - post_c
    return {
        "probability_treatment_worse": float((diff < 0).mean()),
        "expected_difference": float(diff.mean()),
        "credible_low": float(np.percentile(diff, 2.5)), "credible_high": float(np.percentile(diff, 97.5)),
    }


def holm_adjust(p_values: dict) -> dict:
    """Holm's correction for testing several metrics: the more tests, the stricter each one is judged."""
    ordered = sorted(p_values.items(), key=lambda item: item[1])
    adjusted, running = {}, 0.0
    for rank, (name, p) in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - rank) * p))
        adjusted[name] = running
    return adjusted


# ---------- Planning: what could this experiment detect? ----------

def minimum_detectable_effect(base_rate: float, n_control: int, n_treatment: int, alpha: float = config.ALPHA, power: float = config.POWER) -> float:
    """The smallest true difference this experiment would catch with the chosen power."""
    z_alpha, z_power = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
    se = np.sqrt(base_rate * (1 - base_rate) * (1 / n_control + 1 / n_treatment))
    return float((z_alpha + z_power) * se)


def players_needed_per_group(base_rate: float, difference: float, alpha: float = config.ALPHA, power: float = config.POWER) -> int:
    """How many players each group needs to detect a given difference."""
    z_alpha, z_power = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
    other = base_rate + difference
    variance = base_rate * (1 - base_rate) + other * (1 - other)
    return int(np.ceil((z_alpha + z_power) ** 2 * variance / difference**2))


# ---------- A skewed measure (rounds played) ----------

def bootstrap_mean_difference(control, treatment, n: int = config.BOOTSTRAP_SAMPLES, seed: int = config.SEED) -> dict:
    """Difference in means with a bootstrap confidence interval.

    Rounds played is far too skewed for a formula that assumes a bell curve, so the interval
    comes from resampling the players many times and seeing how much the answer moves.
    """
    rng = np.random.default_rng(seed)
    control, treatment = np.asarray(control, dtype=float), np.asarray(treatment, dtype=float)
    diffs = np.empty(n)
    for i in range(n):
        diffs[i] = rng.choice(treatment, len(treatment)).mean() - rng.choice(control, len(control)).mean()
    return {
        "mean_control": float(control.mean()), "mean_treatment": float(treatment.mean()),
        "difference": float(treatment.mean() - control.mean()),
        "ci_low": float(np.percentile(diffs, 2.5)), "ci_high": float(np.percentile(diffs, 97.5)),
    }


def rank_test(control, treatment) -> float:
    """Mann-Whitney U test: compares the two groups by rank, so one extreme player cannot decide it."""
    return float(stats.mannwhitneyu(control, treatment, alternative="two-sided").pvalue)


# ---------- Adjusting for a difference between the groups that existed before the change ----------

EARLY_PLAY_BINS = [-1, 0, 4, 9, 14, 19, 24, 10**9]
EARLY_PLAY_LABELS = ["0", "1-4", "5-9", "10-14", "15-19", "20-24", "25 or more"]


def stratified_difference(df, metric: str, alpha: float = config.ALPHA) -> dict:
    """Compare the groups within bands of early play, then average the gaps.

    Early play (up to 25 rounds) happens before any player can reach a gate, so the change
    being tested cannot affect it. If one group simply contains more engaged players, comparing
    like with like removes that from the result.
    """
    import pandas as pd

    band = pd.cut(df["rounds"], EARLY_PLAY_BINS, labels=EARLY_PLAY_LABELS)
    table = df.groupby([band, "group"], observed=True)[metric].agg(rate="mean", n="size").unstack()
    weight = table["n"].sum(axis=1) / len(df)
    gap = table["rate"][config.TREATMENT] - table["rate"][config.CONTROL]
    variance = (table["rate"] * (1 - table["rate"]) / table["n"]).sum(axis=1)
    difference = float((weight * gap).sum())
    se = float(np.sqrt((weight**2 * variance).sum()))
    z_crit = stats.norm.ppf(1 - alpha / 2)
    by_band = pd.DataFrame({
        "early_rounds": table.index.astype(str), "share_of_players": weight.to_numpy(),
        "rate_control": table["rate"][config.CONTROL].to_numpy(), "rate_treatment": table["rate"][config.TREATMENT].to_numpy(), "difference": gap.to_numpy(),
    })
    return {
        "difference": difference, "ci_low": difference - z_crit * se, "ci_high": difference + z_crit * se,
        "z": difference / se, "p_value": float(2 * (1 - stats.norm.cdf(abs(difference / se)))), "by_band": by_band,
    }
