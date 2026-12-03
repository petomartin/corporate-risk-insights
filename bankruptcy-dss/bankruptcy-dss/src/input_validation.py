"""Shared preflight checks. No estimator is called by validation."""
import csv
from hashlib import sha256
import json

import numpy as np
import pandas as pd

from src.web_service import read_csv, prepare_cost


def mapped_csv(body, mapping):
    frame, delimiter = read_csv(body)
    if not isinstance(mapping, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in mapping.items()):
        raise ValueError("Érvénytelen oszlop-hozzárendelés.")
    if set(mapping) - set(frame.columns):
        raise ValueError("A hozzárendelés másik fájl oszlopát tartalmazza.")
    raw_columns = frame.columns.tolist()
    frame = frame.drop(columns=[key for key, value in mapping.items() if value == "__ignore__"])
    frame = frame.rename(columns={key: value for key, value in mapping.items() if value != "__ignore__"})
    if frame.columns.duplicated().any():
        raise ValueError("Több forrásoszlopot rendeltél ugyanahhoz a bemenethez.")
    return frame, delimiter, raw_columns


def validate(bundle, body, mapping):
    report = {"ok": False, "rows": 0, "columns": [], "raw_columns": [],
              "preview": [], "issues": [], "error_count": 0, "warning_count": 0,
              "missing_cells": 0, "outside_cells": 0, "field_stats": [],
              "model": bundle["id"], "model_created": bundle["created"]}
    def issue(level, message, row=None, column=None):
        report[level + "_count"] += 1
        if len(report["issues"]) < 200:
            report["issues"].append({"level": level, "row": row, "column": column, "message": message})
        elif level == "error":
            for index in range(len(report["issues"]) - 1, -1, -1):
                if report["issues"][index]["level"] == "warning":
                    report["issues"][index] = {"level": level, "row": row, "column": column, "message": message}
                    break
    try:
        raw, _ = read_csv(body)
        report["raw_columns"] = raw.columns.tolist()
        frame, delimiter, _ = mapped_csv(body, mapping)
    except (ValueError, UnicodeError, csv.Error) as error:
        issue("error", str(error))
        return report
    report["rows"] = len(frame)
    report["columns"] = frame.columns.tolist()
    report["preview"] = frame.head(5).to_dict("records")
    required = bundle["columns"]
    optional = ["company_id", "observation_date"] if bundle["task"] == "risk" else []
    for key in sorted(set(required) - set(frame.columns)):
        issue("error", "Hiányzó kötelező oszlop.", column=key)
    for key in sorted(set(frame.columns) - set(required) - set(optional)):
        issue("error", "Ismeretlen oszlop. Rendeld hozzá egy bemenethez vagy hagyd ki.", column=key)

    numeric = required if bundle["task"] == "risk" else ["fiscal_year", "sales", "cost"]
    parsed = pd.DataFrame(index=frame.index)
    for key in numeric:
        if key not in frame:
            continue
        values = frame[key].replace({"": None, "?": None})
        if delimiter == ";":
            values = values.str.replace(",", ".", regex=False)
        numbers = pd.to_numeric(values, errors="coerce")
        invalid = (values.notna() & numbers.isna()) | np.isinf(numbers)
        missing = values.isna()
        parsed[key] = numbers
        outside = pd.Series(False, index=frame.index)
        if bundle["task"] == "risk":
            outside = (numbers < bundle["lower"][key]) | (numbers > bundle["upper"][key])
            outside &= ~invalid & ~missing
        report["missing_cells"] += int(missing.sum())
        report["outside_cells"] += int(outside.sum())
        report["field_stats"].append({"column": key, "missing": int(missing.sum()),
                                      "invalid": int(invalid.sum()), "outside": int(outside.sum())})
        for index in frame.index[invalid]:
            issue("error", "Véges szám szükséges.", int(index) + 1, key)
        for index in frame.index[missing]:
            issue("warning" if bundle["task"] == "risk" else "error",
                  "A tanításkor rögzített medián pótolja." if bundle["task"] == "risk" else "Kötelező érték.",
                  int(index) + 1, key)
        for index in frame.index[outside]:
            issue("warning", "Kívül esik a tanítóadat minimum–maximum tartományán.", int(index) + 1, key)

    if "company_id" in frame:
        for index in frame.index[frame.company_id.eq("")]:
            issue("error", "Üres vállalati azonosító.", int(index) + 1, "company_id")
        if bundle["task"] == "risk":
            for index in frame.index[frame.company_id.duplicated(keep=False)]:
                issue("warning", "Ismétlődő azonosító. A sorok külön megfigyelésként szerepelnek.", int(index) + 1, "company_id")
    if bundle["task"] == "risk" and "observation_date" in frame:
        dates = pd.to_datetime(frame.observation_date, format="%Y-%m-%d", errors="coerce")
        for index in frame.index[dates.isna() | ~frame.observation_date.str.fullmatch(r"\d{4}-\d{2}-\d{2}")]:
            issue("error", "ÉÉÉÉ-HH-NN formátumú megfigyelési dátum szükséges.", int(index) + 1, "observation_date")
    if bundle["task"] == "risk" and len(parsed.columns) == len(required):
        for index in parsed.index[parsed.isna().all(axis=1)]:
            issue("error", "Minden pénzügyi bemenet hiányzik vagy érvénytelen.", int(index) + 1)
    if bundle["task"] == "cost":
        if "filed" in frame:
            dates = pd.to_datetime(frame.filed, format="%Y-%m-%d", errors="coerce")
            for index in frame.index[dates.isna() | ~frame.filed.str.fullmatch(r"\d{4}-\d{2}-\d{2}")]:
                issue("error", "Érvényes ÉÉÉÉ-HH-NN dátum szükséges.", int(index) + 1, "filed")
        for key in ["sales", "cost", "fiscal_year"]:
            if key not in parsed:
                continue
            values = parsed[key]
            invalid = values <= 0 if key == "sales" else values < 0
            if key == "fiscal_year":
                invalid = values.notna() & ((values % 1 != 0) | ~values.between(1900, 2200))
            for index in frame.index[invalid]:
                issue("error", "Az árbevétel legyen pozitív, a költség nemnegatív, az év 1900–2200 közötti egész.", int(index) + 1, key)
        if "company_id" in frame and "fiscal_year" in parsed:
            keys = pd.DataFrame({"company_id": frame.company_id, "fiscal_year": parsed.fiscal_year})
            for index in frame.index[keys.duplicated(keep=False)]:
                issue("error", "Ismétlődő vállalat–üzleti év.", int(index) + 1, "fiscal_year")
    if bundle["task"] == "cost" and report["error_count"] == 0:
        try:
            prepared = prepare_cost(bundle, frame, delimiter)
            for row in prepared:
                if row["missing"]:
                    issue("warning", f"{row['company_id']}: nincs közvetlen előző év, két változásmutatót medián pótol.")
                if row["baseline"] > 1:
                    issue("warning", f"{row['company_id']}: az értékesítés költsége meghaladja az árbevételt.")
        except ValueError as error:
            issue("error", str(error))
    report["issues"].sort(key=lambda item: item["level"] != "error")
    report["ok"] = report["error_count"] == 0
    report["fingerprint"] = sha256(body + json.dumps(mapping, sort_keys=True).encode()
                                   + bundle["id"].encode() + bundle["created"].encode()).hexdigest()
    return report
