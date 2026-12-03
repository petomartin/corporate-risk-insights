import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "taiwanese_bankruptcy.csv"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"

TARGET_COLUMN = "Bankrupt?"

def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = df.columns.str.strip()
    return df

def main():
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RAW_DATA_PATH)
    df = clean_column_names(df)

    print("Adathalmaz mérete:", df.shape)
    print("Célváltozó:", TARGET_COLUMN)

    if TARGET_COLUMN not in df.columns:
        raise ValueError(f"A célváltozó nem található: {TARGET_COLUMN}")

    X = df.drop(columns=[TARGET_COLUMN])
    y = df[TARGET_COLUMN]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    X_train.to_csv(PROCESSED_DATA_DIR / "X_train.csv", index=False)
    X_test.to_csv(PROCESSED_DATA_DIR / "X_test.csv", index=False)
    y_train.to_csv(PROCESSED_DATA_DIR / "y_train.csv", index=False)
    y_test.to_csv(PROCESSED_DATA_DIR / "y_test.csv", index=False)

    print("\nMentett fájlok:")
    print(PROCESSED_DATA_DIR / "X_train.csv")
    print(PROCESSED_DATA_DIR / "X_test.csv")
    print(PROCESSED_DATA_DIR / "y_train.csv")
    print(PROCESSED_DATA_DIR / "y_test.csv")

    print("\nTanítóhalmaz célváltozó eloszlása:")
    print(y_train.value_counts(normalize=True) * 100)

    print("\nTeszthalmaz célváltozó eloszlása:")
    print(y_test.value_counts(normalize=True) * 100)

if __name__ == "__main__":
    main()