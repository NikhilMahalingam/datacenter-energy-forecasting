import numpy as np
import pandas as pd
import pytest

from esif_forecasting.bootstrap import calendar_draws, paired_forecasts


def test_full_calendar_block_weights_hours_and_preserves_pairs():
    days = pd.date_range("2025-01-01", periods=4, freq="D")
    times = [days[0], days[0] + pd.Timedelta(hours=1), days[3]]
    loss = pd.DataFrame({"a": [1, 1, 10], "b": [3, 3, 12]}, index=times)
    draws = calendar_draws(loss, days, 4, 100, np.random.default_rng(42))
    np.testing.assert_allclose(draws.a, 4)
    np.testing.assert_allclose(draws.b - draws.a, 2)


def test_circular_blocks_and_truncated_final_day():
    days = pd.date_range("2025-01-01", periods=5, freq="D")
    loss = pd.DataFrame({"a": [0, 1, 2, 3, 4]}, index=days)
    rng = np.random.default_rng(42)
    starts = rng.integers(5, size=(3, 100))
    expected = (starts.sum(axis=0) + ((starts[:2] + 1) % 5).sum(axis=0)) / 5
    draws = calendar_draws(loss, days, 2, 100, np.random.default_rng(42))
    np.testing.assert_allclose(draws.a, expected)


def test_mismatched_truth_rejected(tmp_path):
    for name, actual in [("fixed", 1), ("monthly", 2)]:
        folder = tmp_path / name
        folder.mkdir()
        pd.DataFrame(dict(horizon_hours=[1], issue_time=["2025-01-01"],
                          target_start=["2025-01-01"], target_end=["2025-01-01 01:00"],
                          actual_kw=[actual], persistence=[1], seasonal_naive=[1])).to_csv(
                              folder / "test_predictions.csv", index=False)
    with pytest.raises(AssertionError):
        paired_forecasts(tmp_path / "fixed", tmp_path / "monthly")
