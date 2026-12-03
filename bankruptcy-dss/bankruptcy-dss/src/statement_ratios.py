"""Explicit subset of UCI Polish ratios from annual statement inputs."""
from datetime import date
import csv
import io
import math

FIELDS = {
    "assets": "Összes eszköz", "liabilities": "Összes kötelezettség",
    "equity": "Saját tőke", "current_assets": "Forgóeszközök",
    "current_liabilities": "Rövid lejáratú kötelezettségek",
    "fixed_assets": "Befektetett eszközök", "sales": "Értékesítés árbevétele",
    "previous_sales": "Előző üzleti év értékesítési árbevétele",
    "net_profit": "Nettó eredmény", "ebit": "EBIT",
    "retained_earnings": "Felhalmozott eredmény", "inventory": "Készletek",
    "receivables": "Követelések", "cash": "Pénzeszközök",
    "long_liabilities": "Hosszú lejáratú kötelezettségek",
}
# Published expressions; monetary scales cancel in all supported ratios.
FORMULAS = {
    1: (["net_profit"], "assets", 1),
    2: (["liabilities"], "assets", 1),
    3: (["current_assets", "-current_liabilities"], "assets", 1),
    4: (["current_assets"], "current_liabilities", 1),
    6: (["retained_earnings"], "assets", 1),
    7: (["ebit"], "assets", 1),
    9: (["sales"], "assets", 1),
    10: (["equity"], "assets", 1),
    17: (["assets"], "liabilities", 1),
    20: (["inventory"], "sales", 365),
    21: (["sales"], "previous_sales", 1),
    23: (["net_profit"], "sales", 1),
    28: (["current_assets", "-current_liabilities"], "fixed_assets", 1),
    30: (["liabilities", "-cash"], "sales", 1),
    37: (["current_assets", "-inventory"], "long_liabilities", 1),
    40: (["current_assets", "-inventory", "-receivables"], "current_liabilities", 1),
    44: (["receivables"], "sales", 365),
    45: (["net_profit"], "inventory", 1),
    46: (["current_assets", "-inventory"], "current_liabilities", 1),
    50: (["current_assets"], "liabilities", 1),
    51: (["current_liabilities"], "assets", 1),
    53: (["equity"], "fixed_assets", 1),
    59: (["long_liabilities"], "equity", 1),
    60: (["sales"], "inventory", 1),
    61: (["sales"], "receivables", 1),
    62: (["current_liabilities"], "sales", 365),
    63: (["sales"], "current_liabilities", 1),
    64: (["sales"], "fixed_assets", 1),
}


def calculate(payload):
    if not isinstance(payload, dict):
        raise ValueError("Érvénytelen beszámolóadat.")
    company = payload.get("company_id", "")
    if not isinstance(company, str) or not company.strip():
        raise ValueError("Adj meg vállalati azonosítót.")
    observed = payload.get("observation_date", "")
    if observed:
        if not isinstance(observed, str):
            raise ValueError("Érvénytelen megfigyelési dátum.")
        try:
            if date.fromisoformat(observed).isoformat() != observed:
                raise ValueError()
        except ValueError:
            raise ValueError("A megfigyelés dátuma ÉÉÉÉ-HH-NN formátumú legyen.") from None
    supplied = payload.get("values", {})
    if not isinstance(supplied, dict) or set(supplied) - FIELDS.keys():
        raise ValueError("Ismeretlen beszámolómező.")
    values = {}
    for key, raw in supplied.items():
        if raw is None or raw == "":
            continue
        if isinstance(raw, bool) or not isinstance(raw, (str, float, int)):
            raise ValueError(f"Érvénytelen szám: {FIELDS[key]}.")
        try:
            value = float(str(raw).strip().replace(",", "."))
        except ValueError:
            raise ValueError(f"Érvénytelen szám: {FIELDS[key]}.") from None
        if not math.isfinite(value):
            raise ValueError(f"Véges szám szükséges: {FIELDS[key]}.")
        values[key] = value
    entries = []
    for index in range(1, 65):
        key = f"Attr{index}"
        value = None
        formula = ""
        if index not in FORMULAS:
            reason = "Külön megadandó a mutatószótár alapján; ehhez nincs automatikus képlet."
        else:
            numerator, denominator, factor = FORMULAS[index]
            required = list(dict.fromkeys([term.lstrip("-") for term in numerator] + [denominator]))
            missing = [FIELDS[name] for name in required if name not in values]
            formula = "(" + " + ".join(numerator) + f") / {denominator} × {factor}"
            if missing:
                reason = "Hiányzik: " + ", ".join(missing)
            elif values[denominator] == 0:
                reason = "Nulla nevező: " + FIELDS[denominator]
            else:
                total = sum((-1 if term.startswith("-") else 1) * values[term.lstrip("-")] for term in numerator)
                candidate = total / values[denominator] * factor
                if math.isfinite(candidate):
                    value = candidate
                    reason = "Kiszámítva"
                else:
                    reason = "A számítás túlcsordult. Ellenőrizd az összegeket."
        entries.append({"key": key, "value": value, "formula": formula, "reason": reason})
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["company_id", *(["observation_date"] if observed else []), *[entry["key"] for entry in entries]])
    writer.writerow([company.strip(), *([observed] if observed else []), *["" if entry["value"] is None else entry["value"] for entry in entries]])
    return {"entries": entries, "computed": sum(entry["value"] is not None for entry in entries), "csv": stream.getvalue()}
