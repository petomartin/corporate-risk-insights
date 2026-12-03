"""Data loading and stable splits for the Taiwanese and Polish benchmarks."""

from hashlib import sha256

import numpy as np
import pandas as pd
from scipy.io.arff import loadarff
from sklearn.model_selection import train_test_split

SEED = 42
DATASETS = {
    "taiwanese": ("taiwanese_bankruptcy.csv", "Bankrupt?"),
    "polish_1y": ("5year.arff", "class"),
}


def load_dataset(name, raw_directory):
    filename, target = DATASETS[name]
    path = raw_directory / filename
    if name == "polish_1y":
        data = pd.DataFrame(loadarff(path)[0])
    else:
        data = pd.read_csv(path)
        data.columns = data.columns.str.strip()

    # Keep original one-based source row numbers, excluding headers.
    data.index = pd.RangeIndex(1, len(data) + 1, name="row_id")
    data[target] = data[target].astype(int)
    if set(data[target]) != {0, 1}:
        raise ValueError(f"{name}: expected binary labels 0 and 1")
    raw_rows = len(data)
    data = data.drop_duplicates()
    features = data.drop(columns=target).replace([np.inf, -np.inf], np.nan)
    if features.duplicated().any():
        raise ValueError(f"{name}: duplicate inputs with conflicting targets; review before splitting")
    labels = data[target]
    metadata = {
        "file": filename,
        "sha256": sha256(path.read_bytes()).hexdigest(),
        "raw_rows": raw_rows,
        "duplicates_removed": raw_rows - len(data),
        "missing_cells": int(features.isna().sum().sum()),
        "features": features.shape[1],
    }
    return features, labels, metadata


def split_dataset(features, labels):
    development, test = train_test_split(
        features.index, test_size=0.20, stratify=labels, random_state=SEED
    )
    train, validation = train_test_split(
        development, test_size=0.25, stratify=labels.loc[development], random_state=SEED
    )
    return {"train": train, "validation": validation, "test": test}
