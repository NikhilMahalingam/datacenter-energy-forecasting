import numpy as np
import pandas as pd

from esif_forecasting.robustness import losses, summarize


def test_shortfalls_and_asymmetric_cost():
    data = pd.DataFrame(dict(actual_kw=[10, 10], model=[8, 12]))
    scores = losses(data, ["model"])
    assert scores["shortfall"].model.tolist() == [2, 0]
    assert scores["double_shortfall_cost"].model.tolist() == [4, 2]


def test_conditional_resampling_preserves_pairing():
    days = pd.date_range("2025-01-01", periods=21)
    values = pd.DataFrame(dict(a=np.arange(21), b=np.arange(21) + 2), index=days)
    _, result = summarize(values, values.a < 3, days, np.random.default_rng(42))
    assert result["n"] == 3
    assert 0 < result["valid_draws"] < 10000
    np.testing.assert_allclose([result[k] for k in ["lower", "upper", "difference"]], 2)
