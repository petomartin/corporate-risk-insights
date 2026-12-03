"""Build the 2020–2024 US home-improvement retail pilot from SEC Company Facts."""

import argparse
from datetime import date
import json
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COMPANIES = {
    "HD": ("The Home Depot", "0000354950", "hd", "CostOfRevenue"),
    "LOW": ("Lowe’s", "0000060667", "low", "CostOfGoodsAndServicesSold"),
    "FND": ("Floor & Decor", "0001507079", "fnd", "CostOfGoodsAndServicesSold"),
}
REVENUE_TAG = "RevenueFromContractWithCustomerExcludingAssessedTax"
YEARS = range(2020, 2025)


def annual_facts(tags, tag, year):
    candidates = {}
    for item in tags[tag]["units"]["USD"]:
        if item.get("fy") != year or item.get("form") != "10-K" or item.get("fp") != "FY":
            continue
        if "start" not in item:
            continue
        start, end, filed = map(date.fromisoformat, (item["start"], item["end"], item["filed"]))
        if 350 <= (end - start).days <= 375 and 0 <= (filed - end).days <= 120:
            key = (item["accn"], item["start"], item["end"], item["filed"])
            if key in candidates and candidates[key] != item["val"]:
                raise ValueError(f"Conflicting facts for {tag}: {key}")
            candidates[key] = item["val"]
    return candidates


def read_company(ticker, company, cik, prefix, cost_tag, cache, user_agent):
    api_url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
    path = cache / f"{ticker.lower()}.json"
    if not path.exists():
        if not user_agent:
            raise ValueError("Provide --user-agent with your contact email to download SEC facts")
        with urlopen(Request(api_url, headers={"User-Agent": user_agent}), timeout=40) as response:
            path.write_bytes(response.read())
    tags = json.loads(path.read_text())["facts"]["us-gaap"]
    for year in YEARS:
        revenue = annual_facts(tags, REVENUE_TAG, year)
        costs = annual_facts(tags, cost_tag, year)
        gross = annual_facts(tags, "GrossProfit", year)
        common = revenue.keys() & costs.keys() & gross.keys()
        if len(common) != 1:
            raise ValueError(f"{ticker} FY{year}: expected one matching first-filed annual statement")
        key = next(iter(common))
        accession, start, end, filed = key
        if revenue[key] <= 0 or costs[key] < 0 or revenue[key] - costs[key] != gross[key]:
            raise ValueError(f"{ticker} FY{year}: invalid amounts or gross-profit reconciliation")
        url = (f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
               f"{accession.replace('-', '')}/{prefix}-{end.replace('-', '')}.htm")
        yield {
            "ticker": ticker, "company": company, "cik": cik, "fiscal_year": year,
            "start": start, "end": end, "filed": filed,
            "weeks": ((date.fromisoformat(end) - date.fromisoformat(start)).days + 1) / 7,
            "sales_usd": revenue[key], "cost_of_sales_usd": costs[key], "gross_profit_usd": gross[key],
            "cost_ratio": costs[key] / revenue[key], "cost_tag": cost_tag, "filing_url": url,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--user-agent", help="Name and contact email for SEC downloads")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "cost_pilot")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for ticker, company in COMPANIES.items():
        rows.extend(read_company(ticker, *company, args.cache, args.user_agent))

    panel = pd.DataFrame(rows).sort_values(["ticker", "fiscal_year"])
    panel.to_csv(args.output / "cost_panel.csv", index=False)
    cohorts = panel.groupby("fiscal_year")["filed"].max()
    by_company = panel.groupby("ticker")
    pairs = panel[["ticker", "fiscal_year", "cost_ratio"]].copy()
    pairs["target_year"] = by_company["fiscal_year"].shift(-1)
    pairs["target_filed"] = by_company["filed"].shift(-1)
    pairs["target_cost_ratio"] = by_company["cost_ratio"].shift(-1)
    pairs = pairs[pairs["target_year"].eq(pairs["fiscal_year"] + 1)].copy()
    pairs["target_year"] = pairs["target_year"].astype(int)
    pairs["forecast_as_of"] = pairs["fiscal_year"].map(cohorts)
    if not pairs["forecast_as_of"].lt(pairs["target_filed"]).all():
        raise ValueError("At least one target was already public on the forecast date")
    pairs["absolute_error_pp"] = (100 * (pairs["target_cost_ratio"] - pairs["cost_ratio"])).abs()
    pairs.to_csv(args.output / "cost_year_pairs.csv", index=False)
    print(f"{len(panel)} company-years, {len(pairs)} pairs. Persistence MAE by target year:")
    print(pairs.groupby("target_year")["absolute_error_pp"].mean().round(4).to_string())


if __name__ == "__main__":
    main()
