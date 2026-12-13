"""Run the whole analysis: health checks -> effects -> robustness -> planning numbers -> reports.

    python run_pipeline.py
"""
import json

import numpy as np
import pandas as pd

from src import config, data, plots, stats

NAMES = {"retention_1": "1-day retention", "retention_7": "7-day retention"}


def main():
    config.REPORTS.mkdir(exist_ok=True)
    df = data.load()
    control, treatment = data.groups(df)
    results = {"players": int(len(df))}

    # 1. Health checks before looking at any outcome
    results["sample_ratio_check"] = stats.sample_ratio_check(len(control), len(treatment))
    results["data_checks"] = {
        "duplicate_players": int(df["player_id"].duplicated().sum()),
        "missing_values": int(df.isna().sum().sum()),
        "players_with_zero_rounds": int((df["rounds"] == 0).sum()),
        "largest_rounds_values": sorted(df["rounds"].tolist())[-3:],
        "retained_day7_but_zero_rounds": int(((df["rounds"] == 0) & (df["retention_7"] == 1)).sum()),
    }

    # 2. The effect on each metric
    metrics_all = [config.PRIMARY_METRIC] + config.SECONDARY_METRICS
    effects = {m: stats.compare_rates(control[m], treatment[m]) for m in metrics_all}
    adjusted = stats.holm_adjust({m: effects[m]["p_value"] for m in metrics_all})
    for m in metrics_all:
        effects[m]["p_value_holm_adjusted"] = adjusted[m]
        effects[m]["significant_after_adjustment"] = bool(adjusted[m] < config.ALPHA)
    results["effects"] = effects
    plots.retention_bars({NAMES[m]: effects[m] for m in ["retention_1", "retention_7"]}, "01_retention_by_group.png")
    plots.effect_intervals({NAMES[m]: effects[m] for m in ["retention_1", "retention_7"]}, "02_effect_intervals.png")

    # Worst case for the split problem: suppose the control group is "missing" players, and every one
    # of them would NOT have come back. Does gate 30 still come out ahead on the primary metric?
    missing = len(treatment) - len(control)
    padded_control = np.concatenate([control[config.PRIMARY_METRIC].to_numpy(), np.zeros(max(missing, 0), dtype=int)])
    worst = stats.compare_rates(padded_control, treatment[config.PRIMARY_METRIC])
    results["sample_ratio_worst_case"] = {"players_added_to_control_as_not_retained": int(max(missing, 0)), **worst}

    # 3. The primary metric, checked two other ways
    primary = config.PRIMARY_METRIC
    results["permutation_test"] = stats.permutation_test(control[primary], treatment[primary])
    results["bayesian"] = {m: stats.probability_treatment_is_worse(control[m], treatment[m]) for m in metrics_all}

    rng = np.random.default_rng(config.SEED)
    c, t = control[primary].to_numpy(), treatment[primary].to_numpy()
    successes, total = int(c.sum() + t.sum()), len(c) + len(t)
    in_t = rng.hypergeometric(successes, total - successes, len(t), size=config.PERMUTATIONS)
    plots.permutation(in_t / len(t) - (successes - in_t) / len(c), effects[primary]["difference"], "03_permutation_test.png")
    draws = rng.beta(1 + t.sum(), 1 + len(t) - t.sum(), config.POSTERIOR_DRAWS) - rng.beta(1 + c.sum(), 1 + len(c) - c.sum(), config.POSTERIOR_DRAWS)
    plots.posterior(draws, "04_posterior.png")

    # 4. What could this experiment detect?
    results["planning"] = {
        m: {
            "minimum_detectable_effect": stats.minimum_detectable_effect(effects[m]["rate_control"], len(control), len(treatment)),
            "players_per_group_to_detect_observed_difference": stats.players_needed_per_group(effects[m]["rate_control"], effects[m]["difference"]),
        }
        for m in metrics_all
    }

    # 5. Engagement: rounds played, with and without the one extreme player
    plots.rounds_distribution(control["rounds"], treatment["rounds"], "05_rounds_distribution.png")
    cap = df["rounds"].quantile(0.999)
    results["rounds"] = {
        "median_control": float(control["rounds"].median()), "median_treatment": float(treatment["rounds"].median()),
        "all_players": stats.bootstrap_mean_difference(control["rounds"], treatment["rounds"]),
        "without_the_extreme_player": stats.bootstrap_mean_difference(control.loc[control["rounds"] < 10000, "rounds"], treatment.loc[treatment["rounds"] < 10000, "rounds"]),
        "rank_test_p_value": stats.rank_test(control["rounds"], treatment["rounds"]),
        "share_playing_30_or_more_control": float((control["rounds"] >= 30).mean()), "share_playing_30_or_more_treatment": float((treatment["rounds"] >= 30).mean()),
        "share_playing_40_or_more_control": float((control["rounds"] >= 40).mean()), "share_playing_40_or_more_treatment": float((treatment["rounds"] >= 40).mean()),
    }
    # 6. A check on the groups themselves. Before about 30 rounds, no player can have reached either gate,
    #    so both groups had exactly the same game. Any gap in early play cannot be caused by the gate.
    rounds_grid = np.arange(0, 101)
    survival = pd.DataFrame({"rounds": rounds_grid, config.CONTROL: [(control["rounds"] >= r).mean() for r in rounds_grid], config.TREATMENT: [(treatment["rounds"] >= r).mean() for r in rounds_grid]})
    survival["difference"] = survival[config.TREATMENT] - survival[config.CONTROL]
    survival.round(5).to_csv(config.REPORTS / "share_reaching_each_round.csv", index=False)
    plots.early_play_gap(survival[survival["rounds"] >= 1], "06_gap_in_early_play.png")
    results["before_the_gate"] = {
        f"played_at_least_{r}_rounds": stats.compare_rates((control["rounds"] >= r).astype(int), (treatment["rounds"] >= r).astype(int)) for r in (10, 20, 25)
    }
    # And after it: of players who got to 30 rounds, how many went on to 40?
    results["rounds"]["of_those_reaching_30_share_reaching_40"] = stats.compare_rates((control.loc[control["rounds"] >= 30, "rounds"] >= 40).astype(int), (treatment.loc[treatment["rounds"] >= 30, "rounds"] >= 40).astype(int))

    # 7. The effect again, comparing players with the same amount of early play
    adjusted_effects = {}
    for m in metrics_all:
        out = stats.stratified_difference(df, m)
        out.pop("by_band").assign(metric=NAMES[m]).round(5).to_csv(config.REPORTS / f"by_early_play_{m}.csv", index=False)
        adjusted_effects[m] = out
    results["effects_adjusted_for_early_play"] = adjusted_effects
    plots.raw_and_adjusted({NAMES[m]: (effects[m], adjusted_effects[m]) for m in ["retention_1", "retention_7"]}, "07_raw_and_adjusted.png")

    # 8. In business terms
    results["per_100k_installs"] = {
        name: {"change_in_day7_retained_players": round(e["difference"] * 100_000), "ci_low": round(e["ci_low"] * 100_000), "ci_high": round(e["ci_high"] * 100_000)}
        for name, e in [("raw", effects[primary]), ("adjusted_for_early_play", adjusted_effects[primary])]
    }

    summary = pd.DataFrame([{
        "metric": NAMES[m], "gate_30": effects[m]["rate_control"], "gate_40": effects[m]["rate_treatment"], "difference": effects[m]["difference"],
        "ci_low": effects[m]["ci_low"], "ci_high": effects[m]["ci_high"], "p_value": effects[m]["p_value"], "p_value_holm": effects[m]["p_value_holm_adjusted"],
        "probability_gate_40_worse": results["bayesian"][m]["probability_treatment_worse"],
        "adjusted_difference": adjusted_effects[m]["difference"], "adjusted_ci_low": adjusted_effects[m]["ci_low"], "adjusted_ci_high": adjusted_effects[m]["ci_high"], "adjusted_p_value": adjusted_effects[m]["p_value"],
    } for m in metrics_all])
    summary.round(5).to_csv(config.REPORTS / "summary.csv", index=False)

    with open(config.REPORTS / "metrics.json", "w") as fh:
        json.dump(results, fh, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
