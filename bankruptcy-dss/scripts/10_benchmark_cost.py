"""Compare next-year cost-ratio forecasts with persistence in a rolling backtest."""

from pathlib import Path

from interpret.glassbox import ExplainableBoostingRegressor
from lightgbm import LGBMRegressor
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results" / "cost_expanded"
VALIDATION_YEARS = range(2019, 2022)
TEST_YEARS = range(2022, 2025)
FEATURES = ["cost_ratio", "log_sales", "sales_growth", "cost_ratio_change"]


def build_pairs(panel):
    panel = panel.sort_values(["ticker", "fiscal_year"]).copy()
    by_company = panel.groupby("ticker")
    prior_year = by_company.fiscal_year.shift(1)
    prior_end = by_company.end.shift(1)
    prior_is_adjacent = prior_year.eq(panel.fiscal_year - 1) & (
        (panel.start - prior_end).dt.days.between(1, 7)
    )

    panel["log_sales"] = np.log(panel.sales_usd)
    panel["sales_growth"] = (
        panel.sales_usd / by_company.sales_usd.shift(1) - 1
    ).where(prior_is_adjacent)
    panel["cost_ratio_change"] = (
        panel.cost_ratio - by_company.cost_ratio.shift(1)
    ).where(prior_is_adjacent)

    panel["target_year"] = by_company.fiscal_year.shift(-1)
    panel["target_filed"] = by_company.filed.shift(-1)
    panel["target_ratio"] = by_company.cost_ratio.shift(-1)
    next_start = by_company.start.shift(-1)
    is_next_year = panel.target_year.eq(panel.fiscal_year + 1)
    adjacent = (next_start - panel.end).dt.days.between(1, 7)

    pairs = panel[is_next_year & adjacent & panel.filed.lt(panel.target_filed)].copy()
    pairs["target_year"] = pairs.target_year.astype(int)
    pairs["target_delta"] = pairs.target_ratio - pairs.cost_ratio
    return pairs


def create_models():
    def imputer():
        return SimpleImputer(strategy="median").set_output(transform="pandas")

    return {
        "ridge": make_pipeline(imputer(), StandardScaler(), Ridge(alpha=10.0)),
        "ebm": make_pipeline(
            imputer(),
            ExplainableBoostingRegressor(
                interactions=0, max_bins=16, outer_bags=8, max_rounds=400,
                random_state=42, n_jobs=2,
            ),
        ),
        "lightgbm": make_pipeline(
            imputer(),
            LGBMRegressor(
                n_estimators=100, learning_rate=0.05, num_leaves=7,
                min_child_samples=12, random_state=42, n_jobs=2, verbosity=-1,
            ),
        ),
    }


def predict_year(pairs, year):
    evaluation = pairs[pairs.target_year.eq(year)]
    if evaluation.empty:
        raise ValueError(f"No evaluation pairs for {year}")

    cutoff = evaluation.filed.min()
    training = pairs[pairs.target_year.lt(year) & pairs.target_filed.lt(cutoff)]
    if training.empty:
        raise ValueError(f"No published training targets before {cutoff.date()}")

    rows = evaluation[["ticker", "target_year", "filed", "target_filed", "target_ratio"]].copy()
    rows["split"] = "validation" if year in VALIDATION_YEARS else "test"
    rows["persistence"] = evaluation.cost_ratio

    for name, model in create_models().items():
        model.fit(training[FEATURES], training.target_delta)
        rows[name] = evaluation.cost_ratio + model.predict(evaluation[FEATURES])

    fold = {
        "target_year": year, "split": rows.split.iloc[0],
        "first_forecast_date": cutoff,
        "last_training_label_date": training.target_filed.max(),
        "train_pairs": len(training), "evaluation_pairs": len(evaluation),
    }
    return rows, fold


def metrics(frame):
    error = 100 * (frame.prediction - frame.target_ratio)
    return {
        "pairs": len(frame),
        "mae_pp": error.abs().mean(),
        "rmse_pp": np.sqrt(error.pow(2).mean()),
    }


def main():
    panel = pd.read_csv(OUTPUT / "cost_panel.csv", parse_dates=["start", "end", "filed"])
    pairs = build_pairs(panel)
    pairs.to_csv(OUTPUT / "cost_year_pairs.csv", index=False)

    predictions, folds = zip(
        *(predict_year(pairs, year) for year in (*VALIDATION_YEARS, *TEST_YEARS))
    )
    pd.DataFrame(folds).to_csv(OUTPUT / "folds.csv", index=False)

    keys = ["ticker", "target_year", "filed", "target_filed", "target_ratio", "split"]
    scored = pd.concat(predictions, ignore_index=True).melt(
        id_vars=keys, var_name="model", value_name="prediction"
    )
    scored.to_csv(OUTPUT / "predictions.csv", index=False)

    yearly = pd.DataFrame([
        {
            "split": split, "model": model, "target_year": year, **metrics(frame),
            "spearman": frame.prediction.corr(frame.target_ratio, method="spearman"),
        }
        for (split, model, year), frame in scored.groupby(["split", "model", "target_year"])
    ])
    yearly.to_csv(OUTPUT / "yearly_metrics.csv", index=False)

    summary = pd.DataFrame([
        {"split": split, "model": model, **metrics(frame)}
        for (split, model), frame in scored.groupby(["split", "model"])
    ]).merge(
        yearly.groupby(["split", "model"], as_index=False).spearman.mean(),
        on=["split", "model"],
    ).sort_values(["split", "mae_pp"])

    summary.to_csv(OUTPUT / "metrics.csv", index=False)
    print(f"{len(panel)} company-years, {len(pairs)} consecutive pairs.")
    print(summary.round(4).to_string(index=False))


if __name__ == "__main__":
    main()