"""Export global and local TreeSHAP explanations for the LightGBM benchmark."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluate import choose_threshold, evaluate_binary
from src.preprocessing import DATASETS, load_dataset, split_dataset
from src.train_models import create_model


def explain_dataset(dataset):
    features, labels, _ = load_dataset(dataset, ROOT / "data" / "raw")
    splits = split_dataset(features, labels)
    train, validation, test = (splits[name] for name in ("train", "validation", "test"))

    pipeline = create_model("lightgbm", checkpoint=None, device="cpu")
    pipeline.fit(features.loc[train], labels.loc[train])

    validation_scores = pipeline.predict_proba(features.loc[validation])[:, 1]
    threshold = choose_threshold(labels.loc[validation], validation_scores)

    test_features = features.loc[test]
    scores = pipeline.predict_proba(test_features)[:, 1]
    prepared = pipeline[:-1].transform(test_features)
    booster = pipeline.steps[-1][1].booster_
    values = booster.predict(prepared, pred_contrib=True, num_threads=2)
    raw_scores = booster.predict(prepared, raw_score=True, num_threads=2)
    np.testing.assert_allclose(values.sum(axis=1), raw_scores, atol=1e-7, rtol=1e-7)

    shap = pd.DataFrame(values[:, :-1], index=test, columns=prepared.columns)
    global_importance = shap.abs().mean().sort_values(ascending=False)
    global_importance.index.name = "feature"

    outcomes = pd.DataFrame({
        "label": labels.loc[test],
        "predicted": (scores >= threshold).astype(int),
        "score": scores,
        "raw_score": raw_scores,
        "base_value": values[:, -1],
        "threshold": threshold,
    }, index=test)
    outcomes.index.name = "row_id"

    selected, local = [], []
    for case, actual, predicted in (("TP", 1, 1), ("FP", 0, 1), ("FN", 1, 0)):
        candidates = outcomes[(outcomes.label == actual) & (outcomes.predicted == predicted)]
        if candidates.empty:
            print(f"{dataset}: no {case} case in the test set", flush=True)
            continue

        row_id = candidates.score.idxmin() if case == "FN" else candidates.score.idxmax()
        selected.append({"case": case, "row_id": row_id, **outcomes.loc[row_id].to_dict()})

        contributions = shap.loc[row_id]
        strongest = contributions.abs().nlargest(5).index
        for rank, feature in enumerate(strongest, start=1):
            local.append({
                "case": case,
                "row_id": row_id,
                "rank": rank,
                "feature": feature,
                "feature_value": prepared.loc[row_id, feature],
                "shap_value": contributions[feature],
            })

    output = ROOT / "results" / "explainability" / dataset
    output.mkdir(parents=True, exist_ok=True)
    global_importance.to_csv(output / "global_importance.csv", header=["mean_abs_shap"])
    pd.DataFrame(selected).to_csv(output / "cases.csv", index=False)
    pd.DataFrame(local).to_csv(output / "local_contributions.csv", index=False)

    metrics = evaluate_binary(labels.loc[test], scores, threshold)
    print(f"{dataset}: AP={metrics['average_precision']:.4f}, "
          f"F1={metrics['f1']:.4f}. SHAP additivity OK. {output}", flush=True)


if __name__ == "__main__":
    for dataset in DATASETS:
        explain_dataset(dataset)