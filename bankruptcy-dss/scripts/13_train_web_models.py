"""Train and atomically save the models served by the web API."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.web_service import train, train_cost

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--datasets", nargs="+", choices=["polish_1y", "taiwanese"], default=["polish_1y"])
    parser.add_argument("--models", nargs="+", choices=["logistic", "lightgbm", "ebm", "xgboost"], default=["logistic"])
    parser.add_argument("--cost", action="store_true")
    args = parser.parse_args()
    train(args.datasets, args.models)
    if args.cost:
        train_cost()
    print("Modellek mentve. Indítsd újra az API-t az új verzió betöltéséhez.")
