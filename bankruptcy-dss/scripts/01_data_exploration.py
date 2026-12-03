import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "raw" / "taiwanese_bankruptcy.csv"

def main():
    print("Keresett fájl:", DATA_PATH)

    df = pd.read_csv(DATA_PATH)

    print("Adathalmaz mérete:", df.shape)

    print("\nElső 5 sor:")
    print(df.head())

    print("\nOszlopok:")
    print(df.columns.tolist())

    print("\nHiányzó értékek száma:")
    print(df.isna().sum().sort_values(ascending=False).head(20))

    target_column = "Bankrupt?"

    if target_column in df.columns:
        print("\nCélváltozó eloszlása:")
        print(df[target_column].value_counts())

        print("\nCélváltozó arányai (%):")
        print(df[target_column].value_counts(normalize=True) * 100)
    else:
        print(f"\nNem található a célváltozó: {target_column}")
        print("Elérhető oszlopok:")
        print(df.columns.tolist())

if __name__ == "__main__":
    main()