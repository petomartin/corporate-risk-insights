import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
METRICS_DIR = PROJECT_ROOT / "results" / "metrics"

METRIC_FILES = [
    "baseline_metrics.csv",
    "lightgbm_metrics.csv",
]


def main():
    metric_tables = []

    for file_name in METRIC_FILES:
        file_path = METRICS_DIR / file_name

        if not file_path.exists():
            print(f"Hiányzó fájl, kihagyva: {file_path}")
            continue

        df = pd.read_csv(file_path)
        metric_tables.append(df)

    if not metric_tables:
        raise FileNotFoundError("Nem található egyetlen metrikafájl sem.")

    comparison = pd.concat(metric_tables, ignore_index=True)

    comparison = comparison.sort_values(
        by="roc_auc",
        ascending=False
    )

    output_path = METRICS_DIR / "model_comparison.csv"
    comparison.to_csv(output_path, index=False)

    print("Modellek összehasonlítása:")
    print(comparison)

    print("\nÖsszehasonlító táblázat mentve ide:")
    print(output_path)


if __name__ == "__main__":
    main()