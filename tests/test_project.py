"""Checks on the statistics, mostly against numbers worked out by hand or known answers."""
import numpy as np
import pandas as pd
import pytest

from src import config, data, stats


def test_clean_renames_and_checks_groups():
    raw = pd.DataFrame({"userid": [1, 2], "version": ["gate_30", "gate_40"], "sum_gamerounds": [3, 50], "retention_1": [False, True], "retention_7": [False, True]})
    df = data.clean(raw)
    assert list(df.columns) == ["player_id", "group", "rounds", "retention_1", "retention_7"]
    assert df["retention_7"].tolist() == [0, 1]
    control, treatment = data.groups(df)
    assert len(control) == 1 and control["group"].iloc[0] == config.CONTROL


def test_sample_ratio_check_passes_an_even_split_and_flags_a_lopsided_one():
    assert not stats.sample_ratio_check(50_000, 50_100)["mismatch"]
    assert stats.sample_ratio_check(50_000, 52_000)["mismatch"]
    assert stats.sample_ratio_check(100, 100)["p_value"] == pytest.approx(1.0)


def test_compare_rates_against_a_hand_calculation():
    control = np.array([1] * 200 + [0] * 800)      # 20%
    treatment = np.array([1] * 250 + [0] * 750)    # 25%
    r = stats.compare_rates(control, treatment)
    assert r["difference"] == pytest.approx(0.05)
    assert r["relative_change"] == pytest.approx(0.25)
    pooled_se = np.sqrt(0.225 * 0.775 * (2 / 1000))
    assert r["z"] == pytest.approx(0.05 / pooled_se)
    se = np.sqrt(0.2 * 0.8 / 1000 + 0.25 * 0.75 / 1000)
    assert r["ci_low"] == pytest.approx(0.05 - 1.959964 * se, abs=1e-6)
    assert r["p_value"] < 0.01


def test_no_difference_gives_a_large_p_value():
    same = np.array([1] * 300 + [0] * 700)
    r = stats.compare_rates(same, same)
    assert r["difference"] == 0 and r["p_value"] == pytest.approx(1.0)
    assert stats.permutation_test(same, same, n=500)["p_value"] == 1.0


def test_permutation_and_bayes_agree_with_the_z_test_on_a_clear_effect():
    control = np.array([1] * 2000 + [0] * 8000)
    treatment = np.array([1] * 1700 + [0] * 8300)
    assert stats.permutation_test(control, treatment, n=2000)["p_value"] < 0.01
    bayes = stats.probability_treatment_is_worse(control, treatment, draws=20_000)
    assert bayes["probability_treatment_worse"] > 0.99
    assert bayes["credible_low"] < -0.03 < bayes["credible_high"]


def test_holm_adjustment():
    adjusted = stats.holm_adjust({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adjusted["a"] == pytest.approx(0.03)      # smallest p-value times 3
    assert adjusted["c"] == pytest.approx(0.06)      # next times 2
    assert adjusted["b"] == pytest.approx(0.06)      # never smaller than the one before
    assert stats.holm_adjust({"only": 0.2}) == {"only": 0.2}


def test_power_calculations_are_consistent():
    n = stats.players_needed_per_group(0.20, 0.01)
    assert 25_000 < n < 26_500                        # textbook answer is about 25,600
    # With that many players, the minimum detectable effect should be close to the 0.01 we planned for.
    assert stats.minimum_detectable_effect(0.20, n, n) == pytest.approx(0.01, rel=0.03)
    assert stats.players_needed_per_group(0.20, 0.005) > 3.5 * n      # half the effect needs about four times the players


def test_bootstrap_interval_covers_a_known_difference():
    rng = np.random.default_rng(0)
    control, treatment = rng.exponential(50, 4000), rng.exponential(50, 4000) + 10
    r = stats.bootstrap_mean_difference(control, treatment, n=1000)
    assert r["ci_low"] < r["difference"] < r["ci_high"]
    assert abs(r["difference"] - 10) < 4       # close to the true gap of 10
    assert r["ci_low"] > 0                     # and clearly above zero
    assert 3 < r["ci_high"] - r["ci_low"] < 6  # width close to theory: 2 x 1.96 x 50 x sqrt(2/4000) = 4.4


def test_stratified_difference_removes_an_imbalance_between_groups():
    # No true effect. But the treatment group has fewer engaged players, so its raw retention is lower.
    rng = np.random.default_rng(1)
    rows = []
    for group, share_engaged in [(config.CONTROL, 0.50), (config.TREATMENT, 0.40)]:
        engaged = rng.uniform(size=20_000) < share_engaged
        rows.append(pd.DataFrame({"group": group, "rounds": np.where(engaged, 30, 2), "retention_7": (rng.uniform(size=20_000) < np.where(engaged, 0.40, 0.02)).astype(int)}))
    df = pd.concat(rows, ignore_index=True)
    control, treatment = data.groups(df)
    raw = stats.compare_rates(control["retention_7"], treatment["retention_7"])
    adjusted = stats.stratified_difference(df, "retention_7")
    assert raw["difference"] < -0.02 and raw["p_value"] < 0.001      # looks like a strong negative effect
    assert abs(adjusted["difference"]) < 0.01                        # and it is gone once like is compared with like
    assert adjusted["ci_low"] < 0 < adjusted["ci_high"]
