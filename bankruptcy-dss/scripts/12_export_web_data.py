"""Export benchmark CSV outputs for the local Vue dashboard."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUTPUT = ROOT / "web" / "public" / "data" / "results.json"


def read_rows(relative_path):
    path = RESULTS / relative_path
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def test_rows(relative_path):
    return [row for row in read_rows(relative_path) if row["split"] == "test"]


def risk_results():
    data = {}
    for dataset in ("polish_1y", "taiwanese"):
        models = {}
        for model in ("lightgbm", "ebm", "logistic", "dummy"):
            prefix = f"benchmark/{dataset}/{model}"
            metrics = test_rows(f"{prefix}_metrics.csv")
            predictions = test_rows(f"{prefix}_predictions.csv")
            if not metrics or not predictions:
                continue

            metric = metrics[0]
            models[model] = {
                "ap": float(metric["average_precision"]),
                "f1": float(metric["f1"]),
                "threshold": float(metric["threshold"]),
                "rows": [
                    {
                        "id": int(row["row_id"]),
                        "score": float(row["score"]),
                        "label": int(row["label"]),
                        "predicted": int(row["predicted"]),
                    }
                    for row in predictions
                ],
            }
        if models:
            data[dataset] = models
    return data


def cost_results():
    return {
        "rows": [
            {
                "company": row["ticker"],
                "year": int(row["target_year"]),
                "model": row["model"],
                "predicted": float(row["prediction"]),
                "actual": float(row["target_ratio"]),
            }
            for row in test_rows("cost_expanded/predictions.csv")
        ],
        "metrics": [
            {
                "year": int(row["target_year"]),
                "model": row["model"],
                "mae": float(row["mae_pp"]),
                "spearman": float(row["spearman"]) if row["spearman"] else None,
            }
            for row in test_rows("cost_expanded/yearly_metrics.csv")
        ],
    }


def explanation(model, folder, filename, name_key, value_key):
    cases = read_rows(f"{folder}/{filename}")
    case = next((row for row in cases if int(row["row_id"]) == 627), None)
    if case is None:
        return None

    contributions = [
        {"name": row[name_key], "value": float(row[value_key])}
        for row in read_rows(f"{folder}/local_contributions.csv")
        if int(row.get("row_id", "627")) == 627
    ]
    if not contributions:
        return None

    return {
        "model": model,
        "score": float(case["score"]),
        "threshold": float(case["threshold"]),
        "label": int(float(case["label"])),
        "predicted": int(float(case["predicted"])),
        "contributions": contributions,
    }


def main():
    explanations = [
        explanation(
            "LightGBM", "explainability/polish_1y",
            "cases.csv", "feature", "shap_value",
        ),
        explanation(
            "EBM", "explainability/ebm/polish_1y",
            "case.csv", "term", "contribution",
        ),
    ]
    data = {
        "risk": risk_results(),
        "cost": cost_results(),
        "explanations": [case for case in explanations if case is not None],
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )
    temporary.replace(OUTPUT)

    print(f"Export: {OUTPUT}")
    print(
        f"{len(data['risk'])} csődadathalmaz, "
        f"{len(data['cost']['rows'])} költségbecslés, "
        f"{len(data['explanations'])} modellmagyarázat."
    )


if __name__ == "__main__":
    main()