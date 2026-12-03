"""Build an annual US home-improvement and home-furnishings retail panel."""

import argparse
from collections import defaultdict
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from time import sleep
from urllib.request import Request, urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
YEARS = range(2012, 2025)
COMPANIES = {
    "HD": 354950, "LOW": 60667, "FND": 1507079, "TTSH": 1552800,
    "LL": 1396033, "TSCO": 916365, "WSM": 719955, "RH": 1528849,
    "HVT": 216085, "ETD": 896156, "ARHS": 1875444, "TCS": 1411688,
    "KIRK": 1056285, "BBBY": 886158,
}
REVENUE = (
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "SalesRevenueNet",
    "SalesRevenueGoodsNet",
    "Revenues",
)
COST = ("CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold")


def read_facts(cik, cache, user_agent):
    path = cache / f"{cik}.json"
    if not path.exists():
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
        request = Request(url, headers={"User-Agent": user_agent})
        with urlopen(request, timeout=40) as response:
            payload = response.read()
        json.loads(payload)
        path.write_bytes(payload)
        sleep(0.25)

    payload = path.read_bytes()
    return json.loads(payload), sha256(payload).hexdigest()


def annual_facts(tags, names):
    facts = defaultdict(set)
    for tag in names:
        for item in tags.get(tag, {}).get("units", {}).get("USD", []):
            if (
                item.get("form") != "10-K"
                or item.get("fp") != "FY"
                or item.get("fy") not in YEARS
                or not item.get("start")
            ):
                continue

            start, end, filed = (
                date.fromisoformat(item[key]) for key in ("start", "end", "filed")
            )
            days = (end - start).days + 1
            if 350 <= days <= 375 and 0 <= (filed - end).days <= 120:
                key = (item["fy"], filed, end, start, item["accn"])
                facts[key].add((item["val"], tag))
    return facts


def company_rows(ticker, cik, document, source_hash):
    tags = document["facts"]["us-gaap"]
    revenues = annual_facts(tags, REVENUE)
    costs = annual_facts(tags, COST)
    gross_profits = annual_facts(tags, ("GrossProfit",))
    accepted_years = set()

    for key in sorted(revenues.keys() & costs.keys() & gross_profits.keys()):
        year, filed, end, start, accession = key
        if year in accepted_years:
            continue

        gross_values = {amount for amount, _ in gross_profits[key]}
        matches = {
            (revenue, cost): (revenue_tag, cost_tag)
            for revenue, revenue_tag in sorted(revenues[key], reverse=True)
            for cost, cost_tag in sorted(costs[key], reverse=True)
            if revenue > 0 and cost >= 0 and revenue - cost in gross_values
        }
        if len(matches) != 1:
            continue

        (revenue, cost), (revenue_tag, cost_tag) = matches.popitem()
        accepted_years.add(year)
        yield {
            "ticker": ticker, "company": document["entityName"], "cik": cik,
            "fiscal_year": year, "start": start, "end": end, "filed": filed,
            "sales_usd": revenue, "cost_of_sales_usd": cost,
            "gross_profit_usd": revenue - cost, "cost_ratio": cost / revenue,
            "revenue_tag": revenue_tag, "cost_tag": cost_tag, "accession": accession,
            "source_sha256": source_hash,
            "filing_url": (
                f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
                f"{accession.replace('-', '')}/{accession}-index.htm"
            ),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-agent", required=True, help="Name and email for SEC requests")
    parser.add_argument("--cache", type=Path, default=ROOT / ".sec-cache" / "cost_expanded")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)

    rows = []
    for ticker, number in COMPANIES.items():
        cik = f"{number:010d}"
        document, source_hash = read_facts(cik, args.cache, args.user_agent)
        rows.extend(company_rows(ticker, cik, document, source_hash))

    panel = pd.DataFrame(rows).sort_values(["ticker", "fiscal_year"])
    expected = pd.MultiIndex.from_product([COMPANIES, YEARS], names=["ticker", "fiscal_year"])
    coverage = expected.to_frame(index=False)
    retained = panel[["ticker", "fiscal_year"]].assign(available=True)
    coverage = coverage.merge(retained, on=["ticker", "fiscal_year"], how="left")
    coverage["available"] = coverage["available"].eq(True)

    output = ROOT / "results" / "cost_expanded"
    output.mkdir(parents=True, exist_ok=True)
    panel.to_csv(output / "cost_panel.csv", index=False)
    coverage.to_csv(output / "coverage.csv", index=False)
    print(f"{len(panel)} company-years, {panel.ticker.nunique()} companies. {output}")
    print(panel.groupby("ticker").fiscal_year.agg(["count", "min", "max"]).to_string())


if __name__ == "__main__":
    main()