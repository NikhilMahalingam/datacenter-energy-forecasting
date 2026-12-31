from pathlib import Path

import pandas as pd
import pytest
import yaml

from esif_forecasting import experiment
from test_features import hourly_fixture


def test_monthly_refits_cover_same_year_and_obey_embargo(monkeypatch):
    hourly = hourly_fixture(24 * 733)
    config = yaml.safe_load((Path(__file__).parents[1] / "configs/monthly.yaml").read_text())

    def predict(model, candidates, train, test, columns, seed, gap_hours):
        assert train.target_end.max() <= test.index.min() - pd.Timedelta(hours=gap_hours)
        return test.persistence, {}

    monkeypatch.setattr(experiment, "fit_predict", predict)
    monthly, report = experiment.evaluate(hourly, config)
    annual, _ = experiment.evaluate(hourly, dict(config, monthly_retraining=False))
    pd.testing.assert_frame_equal(monthly.drop(columns="fold"), annual.drop(columns="fold"))
    assert len(report["folds"]) == 24
    assert monthly.target_start.dt.strftime("%Y-%m").equals(monthly.fold)
    for horizon in (1, 24):
        sizes = [f["train_rows"] for f in report["folds"] if f["horizon_hours"] == horizon]
        assert all(a < b for a, b in zip(sizes, sizes[1:]))
    with pytest.raises(ValueError, match="annual holdout"):
        experiment.evaluate(hourly.iloc[:500], config)

    config.update(test_start="2025-01-01", test_end="2025-08-01")
    validation, report = experiment.evaluate(hourly, config)
    assert len(report["folds"]) == 14
    assert validation.target_start.min() == pd.Timestamp("2025-01-01")
    assert validation.target_end.max() == pd.Timestamp("2025-08-01")
    fixed, _ = experiment.evaluate(hourly, dict(config, monthly_retraining=False))
    pd.testing.assert_frame_equal(validation.drop(columns="fold"), fixed.drop(columns="fold"))
    with pytest.raises(ValueError, match="month boundaries"):
        experiment.evaluate(hourly, dict(config, test_end="2025-08-02"))
