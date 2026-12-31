import numpy as np
import pandas as pd

from esif_forecasting.extensions import frames, monthly_fits, Fold


def test_delayed_features_and_rolling_cutoff(monkeypatch):
    index = pd.date_range("2023-09-01", "2024-02-05", freq="h")
    hourly = pd.DataFrame({key: np.arange(len(index), dtype=float) for key in
                           ["target_kw", "it_power_kw", "temperature_c", "outside_air_humidity"]},
                          index=index)
    data, stale, features = frames(hourly, 24)
    row = stale.iloc[0]
    assert row.actual_kw - row.persistence == 25
    assert row.temperature_c_lag0 == row.persistence
    assert row.hour_sin == data.loc[row.name, "hour_sin"]

    def fake_fit(model, grid, train, test, columns, seed, gap):
        if model == "hist_gradient_boosting":
            assert (train.actual_kw == 24).all()
        return np.zeros(len(test)), {"selected": grid[0]}

    monkeypatch.setattr("esif_forecasting.extensions.fit_predict", fake_fit)
    fold = Fold("Jan", pd.Timestamp("2024-01-01"), pd.Timestamp("2024-02-01"))
    config = dict(seed=42, gap_hours=24, boosting_leaves=[7], ridge_alpha=[1])
    out, fits = monthly_fits(data, stale, features, fold, config)
    assert (out.residual_boost == out.persistence).all()
    assert (fits.first_issue - fits.last_label >= pd.Timedelta(days=1)).all()
    assert fits.set_index("model").loc["rolling_ridge", "rows"] == 90 * 24
