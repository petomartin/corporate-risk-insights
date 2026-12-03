"""Local application services. Only locally trained model bundles are loaded."""
import csv
import io
import json
import sys
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.evaluate import choose_threshold, evaluate_binary
from src.preprocessing import DATASETS, load_dataset, split_dataset
from src.train_models import create_model

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "models" / "web"
COST_FEATURES = ["cost_ratio", "log_sales", "sales_growth", "cost_ratio_change"]
COST_COLUMNS = ["company_id", "fiscal_year", "filed", "sales", "cost"]
VERSIONS = ["numpy", "pandas", "scipy", "scikit-learn", "joblib"]
LIMIT = 1000


def versions(model):
    packages = VERSIONS + {"lightgbm": ["lightgbm"], "ebm": ["interpret-core"], "xgboost": ["xgboost"]}.get(model, [])
    return {name: version(name) for name in packages}


def publish(bundle):
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    identifier = bundle["id"]
    bundle["created"] = datetime.now(timezone.utc).isoformat()
    bundle["python"] = list(sys.version_info[:2])
    bundle["schema"] = 1
    bundle["versions"] = versions(bundle["model"])
    temporary = MODEL_DIR / f".{uuid4().hex}.tmp"
    try:
        joblib.dump(bundle, temporary)
        temporary.replace(MODEL_DIR / f"{identifier}.joblib")
    finally:
        temporary.unlink(missing_ok=True)


def train(datasets, models):
    for dataset in datasets:
        x, y, source = load_dataset(dataset, ROOT / "data" / "raw")
        split = split_dataset(x, y)
        for name in models:
            print(f"Tanítás: {dataset} / {name}", flush=True)
            pipeline = create_model(name, None, "cpu")
            pipeline.fit(x.loc[split["train"]], y.loc[split["train"]])
            threshold = choose_threshold(y.loc[split["validation"]],
                                         pipeline.predict_proba(x.loc[split["validation"]])[:, 1])
            metrics = evaluate_binary(y.loc[split["test"]],
                                      pipeline.predict_proba(x.loc[split["test"]])[:, 1], threshold)
            example = x.loc[split["test"][:10]].copy()
            example.insert(0, "company_id", [f"teszt-{i}" for i in example.index])
            publish({
                "id": f"{dataset}-{name}", "task": "risk", "dataset": dataset,
                "model": name, "pipeline": pipeline, "columns": list(x.columns),
                "threshold": threshold, "metrics": metrics, "source": source,
                "example": example.to_csv(index=False),
                "lower": x.loc[split["train"]].min(), "upper": x.loc[split["train"]].max(),
                "train_rows": len(split["train"]),
            })


def train_cost():
    path = ROOT / "results" / "cost_expanded" / "cost_year_pairs.csv"
    frame = pd.read_csv(path)
    if frame.empty or frame.duplicated(["ticker", "target_year"]).any():
        raise ValueError("Üres vagy ismétlődő költség-év pár.")
    cutoff = pd.to_datetime(frame.target_filed, errors="raise").max().date().isoformat()
    x = frame[COST_FEATURES].replace([np.inf, -np.inf], np.nan)
    y = pd.to_numeric(frame.target_delta, errors="raise")
    if not np.isfinite(y).all():
        raise ValueError("Érvénytelen költségcélváltozó.")
    pipeline = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                             StandardScaler(), Ridge(alpha=10.0))
    pipeline.fit(x, y)
    publish({
        "id": "cost-ridge", "task": "cost", "dataset": "cost", "model": "ridge",
        "pipeline": pipeline, "columns": COST_COLUMNS, "cutoff": cutoff,
        "source": {"sha256": sha256(path.read_bytes()).hexdigest()},
        "train_rows": len(frame), "metrics": None,
        "example": "company_id,fiscal_year,filed,sales,cost\nMINTA,2024,2025-04-30,1000000,600000\nMINTA,2025,2026-04-30,1100000,682000\n",
    })


def load_bundles():
    bundles = {}
    for path in sorted(MODEL_DIR.glob("*.joblib")):
        bundle = joblib.load(path)
        if bundle.get("schema") != 1 or bundle.get("python") != list(sys.version_info[:2]) or bundle["versions"] != versions(bundle["model"]):
            raise ValueError(f"Eltérő csomagverziók: {path.name}. Tanítsd újra ugyanebben a környezetben.")
        bundles[bundle["id"]] = bundle
    return bundles


