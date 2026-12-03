"""Export EBM contributions for the Polish bankruptcy benchmark."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluate import choose_threshold
from src.preprocessing import load_dataset, split_dataset
from src.train_models import create_model


def main():
    features, labels, _ = load_dataset("polish_1y", ROOT / "data" / "raw")
    splits = split_dataset(features, labels)
    train, validation, test = (splits[key] for key in ("train", "validation", "test"))

    model = create_model("ebm", checkpoint=None, device="cpu")
    model.fit(features.loc[train], labels.loc[train])
    validation_scores = model.predict_proba(features.loc[validation])[:, 1]
    threshold = choose_threshold(labels.loc[validation], validation_scores)

    prepared = model[:-1].transform(features.loc[test])
    ebm = model.steps[-1][1]
    terms = pd.DataFrame(ebm.eval_terms(prepared), index=test, columns=ebm.term_names_)
    intercept = np.asarray(ebm.intercept_).item()
    raw_scores = pd.Series(ebm.decision_function(prepared), index=test)
    np.testing.assert_allclose(intercept + terms.sum(axis=1), raw_scores, atol=1e-7)

    # Original source row used in the LightGBM explanation.
    row_id = 627
    score = float(ebm.predict_proba(prepared.loc[[row_id]])[0, 1])
    case_terms = terms.loc[row_id]
    strongest = case_terms.abs().nlargest(5).index

    output = ROOT / "results" / "explainability" / "ebm" / "polish_1y"
    output.mkdir(parents=True, exist_ok=True)

    importance = terms.abs().mean().sort_values(ascending=False)
    importance.rename_axis("term").to_csv(
        output / "global_importance.csv", header=["mean_abs_contribution"]
    )
    case_terms.loc[strongest].rename_axis("term").to_csv(
        output / "local_contributions.csv", header=["contribution"]
    )

    case = {
        "row_id": row_id,
        "label": int(labels.loc[row_id]),
        "predicted": int(score >= threshold),
        "score": score,
        "threshold": threshold,
        "intercept": intercept,
        "raw_score": raw_scores.loc[row_id],
    }
    pd.DataFrame([case]).to_csv(output / "case.csv", index=False)
    print(pd.DataFrame([case]).to_string(index=False))
    print(case_terms.loc[strongest].round(4).to_string())


if __name__ == "__main__":
    main()