"""Explicitly saved analyses and user-supplied retrospective outcomes."""
from datetime import datetime, timezone
import json
from pathlib import Path
from uuid import UUID, uuid4

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

from src.evaluate import evaluate_binary
from src.web_service import ROOT, read_csv, numbers, require_columns

DIRECTORY = ROOT / "analyses"


def path_for(identifier):
    try:
        key = str(UUID(identifier))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Érvénytelen elemzésazonosító.") from None
    return DIRECTORY / f"{key}.json"


def write(record):
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    destination = path_for(record["id"])
    temporary = DIRECTORY / f".{uuid4().hex}.tmp"
    try:
        temporary.write_text(json.dumps(record, ensure_ascii=False, allow_nan=False), encoding="utf-8")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)


def save(bundle, body, mapping, result, report):
    record = {
        "id": str(uuid4()), "saved_at": datetime.now(timezone.utc).isoformat(),
        "model": bundle["id"], "model_created": bundle["created"],
        "task": bundle["task"], "dataset": bundle["dataset"], "versions": bundle["versions"],
        "input_csv": body.decode("utf-8-sig"), "mapping": mapping,
        "result": result, "validation": report,
        "identified": "company_id" in report["columns"],
    }
    write(record)
    return record


def read(identifier):
    path = path_for(identifier)
    if not path.exists():
        raise ValueError("Az elemzés nem található.")
    return json.loads(path.read_text(encoding="utf-8"))


def listing():
    records = []
    for path in DIRECTORY.glob("*.json"):
        record = json.loads(path.read_text(encoding="utf-8"))
        records.append({
            "id": record["id"], "saved_at": record["saved_at"], "model": record["model"],
            "task": record["task"], "rows": len(record["result"]["rows"]),
            "evaluated": bool(record.get("evaluation")),
        })
    return {"analyses": sorted(records, key=lambda item: item["saved_at"], reverse=True)}


def company_history(company):
    records = []

    for path in DIRECTORY.glob("*.json"):
        record = json.loads(path.read_text(encoding="utf-8"))

        if not record.get("identified"):
            continue

        evaluation = record.get("evaluation") or {}
        actuals = evaluation.get("actuals", [])

        for row in record["result"]["rows"]:
            if row["company_id"] != company:
                continue

            actual_ratio = None

            if record["task"] == "cost":
                for actual in actuals:
                    same_row = actual.get("row") == row["row"]
                    same_year = (
                        actual.get("target_year") == row.get("target_year")
                    )

                    if same_row and same_year:
                        actual_ratio = actual.get("actual_ratio")
                        break

            records.append({
                "analysis_id": record["id"],
                "saved_at": record["saved_at"],
                "model": record["model"],
                "model_created": record["model_created"],
                "task": record["task"],
                **row,
                "actual_ratio": actual_ratio,
            })

    return {
        "rows": sorted(
            records,
            key=lambda row: (
                row.get("observation_date") or "",
                row["saved_at"],
            ),
        )
    }


def outcomes(identifier, body):
    record = read(identifier)
    frame, delimiter = read_csv(body)
    risk = record["task"] == "risk"
    target = "actual_class" if risk else "actual_ratio"
    columns = ["row", target] if risk else ["row", "target_year", target]
    require_columns(frame, columns)
    frame = numbers(frame, columns, delimiter, False)
    if (frame.row % 1 != 0).any() or frame.row.duplicated().any():
        raise ValueError("A row mezőben egyedi egész rekordsorszámokat adj meg.")
    known = {row["row"]: row for row in record["result"]["rows"]}
    if not set(frame.row).issubset(known):
        raise ValueError("Ismeretlen rekordsorszám a visszamérési fájlban.")
    rows = [known[int(index)] for index in frame.row]
    truth = frame[target].to_numpy()
    if risk:
        if not np.isin(truth, [0, 1]).all():
            raise ValueError("Az actual_class értéke 0 vagy 1 legyen.")
        scores = np.array([row["score"] for row in rows])
        threshold = record["result"]["threshold"]
        if len(np.unique(truth)) == 2:
            metrics = evaluate_binary(truth, scores, threshold)
        else:
            predicted = scores >= threshold
            tn, fp, fn, tp = confusion_matrix(truth, predicted, labels=[0, 1]).ravel()
            metrics = {"n": len(truth), "accuracy": accuracy_score(truth, predicted),
                       "precision": precision_score(truth, predicted, zero_division=0),
                       "recall": recall_score(truth, predicted, zero_division=0),
                       "f1": f1_score(truth, predicted, zero_division=0),
                       "average_precision": None, "roc_auc": None,
                       "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}
    else:
        if (truth < 0).any():
            raise ValueError("Az actual_ratio legalább nulla legyen, és arányként add meg (például 0.65).")
        if any(year != row["target_year"] for year, row in zip(frame.target_year, rows)):
            raise ValueError("A target_year eltér az eredeti becslés célüzleti évétől.")
        errors = 100 * (np.array([row["prediction"] for row in rows]) - truth)
        baseline = 100 * (np.array([row["baseline"] for row in rows]) - truth)
        metrics = {"n": len(truth), "mae_pp": float(np.abs(errors).mean()),
                   "rmse_pp": float(np.sqrt(np.mean(errors ** 2))),
                   "baseline_mae_pp": float(np.abs(baseline).mean())}
    evaluation = {"evaluated_at": datetime.now(timezone.utc).isoformat(),
                  "matched": len(rows), "total": len(known), "metrics": metrics,
                  "actuals": frame.to_dict("records")}
    record["evaluation"] = evaluation
    write(record)
    return evaluation