def public_bundle(bundle):
    keys = ["id", "task", "dataset", "model", "columns", "threshold", "metrics",
            "created", "cutoff", "train_rows", "versions", "source"]
    return {key: bundle[key] for key in keys if key in bundle}


def read_csv(body):
    if not 0 < len(body) <= 2_000_000:
        raise ValueError("A CSV legfeljebb 2 MB lehet.")
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("UTF-8 kódolású CSV szükséges.") from None
    # Select a delimiter by parsing the header, respecting quoted column names.
    first = text.partition("\n")[0]
    delimiter = max([",", ";", "\t"], key=lambda d: len(next(csv.reader([first], delimiter=d))))
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    names = [name.strip() for name in next(reader, [])]
    if not names or any(not name for name in names) or len(names) != len(set(names)):
        raise ValueError("A fejléc üres vagy ismétlődő oszlopot tartalmaz.")
    rows = []
    for row in reader:
        if not row:
            continue
        if len(row) != len(names):
            raise ValueError(f"Eltérő oszlopszám a(z) {reader.line_num}. CSV-sorban.")
        rows.append([cell.strip() for cell in row])
        if len(rows) > LIMIT:
            raise ValueError(f"Legfeljebb {LIMIT} adatsor tölthető fel.")
    if not rows:
        raise ValueError("A CSV nem tartalmaz adatsort.")
    return pd.DataFrame(rows, columns=names), delimiter


def require_columns(frame, required, optional=()):
    missing = sorted(set(required) - set(frame.columns))
    extra = sorted(set(frame.columns) - set(required) - set(optional))
    if missing or extra:
        raise ValueError(f"Hiányzó oszlopok: {', '.join(missing) or '—'}. "
                         f"Ismeretlen oszlopok: {', '.join(extra) or '—'}.")


def numbers(frame, columns, delimiter, allow_missing):
    frame = frame.copy()
    for column in columns:
        values = frame[column].replace({"": None, "?": None})
        if delimiter == ";":
            values = values.str.replace(",", ".", regex=False)
        parsed = pd.to_numeric(values, errors="coerce")
        invalid = (values.notna() & parsed.isna()) | np.isinf(parsed)
        if not allow_missing:
            invalid |= parsed.isna()
        if invalid.any():
            row = int(np.flatnonzero(invalid)[0]) + 1
            raise ValueError(f"Érvénytelen szám: {column}, {row}. adatsor.")
        frame[column] = parsed
    return frame


def explain(bundle, features):
    pipeline = bundle["pipeline"]
    prepared = pipeline[:-1].transform(features)
    estimator = pipeline.steps[-1][1]
    if bundle["model"] == "logistic":
        scaled = estimator[0].transform(prepared)
        contributions = scaled * estimator[1].coef_[0]
        names = prepared.columns.tolist()
    elif bundle["model"] == "lightgbm":
        contributions = estimator.booster_.predict(prepared, pred_contrib=True)[:, :-1]
        names = prepared.columns.tolist()
    elif bundle["model"] == "xgboost":
        from xgboost import DMatrix

        matrix = DMatrix(prepared, feature_names=prepared.columns.tolist())
        contributions = estimator.get_booster().predict(
            matrix, pred_contribs=True,
        )[:, :-1]
        names = prepared.columns.tolist()
    else:
        contributions = estimator.eval_terms(prepared)
        names = estimator.term_names_
    return [
        [{"name": names[int(i)], "value": float(values[i])}
         for i in np.argsort(-np.abs(values), kind="stable")[:5]]
        for values in contributions
    ]


def risk_predict(bundle, frame, delimiter):
    columns = bundle["columns"]
    require_columns(frame, columns, ["company_id", "observation_date"])
    ids = frame.get("company_id", pd.Series([str(i + 1) for i in range(len(frame))]))
    if ids.eq("").any():
        raise ValueError("A company_id mező kitöltése szükséges, ha az oszlop szerepel.")
    features = numbers(frame[columns], columns, delimiter, True)
    missing = features.isna().sum(axis=1)
    if features.isna().all(axis=1).any():
        raise ValueError("Van olyan adatsor, amelynek minden pénzügyi mutatója hiányzik.")
    outside = ((features < bundle["lower"]) | (features > bundle["upper"])).sum(axis=1)
    scores = bundle["pipeline"].predict_proba(features)[:, 1]
    explanations = explain(bundle, features)
    rows = [
        {"row": i + 1, "company_id": str(ids.iloc[i]), "score": float(score),
         "flag": bool(score >= bundle["threshold"]), "missing": int(missing.iloc[i]),
         "outside": int(outside.iloc[i]), "contributions": explanations[i],
         "observation_date": str(frame.observation_date.iloc[i]) if "observation_date" in frame else None}
        for i, score in enumerate(scores)
    ]
    return {"task": "risk", "model": bundle["id"], "created": bundle["created"],
            "threshold": bundle["threshold"], "rows": rows}


