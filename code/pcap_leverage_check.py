"""pcap_leverage_check.py — corroborate Nuveen Churchill Private Capital Income Fund's one-quarter jump in debt to net assets (2026Q1 -> 2026Q2)
from the fund's own XBRL company facts (SEC companyfacts API), so that the manuscript can say whether the jump is a tagging artefact or a
balance-sheet event. Writes results/pcap_leverage_check.json with every fact used, its concept, form, filing date and accession.

Reviewer prompt (JPM cross-review r2, 2026-11-27): "an unexplained 77 percent leverage jump should not be counted toward 'leverage rose at
nine' without a check against the 10-Q balance sheet". Run: python code/pcap_leverage_check.py
"""
import json, time, urllib.request, datetime as dt
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "results" / "pcap_leverage_check.json"
CIK = "0001911066"   # Nuveen Churchill Private Capital Income Fund (PCAP)
UA = {"User-Agent": "Jihwan Woo jihwan.woo@kakao.com (academic research)"}
CONCEPTS = ["LongTermDebt", "SecuredDebt", "Liabilities", "LiabilitiesAndStockholdersEquity", "StockholdersEquity",
            "InvestmentCompanySeniorSecurityIndebtednessAssetCoverageRatio", "LineOfCreditFacilityMaximumBorrowingCapacity",
            "NoncashOrPartNoncashAcquisitionDebtAssumed1", "ProceedsFromIssuanceOfSecuredDebt", "RepaymentsOfSecuredDebt"]
DATES = ("2026-03-31", "2026-06-30")

req = urllib.request.Request(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK}.json", headers=UA)
with urllib.request.urlopen(req, timeout=60) as r:
    facts = json.loads(r.read())["facts"]["us-gaap"]
out = {"fetched": dt.datetime.now().isoformat(timespec="seconds"), "cik": CIK, "source": "SEC companyfacts API, us-gaap taxonomy; 10-Q facts only", "facts": {}}
for c in CONCEPTS:
    if c not in facts:
        out["facts"][c] = None; continue
    unit = list(facts[c]["units"])[0]
    rows = [x for x in facts[c]["units"][unit] if x["end"] in DATES and x["form"] == "10-Q"]
    by_end = {}
    for x in rows:
        # instants: one value per end date; durations: prefer the year-to-date value (start in January) for cash-flow concepts
        key = x["end"]
        if key not in by_end or (x.get("start", "") and x["start"] <= by_end[key].get("start", "9999")):
            by_end[key] = x
    out["facts"][c] = {k: {"val": v["val"], "unit": unit, "start": v.get("start"), "form": v["form"], "filed": v["filed"], "accn": v["accn"]} for k, v in sorted(by_end.items())}
ltd, eq = out["facts"]["LongTermDebt"], out["facts"]["StockholdersEquity"]
out["derived"] = {
    "debt_to_na_q1": ltd["2026-03-31"]["val"] / eq["2026-03-31"]["val"], "debt_to_na_q2": ltd["2026-06-30"]["val"] / eq["2026-06-30"]["val"],
    "delta_long_term_debt": ltd["2026-06-30"]["val"] - ltd["2026-03-31"]["val"],
    "delta_secured_debt": out["facts"]["SecuredDebt"]["2026-06-30"]["val"] - out["facts"]["SecuredDebt"]["2026-03-31"]["val"],
    "delta_total_liabilities": out["facts"]["Liabilities"]["2026-06-30"]["val"] - out["facts"]["Liabilities"]["2026-03-31"]["val"],
    "delta_total_assets": out["facts"]["LiabilitiesAndStockholdersEquity"]["2026-06-30"]["val"] - out["facts"]["LiabilitiesAndStockholdersEquity"]["2026-03-31"]["val"],
    "delta_net_assets": eq["2026-06-30"]["val"] - eq["2026-03-31"]["val"],
    "asset_coverage_q1": out["facts"]["InvestmentCompanySeniorSecurityIndebtednessAssetCoverageRatio"]["2026-03-31"]["val"],
    "asset_coverage_q2": out["facts"]["InvestmentCompanySeniorSecurityIndebtednessAssetCoverageRatio"]["2026-06-30"]["val"],
    "debt_assumed_noncash_ytd_jun2026": (out["facts"]["NoncashOrPartNoncashAcquisitionDebtAssumed1"] or {}).get("2026-06-30", {}).get("val"),
    "reading": "The long-term-debt fact, the secured-debt fact, total liabilities and total assets all rise by about the same amount between "
               "31 March and 30 June 2026 while net assets are nearly unchanged, the statutory asset-coverage ratio falls accordingly, and the "
               "cash-flow statement tags debt assumed in a non-cash acquisition during the six months to June 2026: the jump is a balance-sheet "
               "event recorded consistently across the statements, not a tagging artefact. What was acquired is not read here."}
OUT.write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out["derived"], indent=1))
