"""Run the versioned bankruptcy benchmark without touching the legacy results."""

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluate import choose_threshold, evaluate_binary
from src.preprocessing import DATASETS, SEED, load_dataset, split_dataset
from src.train_models import create_model

MODELS = ("dummy", "logistic", "lightgbm", "ebm", "tabpfn", "xgboost")
PACKAGES = {
    "dummy": "scikit-learn", "logistic": "scikit-learn", "lightgbm": "lightgbm",
    "xgboost": "xgboost",
    "ebm": "interpret-core", "tabpfn": "tabpfn",
}


def score_model(model, features, batch_size):
    if batch_size is None:
        return model.predict_proba(features)[:, 1].astype(np.float64)
    return np.concatenate([
        model.predict_proba(features.iloc[start:start + batch_size])[:, 1]
        for start in range(0, len(features), batch_size)
    ]).astype(np.float64)


def run_model(args, name, x, y, splits, output):
    started = perf_counter()
    print(f"{output.name} {name}: fitting", flush=True)
    model = create_model(name, args.tabpfn_checkpoint, args.device)
    train = splits["train"]
    model.fit(x.loc[train], y.loc[train])

    validation = splits["validation"]
    batch_size = args.tabpfn_batch_size if name == "tabpfn" else None
    validation_scores = score_model(model, x.loc[validation], batch_size)
    threshold = choose_threshold(y.loc[validation], validation_scores)
    metrics, predictions = [], []
    for split_name in ("validation", "test"):
        ids = splits[split_name]
        truth = y.loc[ids]
        scores = validation_scores if split_name == "validation" else score_model(model, x.loc[ids], batch_size)
        metrics.append({
            "dataset": output.name, "model": name, "split": split_name, "threshold": threshold,
            **evaluate_binary(truth, scores, threshold),
        })
        predictions.append(pd.DataFrame({
            "row_id": ids, "split": split_name, "label": truth.to_numpy(),
            "score": scores, "predicted": (scores >= threshold).astype(int),
        }))

    metadata = {
        "python": platform.python_version(),
        "package": PACKAGES[name],
        "version": version(PACKAGES[name]),
        "dependencies": {key: version(key) for key in ("numpy", "pandas", "scipy", "scikit-learn")},
        "estimator": repr(model.steps[-1][1]),
        "seed": SEED,
        "seconds": round(perf_counter() - started, 2),
        "features_after_training_preprocessing": model.steps[1][1].get_feature_names_out().tolist(),
    }
    if name == "tabpfn":
        metadata["device"] = args.device
        metadata["prediction_batch_size"] = batch_size
        metadata["torch"] = version("torch")
        metadata["checkpoint"] = args.tabpfn_checkpoint.name
        metadata["checkpoint_sha256"] = sha256(args.tabpfn_checkpoint.read_bytes()).hexdigest()

    pd.DataFrame(metrics).to_csv(output / f"{name}_metrics.csv", index=False)
    pd.concat(predictions).to_csv(output / f"{name}_predictions.csv", index=False)
    (output / f"{name}_run.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(f"{output.name} {name}: AP(test)={metrics[-1]['average_precision']:.4f}, "
          f"F1(test)={metrics[-1]['f1']:.4f}, {metadata['seconds']} s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datasets", nargs="+", choices=DATASETS, default=list(DATASETS))
    parser.add_argument("--models", nargs="+", choices=MODELS, default=["dummy", "logistic"])
    parser.add_argument("--tabpfn-checkpoint", type=Path)
    parser.add_argument("--training-limit", type=int, help="Shared stratified context size for all models")
    parser.add_argument("--evaluation-limit", type=int, help="Shared size of each held-out split")
    parser.add_argument("--tabpfn-batch-size", type=int, default=128)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "benchmark")
    args = parser.parse_args()
    if args.tabpfn_batch_size <= 0:
        parser.error("Batch size must be positive")
    if any(limit is not None and limit < 2 for limit in (args.training_limit, args.evaluation_limit)):
        parser.error("Split size limits must be at least 2")
    if "tabpfn" in args.models and not (args.tabpfn_checkpoint and args.tabpfn_checkpoint.is_file()):
        parser.error("TabPFN requires --tabpfn-checkpoint pointing to a local v2 classifier checkpoint")

    for dataset in args.datasets:
        x, y, metadata = load_dataset(dataset, ROOT / "data" / "raw")
        splits = split_dataset(x, y)
        limits = {"train": args.training_limit, "validation": args.evaluation_limit, "test": args.evaluation_limit}
        for split_name, limit in limits.items():
            pool = splits[split_name]
            if limit is not None and limit < len(pool):
                splits[split_name], splits[f"unused_{split_name}"] = train_test_split(
                    pool, train_size=limit, stratify=y.loc[pool], random_state=SEED
                )
            if y.loc[splits[split_name]].nunique() != 2:
                parser.error(f"{dataset}: {split_name} does not retain both classes")
        output = args.output / dataset
        output.mkdir(parents=True, exist_ok=True)
        metadata["seed"] = SEED
        metadata["splits"] = {
            name: {"n": len(ids), "positives": int(y.loc[ids].sum())} for name, ids in splits.items()
        }
        manifest = pd.concat([
            pd.DataFrame({"row_id": ids, "split": name, "label": y.loc[ids].to_numpy()})
            for name, ids in splits.items()
        ]).sort_values("row_id")
        manifest_path = output / "split.csv"
        if manifest_path.exists() and not pd.read_csv(manifest_path).equals(manifest.reset_index(drop=True)):
            raise RuntimeError(f"Split mismatch in {manifest_path}; select a new --output directory")
        metadata_path = output / "dataset.json"
        if metadata_path.exists() and json.loads(metadata_path.read_text()) != metadata:
            raise RuntimeError(f"Dataset metadata mismatch in {metadata_path}; select a new --output directory")
        manifest.to_csv(manifest_path, index=False)
        metadata_path.write_text(json.dumps(metadata, indent=2) + "\n")
        for name in args.models:
            run_model(args, name, x, y, splits, output)


if __name__ == "__main__":
    main()