def prepare_cost(bundle, frame, delimiter):
    require_columns(frame, COST_COLUMNS)
    frame = numbers(frame, ["fiscal_year", "sales", "cost"], delimiter, False)
    if (frame.sales <= 0).any() or (frame.cost < 0).any():
        raise ValueError("Az árbevétel legyen pozitív, a költség legalább nulla.")
    if (frame.fiscal_year % 1 != 0).any() or not frame.fiscal_year.between(1900, 2200).all():
        raise ValueError("Érvénytelen üzleti év.")
    if frame.company_id.eq("").any() or frame.duplicated(["company_id", "fiscal_year"]).any():
        raise ValueError("Üres azonosító vagy ismétlődő vállalat–év.")
    if not frame.filed.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all():
        raise ValueError("A filed mező formátuma ÉÉÉÉ-HH-NN legyen.")
    frame["filed"] = pd.to_datetime(frame.filed, format="%Y-%m-%d", errors="raise")
    if frame.filed.isna().any():
        raise ValueError("Hiányzó benyújtási dátum.")
    rows = []
    for company, group in frame.groupby("company_id", sort=False):
        group = group.sort_values("fiscal_year")
        if not group.filed.is_monotonic_increasing or group.filed.duplicated().any():
            raise ValueError(f"{company}: a benyújtási dátumok legyenek szigorúan növekvők.")
        current = group.iloc[-1]
        if current.filed <= pd.Timestamp(bundle["cutoff"]):
            raise ValueError(f"{company}: a legutóbbi benyújtás legyen {bundle['cutoff']} után. "
                             "Ez a modell addig nyilvánossá vált célértékeken tanult.")
        ratio = current.cost / current.sales
        adjacent = len(group) > 1 and group.iloc[-2].fiscal_year == current.fiscal_year - 1
        growth = current.sales / group.iloc[-2].sales - 1 if adjacent else np.nan
        change = ratio - group.iloc[-2].cost / group.iloc[-2].sales if adjacent else np.nan
        if not np.isfinite(ratio) or (adjacent and not np.isfinite([growth, change]).all()):
            raise ValueError(f"{company}: a bemenetből nem számítható véges költségarány vagy változás.")
        features = pd.DataFrame([[ratio, np.log(current.sales), growth, change]], columns=COST_FEATURES)
        rows.append({"row": len(rows) + 1, "company_id": company,
                     "target_year": int(current.fiscal_year) + 1, "baseline": float(ratio),
                     "features": features.iloc[0].tolist(), "observation_date": current.filed.date().isoformat(),
                     "missing": 0 if adjacent else 2})
    return rows


def cost_predict(bundle, frame, delimiter):
    rows = prepare_cost(bundle, frame, delimiter)
    for row in rows:
        features = pd.DataFrame([row.pop("features")], columns=COST_FEATURES)
        prediction = row["baseline"] + float(bundle["pipeline"].predict(features)[0])
        row["prediction"] = prediction
        row["change_pp"] = 100 * (prediction - row["baseline"])
    return {"task": "cost", "model": bundle["id"], "created": bundle["created"], "rows": rows}


def benchmark():
    rows = []
    for path in sorted((ROOT / "results" / "benchmark").glob("*/*_metrics.csv")):
        for row in json.loads(pd.read_csv(path).to_json(orient="records")):
            if row.get("split") == "test":
                rows.append({"dataset": path.parent.name, "model": path.stem.replace("_metrics", ""), **row})
    path = ROOT / "results" / "cost_expanded" / "metrics.csv"
    costs = json.loads(pd.read_csv(path).to_json(orient="records")) if path.exists() else []
    return {"risk": rows, "cost": costs}
