"""make_tables_jpm.py — Journal of Portfolio Management version: the exhibits and prose macros that the JFS generator does not produce.

Reads ONLY results JSONs. Writes paper/tex/tables_jpm/numbers_jpm.tex (macros for the pre-registered next-cycle test and a few derived
counts), T_q4.tex/.pdf (the pre-registered test exhibit) and T_regressions_jpm.tex/.pdf (compact regression exhibit). Everything else the
JPM manuscript shows comes from paper/tex/tables_v3/ (make_tables_v3.py) and paper/figures/ (make_figures_v4.py), unchanged.

Inputs: results/prereg_q4_results.json (code/prereg_q4_test.py, frozen spec replication/preregistration/PREREG_Q4_2026.md),
        results/m2_regressions_v3.json (code/m2_regressions_v3.py).
Run:    python code/make_tables_jpm.py
"""
import json, math, re, subprocess, datetime as dt
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
R = BASE / "results"
OUT = BASE / "paper" / "tex" / "tables_jpm"
OUT.mkdir(parents=True, exist_ok=True)
J = lambda p: json.load(open(R / p))
Q = J("prereg_q4_results.json")
G = J("m2_regressions_v3.json")
TD = J("twin_discounts_v3.json")


def r(x, d=1):
    """ROUND_HALF_UP to d decimals (d=0 -> integer with thousands separators)."""
    if x is None:
        return ""
    if d:
        return str(Decimal(str(x)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))
    return f"{int(Decimal(str(x)).quantize(Decimal(1), rounding=ROUND_HALF_UP)):,}"


def sgn(x, d):
    s = r(x, d)
    return s if s.startswith("-") else "+" + s


def mn(x):   # millions, one decimal
    return r(x / 1e6, 1)


def longdate(iso):
    return dt.date.fromisoformat(iso).strftime("%-d %B %Y")


def H(text, align="c", pos="b"):
    return "\\begin{tabular}[" + pos + "]{@{}" + align + "@{}}" + text.replace("|", "\\\\") + "\\end{tabular}"


def w(name, body):
    (OUT / f"T_{name}.tex").write_text(
        "\\documentclass[12pt]{standalone}\n\\usepackage[T1]{fontenc}\\usepackage{lmodern}\n\\usepackage{booktabs,array}\n\\setlength{\\tabcolsep}{4pt}\n"   # T1 + Latin Modern: in OT1 Computer Modern the dollar sign falls back to a bitmap (Type 3) TS1 glyph
        "\\renewcommand{\\arraystretch}{1.08}\n\\begin{document}\\footnotesize\n" + body + "\n\\end{document}\n")


WORDS = {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
         11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen", 19: "nineteen", 20: "twenty"}
nums = {}

# ---------------------------------------------------------------- pre-registered next-cycle test (P1-P3)
groups = Q["groups"]; base = Q["baseline"]; nxt = Q["next_results"]; T = Q["tests"]; F = T["funds"]
order = [f for f in groups if groups[f] == "stock"] + [f for f in groups if groups[f] == "flow"] + [f for f in groups if groups[f] == "never"]
assert Q["deadline_passed"], "committed sample not final"
pending = sorted(Q["pending"])                                    # late filers (pre-registration §5): shown in the exhibit with their baseline and "pending"
assert set(F) | set(pending) == set(groups), f"funds neither reported nor pending: {set(groups) - set(F) - set(pending)}"
reported = [f for f in order if f in F]
GLAB = {"stock": "stock", "flow": "flow", "never": "never"}
rows = []
for f in order:
    b = base[f]
    nums[f"QMeanTwentyFive{f}"] = mn(b["mean_T_2025"])            # the fund's 2025 mean gross request (shares, M), the P2 reference level; now a column of Exhibit 6 (review r01, E22)
    if f in pending:
        other = [o for o in Q.get("other_new_filings", []) if o["fund"] == f]
        rows.append(" & ".join([f, GLAB[groups[f]], mn(b["mean_T_2025"]), b["latest_scheduled_expiry"], mn(b["T_latest"]), r(b["omega_latest"], 2), "pending$^{a}$", "---", "---", "---", "---", "---"]) + " \\\\")
        corr = [o for o in other if o.get("tendered")]
        if corr:
            nums[f"QCorrectionShares{f}"] = f"{int(round(corr[0]['tendered'] - b['T_latest'])):,}"; nums[f"QCorrectionDate{f}"] = longdate(corr[0]["date"])
            if corr[0].get("accepted"):   # the correction's accepted count against the frozen baseline (review r02, MUST-FIX 5: one result vintage, the correction's two counts named)
                nums[f"QCorrectionAccepted{f}"] = f"{int(round(corr[0]['accepted'] - b['A_latest'])):,}"
                nums[f"QCorrectionSharesPct{f}"] = r(100 * (corr[0]["tendered"] - b["T_latest"]) / b["T_latest"], 2)
        nums[f"QNextDate{f}"] = "pending"; nums[f"QTlatest{f}"] = mn(b["T_latest"]); nums[f"QOmegaLatest{f}"] = r(b["omega_latest"], 2)
        nums[f"QResubCeil{f}"] = r(100 * b["ceiling_share_latest"], 0); nums[f"QStockShare{f}"] = r(100 * b["StockShare"], 0)
        nums[f"QLatestExpiry{f}"] = longdate(b["latest_scheduled_expiry"])
        continue
    n = nxt[f]; t = F[f]
    pct = 100 * (t["T_next"] / t["T_latest"] - 1)
    floor_ratio = t["NewFloor_next"] / (2 * t["mean_T_2025"]) if t["mean_T_2025"] else None
    omega_next = t["T_next"] / t["A_next"]
    rows.append(" & ".join([f, GLAB[groups[f]], mn(b["mean_T_2025"]), b["latest_scheduled_expiry"], mn(t["T_latest"]), r(b["omega_latest"], 2),
                            n.get("stated_expiry") or "---", n["date"], mn(t["T_next"]), r(omega_next, 2), sgn(pct, 0), mn(t["NewFloor_next"])]) + " \\\\")
    nums[f"QUlatest{f}"] = mn(b["U_latest"])
    tag = f
    nums[f"Qg{tag}"] = sgn(t["g"], 3)                       # log change in gross requests, latest -> next
    nums[f"Qpct{tag}"] = sgn(pct, 0)                        # percent change in gross requests
    nums[f"QpctAbs{tag}"] = r(abs(pct), 0)
    nums[f"QTnext{tag}"] = mn(t["T_next"]); nums[f"QAnext{tag}"] = mn(t["A_next"]); nums[f"QTlatest{tag}"] = mn(t["T_latest"])
    nums[f"QOmegaNext{tag}"] = r(omega_next, 2); nums[f"QOmegaLatest{tag}"] = r(b["omega_latest"], 2)
    nums[f"QFloorNext{tag}"] = mn(t["NewFloor_next"]); nums[f"QFloorRatio{tag}"] = r(floor_ratio, 2)
    nums[f"QNextDate{tag}"] = longdate(n["date"]); nums[f"QLatestExpiry{tag}"] = longdate(b["latest_scheduled_expiry"])
    nums[f"QStockShare{tag}"] = r(100 * t["StockShare"], 0)
    nums[f"QResubCeil{tag}"] = r(100 * b["ceiling_share_latest"], 0)

p1b = T["P1b"]; p3 = T["P3"]
stock = [f for f in reported if groups[f] == "stock"]; flow = [f for f in reported if groups[f] == "flow"]; never = [f for f in reported if groups[f] == "never"]
stock_all = [f for f in order if groups[f] == "stock"]; flow_all = [f for f in order if groups[f] == "flow"]; never_all = [f for f in order if groups[f] == "never"]
neg_stock = [f for f in stock if F[f]["P1a_g_negative"]]; nonneg_stock = [f for f in stock if not F[f]["P1a_g_negative"]]
pending_stock = [f for f in pending if groups[f] == "stock"]
nums.update({
    "QStockFunds": ", ".join(stock_all), "QFlowFunds": ", ".join(flow_all), "QNeverFunds": ", ".join(never_all),
    "QNStock": WORDS[len(stock_all)], "QNFlow": WORDS[len(flow_all)], "QNNever": WORDS[len(never_all)],
    "QNStockReported": WORDS[len(stock)], "QPendingFunds": ", ".join(pending) or "none", "QNPending": WORDS[len(pending)],
    "QPendingStockFunds": ", ".join(pending_stock) or "none",
    "QPOneANeg": WORDS[len(neg_stock)], "QPOneANegFunds": ", ".join(neg_stock), "QPOneANonNegFunds": ", ".join(nonneg_stock) or "none",
    "QPOneBDiff": sgn(p1b["observed_diff"], 3), "QPOneBP": r(p1b["p_one_sided"], 3), "QPOneBAssign": str(p1b["assignments"]), "QPOneBMinP": r(p1b["attainable_min_p"], 3),
    "QMeanGStock": sgn(sum(F[f]["g"] for f in stock) / len(stock), 3), "QMeanGFlow": sgn(sum(F[f]["g"] for f in flow) / len(flow), 3),
    "QMeanGNever": sgn(sum(F[f]["g"] for f in never) / len(never), 3),
    "QPThreeN": str(p3["n"]), "QPThreeB": sgn(p3["b_StockShare"], 3), "QPThreeBse": r(p3["se_HC1_b"], 3), "QPThreeBp": r(p3["p_HC1_b_two_sided"], 2),
    "QPThreeBperm": r(p3["perm_p_b_one_sided"], 2), "QPThreeC": sgn(p3["c_ln_omega"], 3), "QPThreeCse": r(p3["se_HC1_c"], 3), "QPThreeCp": r(p3["p_HC1_c_two_sided"], 2),
    "QPThreeRsq": r(p3["r2"], 2), "QPThreePerms": f"{p3['perm_draws']:,}",
    "QPTwoStockPass": WORDS[sum(1 for f in stock if F[f]["P2_floor_le_2x_mean2025"])], "QPTwoStockPassFunds": ", ".join(f for f in stock if F[f]["P2_floor_le_2x_mean2025"]),
    "QPTwoStockFailFunds": ", ".join(f for f in stock if not F[f]["P2_floor_le_2x_mean2025"]) or "none",
    "QPTwoFlowFell": WORDS[sum(1 for f in flow if F[f]["P2_floor_direction_vs_latest"] == "fell")],
    "QNFell": WORDS[sum(1 for f in reported if F[f]["g"] < 0)], "QNRose": WORDS[sum(1 for f in reported if F[f]["g"] > 0.005)],
    "QNFlat": WORDS[sum(1 for f in reported if abs(F[f]["g"]) <= 0.005)], "QFlatFunds": ", ".join(f for f in reported if abs(F[f]["g"]) <= 0.005) or "none",
    "QNeverFallMin": r(min(abs(100 * (F[f]["T_next"] / F[f]["T_latest"] - 1)) for f in never), 0),
    "QNeverFallMax": r(max(abs(100 * (F[f]["T_next"] / F[f]["T_latest"] - 1)) for f in never), 0),
    "QFirstNextDate": longdate(min(n["date"] for n in nxt.values())), "QLastNextDate": longdate(max(n["date"] for n in nxt.values())),
    "QDeadline": longdate(Q["deadline"]), "QBaselineCutoff": longdate(Q["baseline_cutoff"]), "QFreezeDate": "22 October 2026",
    "QNReported": WORDS[len(Q["reported"])], "QNGatedReported": WORDS[sum(1 for f in Q["reported"] if groups[f] != "never")],
    "QNGated": WORDS[sum(1 for f in groups if groups[f] != "never")],
})
# the most and least deeply rationed next offers among the funds that rationed again
rationed_next = {f: F[f]["T_next"] / F[f]["A_next"] for f in reported if F[f]["T_next"] / F[f]["A_next"] > 1.005}
nums["QNRationedNext"] = WORDS[len(rationed_next)]; nums["QRationedNextFunds"] = ", ".join(rationed_next)
nums["QOmegaNextMax"] = r(max(rationed_next.values()), 2); nums["QOmegaNextMaxFund"] = max(rationed_next, key=rationed_next.get)
nums["QOmegaNextMin"] = r(min(rationed_next.values()), 2); nums["QOmegaNextMinFund"] = min(rationed_next, key=rationed_next.get)
# flow-group fall range (percent)
nums["QFlowFallMin"] = r(min(abs(100 * (F[f]["T_next"] / F[f]["T_latest"] - 1)) for f in flow), 0)
nums["QFlowFallMax"] = r(max(abs(100 * (F[f]["T_next"] / F[f]["T_latest"] - 1)) for f in flow), 0)
nums["QStockFallMaxFund"] = min(stock, key=lambda f: F[f]["g"]); nums["QStockFallMax"] = r(abs(100 * (F[nums["QStockFallMaxFund"]]["T_next"] / F[nums["QStockFallMaxFund"]]["T_latest"] - 1)), 0)

head = " & ".join(["Fund", "Group", H("2025 mean|requests (M)"), "Expiry", H("Requests|(M)"), H("Over-|subscr."),
                   "Expiry", H("Result|filed"), H("Requests|(M)"), H("Over-|subscr."),
                   H("Change|(\\%)"), H("Floor on requests|not carried (M)")])
pend_note = (f"\\multicolumn{{12}}{{@{{}}l}}{{\\footnotesize $^{{a}}$The fund's next window had not expired by {longdate(Q['deadline'])}; "
             f"its result is reported in an addendum when filed.}}\\\\" if pending else "")
w("q4", "\\begin{tabular}{llrlrrllrrrr}\\toprule\n & & & \\multicolumn{3}{c}{Latest offer with a result by 9 Oct.\\ 2026} & \\multicolumn{4}{c}{Next offer} & & \\\\ \\cmidrule(lr){4-6}\\cmidrule(lr){7-10}\n"
     + head + " \\\\ \\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n" + pend_note + "\\end{tabular}")
p1a_verdict = "met" if not nonneg_stock else "not met"
p1a_text = (f"{len(neg_stock)} of {len(stock)} reporting ({', '.join(neg_stock)})" + (f"; {', '.join(nonneg_stock)} {sgn(F[nonneg_stock[0]]['g'],3)}" if nonneg_stock else "")
            + (f"; {', '.join(pending_stock)} pending" if pending_stock else ""))
tests_rows = [
    ("P1(a): $g<0$ at every stock-dominated fund", p1a_text, p1a_verdict + (" (one fund pending)" if pending_stock else "")),
    ("P1(b): mean $g$, stock minus flow, negative", f"${sgn(p1b['observed_diff'],3)}$; exact one-sided permutation $p={r(p1b['p_one_sided'],3)}$ ({p1b['assignments']} assignments, minimum {r(p1b['attainable_min_p'],3)})", "not supported"),
    ("P2: floor on requests not carried $\\le 2\\times$ 2025 mean (stock-dominated)", f"{nums['QPTwoStockPass']} of {len(stock)} ({nums['QPTwoStockPassFunds']}); flow-dominated floors fell at all {nums['QPTwoFlowFell']} (no sign predicted)", "partly met"),
    ("P3: $\\Delta\\ln T_i=a+b\\,\\mathrm{StockShare}_i+c\\ln\\omega_i$, $b<0$", f"$b={sgn(p3['b_StockShare'],3)}$ (HC1 s.e.\\ {r(p3['se_HC1_b'],3)}, two-sided $p={r(p3['p_HC1_b_two_sided'],2)}$ on the normal reference; exact one-sided permutation $p={r(p3['perm_p_b_one_sided'],2)}$), $n={p3['n']}$, $R^2={r(p3['r2'],2)}$", "not supported"),
    ("P3: $c\\approx 0$ once StockShare is controlled", f"$c={sgn(p3['c_ln_omega'],3)}$ (HC1 s.e.\\ {r(p3['se_HC1_c'],3)}, $p={r(p3['p_HC1_c_two_sided'],2)}$)", "consistent"),
    ("Falsification clause: stock-dominated requests rise", "no reporting stock-dominated fund's requests rose" + (f" ({nums['QFlatFunds']} flat at {sgn(F[nonneg_stock[0]]['g'],3)})" if nonneg_stock else ""), "not triggered"),
]
w("q4tests", "\\begin{tabular}{>{\\raggedright\\arraybackslash}p{5.0cm}>{\\raggedright\\arraybackslash}p{8.2cm}l}\\toprule\nCommitted prediction & Result & Verdict \\\\ \\midrule\n" + "\n".join(f"{a} & {b} & {c} \\\\" for a, b, c in tests_rows) + "\n\\bottomrule\\end{tabular}")
nums["QVerdictPOneA"] = p1a_verdict; nums["QVerdictPOneB"] = "not supported"; nums["QVerdictPThree"] = "not supported"; nums["QVerdictFalsification"] = "not triggered"

# ---------------------------------------------------------------- compact regression exhibit (specs A, C'', C, D, D'')
def coef(spec, k):
    return G["specs"][spec]["coef"].get(k)


def cell(spec, k, show_p=True):
    v = coef(spec, k)
    if not v:
        return "--- & ---"
    s = f"{r(v['b'],3)} & ({r(v['se_cluster'],3)})"
    return s


SPECS = [("A_fundFE", "(A) Fund effects"), ("C2_fund_quarterFE_disclosure", "(B) Fund and quarter effects; exposure from 24 March 2026"),
         ("C_fund_quarterFE_headroom", "(C) Fund and quarter effects; exposure = 2026 cycle"),
         ("D2_allten_fund_quarterFE_disclosure", "(D) All ten funds, no twin discount; exposure from 24 March 2026"),
         ("D_allten_fund_quarterFE_cycle", "(E) All ten funds, no twin discount; exposure = 2026 cycle")]
REGS = [("twin_disc", "Twin discount to NAV (pp)"), ("straddle", "Window open on 24 March 2026"), ("post", "Window opened after 24 March 2026"),
        ("lowheadroom:straddle", "Low headroom $\\times$ open on 24 March"), ("lowheadroom:post", "Low headroom $\\times$ opened after 24 March"),
        ("lowheadroom:post2026", "Low headroom $\\times$ 2026 cycle")]
body = ["\\begin{tabular}{l" + "c" * len(SPECS) + "}\\toprule",
        "Regressor: coefficient (cluster s.e.) & " + " & ".join(f"{lab.split(')')[0]})" for _, lab in SPECS) + " \\\\ \\midrule"]
for k, lab in REGS:
    cells = []
    for spec, _ in SPECS:
        v = coef(spec, k)
        cells.append(H(f"{r(v['b'],3)}|({r(v['se_cluster'],3)})", pos="t") if v else "")
    body.append(f"{lab} & " + " & ".join(cells) + " \\\\ \\addlinespace[2pt]")
body.append("\\midrule")
body.append("Twin discount, $t$ (cluster) & " + " & ".join(f"{r(coef(s,'twin_disc')['t_cluster'],2) if coef(s,'twin_disc') else ''}" for s, _ in SPECS) + " \\\\")
body.append("Headroom interaction, $t$ (cluster) & " + " & ".join(f"{r((coef(s,'lowheadroom:post') or coef(s,'lowheadroom:post2026') or {}).get('t_cluster'),2)}" for s, _ in SPECS) + " \\\\")
body.append("Headroom interaction, wild-bootstrap $p$ & " + " & ".join(f"{r((coef(s,'lowheadroom:post') or coef(s,'lowheadroom:post2026') or {}).get('wcb_p'),3)}" for s, _ in SPECS) + " \\\\")
body.append("Quarter effects & " + " & ".join(f"{'no' if s == 'A_fundFE' else 'yes'}" for s, _ in SPECS) + " \\\\")   # one term for the quarter dummies (review r01, D6); defined in the article's text
body.append("Funds & " + " & ".join(f"{10 if s.startswith('D') else 6}" for s, _ in SPECS) + " \\\\")
body.append("Offers ($N$) & " + " & ".join(f"{G['specs'][s]['n']}" for s, _ in SPECS) + " \\\\")
body.append("$R^2$ & " + " & ".join(f"{r(G['specs'][s]['r2'],2)}" for s, _ in SPECS) + " \\\\")
body.append("\\bottomrule\\end{tabular}")
w("regressions_jpm", "\n".join(body))
nums["RegSpecList"] = "; ".join(lab for _, lab in SPECS)
nums["RegNSix"] = str(G["specs"]["A_fundFE"]["n"]); nums["RegNTen"] = str(G["specs"]["D_allten_fund_quarterFE_cycle"]["n"])
nums["HeadroomPostWCBp"] = r(coef("C2_fund_quarterFE_disclosure", "lowheadroom:post")["wcb_p"], 3)
nums["HeadroomCycleWCBp"] = r(coef("C_fund_quarterFE_headroom", "lowheadroom:post2026")["wcb_p"], 3)
nums["TwinDiscAse"] = r(coef("A_fundFE", "twin_disc")["se_cluster"], 3); nums["TwinDiscAwcb"] = r(coef("A_fundFE", "twin_disc")["wcb_p"], 3)
nums["TwinDiscAabsPct"] = r(100 * (math.exp(abs(coef("A_fundFE", "twin_disc")["b"])) - 1), 1)   # log points -> percent for the practitioner reader
nums["PostAse"] = r(coef("A_fundFE", "post")["se_cluster"], 2); nums["PostAwcb"] = r(coef("A_fundFE", "post")["wcb_p"], 3)
nums["LowHeadroomSixFunds"] = ", ".join(G["low_headroom_funds"])
# wild-bootstrap floors by cluster count (review r02, D12): the six-fund columns' floor is the v3 macro \WCBFloor (2/64); the ten-fund columns' is 2/1024
nums["WCBFloorTen"] = r(coef("D_allten_fund_quarterFE_cycle", "lowheadroom:post2026")["wcb_p_floor"], 3)
assert coef("D2_allten_fund_quarterFE_disclosure", "lowheadroom:post")["wcb_p_floor"] == coef("D_allten_fund_quarterFE_cycle", "lowheadroom:post2026")["wcb_p_floor"]

nums["DiscAvgQfourTwentyFiveAbs"] = r(abs(TD["avg_disc_by_avail_q"]["2025Q4"]), 1)
nums["DiscAvgQtwoTwentyFourAbs"] = r(abs(TD["avg_disc_by_avail_q"]["2024Q2"]), 1)

# ---------------------------------------------------------------- range of oversubscription across the rationed 2026-cycle offers (offer master)
OM = J("offer_master_v3.json")["offers"]
rationed26 = [o for o in OM if o.get("rationed") and o.get("scheduled_expiry", "") >= "2026-01-01" and o.get("tendered") and o.get("accepted")]
# cycle dating: the one offer scheduled for 2025-12-31 and extended into January keeps its 2025 cycle; it was not rationed, so the filter above is the 2026 cycle
assert all(o["scheduled_expiry"][:4] == "2026" for o in rationed26)
ovs26 = sorted(o["tendered"] / o["accepted"] for o in rationed26)
nums["NRationedTwentySix"] = WORDS.get(len(rationed26), str(len(rationed26)))
nums["OvsRationedMin"] = r(ovs26[0], 1); nums["OvsRationedMax"] = r(ovs26[-1], 1)
nums["FillRationedMinPct"] = r(100 / ovs26[-1], 0); nums["FillRationedMaxPct"] = r(100 / ovs26[0], 0)   # fill rate = 1/oversubscription

# ---------------------------------------------------------------- balance-sheet exhibit with dashes for untagged cells (same rows and window as the v3 table)
BS = J("balance_sheet_summary_v3.json")["rows"]
BS_ORDER = ["BCRED", "OCIC", "OTIC", "ASIF", "HLEND", "ADS", "GCRED", "OSCF", "FPCF", "PCAP"]
bs = sorted([x for x in BS if "2025-12-31" <= x["quarter_end"] <= "2026-06-30"], key=lambda x: (BS_ORDER.index(x["fund"]), x["quarter_end"]))
dash = lambda v, d: r(v, d) if v is not None else "---"
# (a) quarterly detail 2025Q4-2026Q2 -> online supplement
w("balance_quarterly_jpm", "\\begin{tabular}{llrrrrrrrr}\\toprule\n" + " & ".join(["Fund", H("Quarter|end"), H("Repurchases|paid"), H("Subscrip-|tions"), H("Net equity|flow"), H("Investment|purchases"), H("Dispositions|\\& repayments"), "Cash", H("Debt/|NA"), H("Undrawn|capacity")]) + " \\\\ \\midrule\n"
  + "\n".join(f"{x['fund']} & {x['quarter_end']} & {dash(x['repurchases_pct_na'],1)} & {dash(x['issuance_pct_na'],1)} & {dash(x['net_equity_flow_pct_na'],1)} & {dash(x['investment_purchases_pct_na'],1)} & {dash(x['investment_proceeds_pct_na'],1)} & {dash(x['cash_pct_na'],1)} & {dash(x['debt_to_na'],2)} & {dash(x['undrawn_pct_na'],1)} \\\\" for x in bs)
  + "\n\\bottomrule\\end{tabular}")
# (b) article exhibit: the comparisons the text makes, with their baselines (June 2025 -> June 2026 for stocks; 2025 quarterly average ->
#     2026H1 quarterly average for flows; the two 2026 settlement quarters of repurchases paid)
import statistics as _st
byq = {(x["fund"], x["quarter_end"]): x for x in BS}
def _avg(f, key, lo, hi):
    v = [x[key] for x in BS if x["fund"] == f and lo <= x["quarter_end"] <= hi and x[key] is not None]
    return _st.mean(v) if v else None
def _q(f, q, key):
    return byq.get((f, q), {}).get(key)
yoy_rows = []; stock_rows = []
for f in BS_ORDER:
    na26 = _q(f, "2026-06-30", "net_assets")
    yoy_rows.append(" & ".join([f, dash(na26 / 1e9 if na26 is not None else None, 1),
        dash(_q(f, "2025-06-30", "issuance_pct_na"), 1), dash(_q(f, "2026-06-30", "issuance_pct_na"), 1),
        dash(_avg(f, "investment_purchases_pct_na", "2025-03-31", "2025-12-31"), 1), dash(_avg(f, "investment_purchases_pct_na", "2026-03-31", "2026-06-30"), 1),
        dash(_avg(f, "investment_proceeds_pct_na", "2025-03-31", "2025-12-31"), 1), dash(_avg(f, "investment_proceeds_pct_na", "2026-03-31", "2026-06-30"), 1),
        dash(_q(f, "2026-03-31", "repurchases_pct_na"), 1), dash(_q(f, "2026-06-30", "repurchases_pct_na"), 1)]) + " \\\\")
    stock_rows.append(" & ".join([f,
        dash(_q(f, "2025-06-30", "cash_pct_na"), 1), dash(_q(f, "2026-06-30", "cash_pct_na"), 1),
        dash(_q(f, "2025-06-30", "debt_to_na"), 2), dash(_q(f, "2026-06-30", "debt_to_na"), 2),
        dash(_q(f, "2025-06-30", "undrawn_pct_na"), 1), dash(_q(f, "2026-06-30", "undrawn_pct_na"), 1)]) + " \\\\")
    pm25, pm26 = _avg(f, "investment_purchases_pct_na", "2025-03-31", "2025-12-31"), _avg(f, "investment_purchases_pct_na", "2026-03-31", "2026-06-30")
    assert r(pm25, 1) == nums.get(f"PurMean25{f}", r(pm25, 1)), f  # same quantity as the v3 macro where it exists (checked below against numbers_v3)
# the dispositions averages are the v3 macros \DisMean25*/\DisMean26* (make_tables_v3.py: 2025 quarters; quarters from 2026-03-31), now shown in the exhibit (review r01, E16)
_v3 = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}", (BASE / "paper" / "tex" / "tables_v3" / "numbers_v3.tex").read_text()))
_D2L = str.maketrans("0123456789", "ZABCDEFGHI")
for f in BS_ORDER:   # every Panel-A average must equal the v3 prose macro of the same quantity (\PurMean25*, \PurMean26*, \DisMean25*, \DisMean26*)
    for key, lab in (("investment_purchases_pct_na", "PurMean"), ("investment_proceeds_pct_na", "DisMean")):
        for lo, hi, yr in (("2025-03-31", "2025-12-31", "25"), ("2026-03-31", "2026-06-30", "26")):
            k = f"{lab}{yr}{f}".translate(_D2L)
            if k in _v3: assert _v3[k] == r(_avg(f, key, lo, hi), 1), (k, _v3[k], r(_avg(f, key, lo, hi), 1))
yhead = " & ".join(["Fund", H("Jun 2026|(\\$bn)"), H("Jun 2025|qtr"), H("Jun 2026|qtr"), H("2025|avg"), H("2026H1|avg"), H("2025|avg"), H("2026H1|avg"), H("Mar 2026|qtr"), H("Jun 2026|qtr")])
shead = " & ".join(["Fund", H("Jun|2025"), H("Jun|2026"), H("Jun|2025"), H("Jun|2026"), H("Jun|2025"), H("Jun|2026")])
w("balance_jpm", "\\begin{tabular}{l@{\\hspace{10pt}}r@{\\hspace{10pt}}rr@{\\hspace{10pt}}rr@{\\hspace{10pt}}rr@{\\hspace{10pt}}rr}\\toprule\n\\multicolumn{10}{@{}l}{\\emph{Panel A. Net assets and flows}} \\\\ \\addlinespace[2pt]\n"
  + " & \\multicolumn{1}{c}{Net assets} & \\multicolumn{2}{c}{Subscriptions} & \\multicolumn{2}{c}{" + H("Investment|purchases") + "} & \\multicolumn{2}{c}{" + H("Dispositions \\&|repayments") + "} & \\multicolumn{2}{c}{" + H("Repurchases|paid") + "} \\\\\n"
  + "\\cmidrule(lr){2-2}\\cmidrule(lr){3-4}\\cmidrule(lr){5-6}\\cmidrule(lr){7-8}\\cmidrule(lr){9-10}\n" + yhead + " \\\\ \\midrule\n" + "\n".join(yoy_rows) + "\n\\bottomrule\\end{tabular}")
w("balance_stocks_jpm", "\\begin{tabular}{l@{\\hspace{10pt}}rr@{\\hspace{10pt}}rr@{\\hspace{10pt}}rr}\\toprule\n\\multicolumn{7}{@{}l}{\\emph{Panel B. Quarter-end stocks}} \\\\ \\addlinespace[2pt]\n"
  + " & \\multicolumn{2}{c}{Cash} & \\multicolumn{2}{c}{Debt/NA} & \\multicolumn{2}{c}{" + H("Undrawn credit|capacity") + "} \\\\\n"
  + "\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\\cmidrule(lr){6-7}\n" + shead + " \\\\ \\midrule\n" + "\n".join(stock_rows) + "\n\\bottomrule\\end{tabular}")
# total net assets at June 2026 (the article's opening paragraph) is the sum of Panel A's first column: same rows, same field as the v3 macro \TotalNetAssets
_na26 = [x["net_assets"] for x in BS if x["quarter_end"] == "2026-06-30"]
nums["TotalNetAssetsJPM"] = r(sum(_na26) / 1e9, 0); assert len(_na26) == 10
assert _v3["TotalNetAssets"] == nums["TotalNetAssetsJPM"], (_v3["TotalNetAssets"], nums["TotalNetAssetsJPM"])
# net investment (purchases less dispositions and repayments) in 2026Q2: count of funds where it is negative (review r01, A4 "give the count")
_ni = [x for x in BS if x["quarter_end"] == "2026-06-30" and x.get("net_investment") is not None]
nums["NNetInvNegQtwo"] = WORDS[sum(1 for x in _ni if x["net_investment"] < 0)]; nums["NNetInvQtwoFunds"] = WORDS[len(_ni)]
# June-2026 issuance range across funds (the "issuance stopped" sentence is replaced by the measured range)
iss26 = [x["issuance_pct_na"] for x in BS if x["quarter_end"] == "2026-06-30" and x["issuance_pct_na"] is not None]
nums["IssJunTwentySixMin"] = r(min(iss26), 1); nums["IssJunTwentySixMax"] = r(max(iss26), 1); nums["NIssJunTwentySix"] = WORDS[len(iss26)]
iss25 = [x["issuance_pct_na"] for x in BS if x["quarter_end"] == "2025-06-30" and x["issuance_pct_na"] is not None]
nums["IssJunTwentyFiveMin"] = r(min(iss25), 1); nums["IssJunTwentyFiveMax"] = r(max(iss25), 1)
# PCAP leverage corroboration (code/pcap_leverage_check.py -> results/pcap_leverage_check.json)
PL = J("pcap_leverage_check.json")["derived"]
nums["PCAPDeltaDebtBn"] = r(PL["delta_long_term_debt"] / 1e9, 2); nums["PCAPDeltaLiabBn"] = r(PL["delta_total_liabilities"] / 1e9, 2)
nums["PCAPDeltaAssetsBn"] = r(PL["delta_total_assets"] / 1e9, 2); nums["PCAPDeltaNABn"] = r(PL["delta_net_assets"] / 1e9, 2)
nums["PCAPCovQone"] = r(PL["asset_coverage_q1"], 2); nums["PCAPCovQtwo"] = r(PL["asset_coverage_q2"], 2)
nums["PCAPDebtAssumedMn"] = r(PL["debt_assumed_noncash_ytd_jun2026"] / 1e6, 0)
# leverage and cash changes over the year to June 2026 (the base period the prose uses), from the same rows
byq = {(x["fund"], x["quarter_end"]): x for x in BS}
lev_up = [f for f in BS_ORDER if byq[(f, "2026-06-30")]["debt_to_na"] > byq[(f, "2025-06-30")]["debt_to_na"]]
lev_dn = [f for f in BS_ORDER if byq[(f, "2026-06-30")]["debt_to_na"] <= byq[(f, "2025-06-30")]["debt_to_na"]]
nums["NLevUpYear"] = WORDS[len(lev_up)]; nums["LevDownFunds"] = ", ".join(lev_dn)
cash_pairs = {f: (byq[(f, "2025-06-30")].get("cash_pct_na"), byq[(f, "2026-06-30")].get("cash_pct_na")) for f in BS_ORDER}
cash_pairs = {f: v for f, v in cash_pairs.items() if v[0] is not None and v[1] is not None}
nums["NCashYearFunds"] = WORDS[len(cash_pairs)]; nums["NCashFellYear"] = WORDS[sum(1 for a, b in cash_pairs.values() if b < a)]; nums["NCashRoseYear"] = WORDS[sum(1 for a, b in cash_pairs.values() if b > a)]
nums["CashFellYearFunds"] = ", ".join(f for f, (a, b) in cash_pairs.items() if b < a); nums["CashRoseYearFunds"] = ", ".join(f for f, (a, b) in cash_pairs.items() if b > a)
# PCAP's leverage jump 2026Q1 -> Q2 (flagged by a reviewer as implausible): report the two values so the text can name it
nums["LevPCAPQoneTwentySix"] = r(byq[("PCAP", "2026-03-31")]["debt_to_na"], 2); nums["LevPCAPQtwoTwentySix"] = r(byq[("PCAP", "2026-06-30")]["debt_to_na"], 2)

# ---------------------------------------------------------------- misc macros requested by the second cross-review
A3 = J("m2_analysis_v3.json")
nums["HThreeContrastAbs"] = r(abs(A3["h3_first_to_second_2026_offer"]["contrast"]), 2)
rates26 = sorted(o["tendered_pct_basis"] for o in OM if o.get("tendered") is not None and (o.get("scheduled_expiry") or o["expiry"]) >= "2026-01-01" and o.get("tendered_pct_basis") is not None)
nums["RateTwentySixMedian"] = r(_st.median(rates26), 1); nums["RateTwentySixMedianN"] = str(len(rates26))

# ---------------------------------------------------------------- macros added for the JPM full-read review series, round 1 (2026-11-28)
D2L = str.maketrans("0123456789", "ZABCDEFGHI")   # same digit-to-letter map as make_tables_v3.py (LaTeX macro names cannot contain digits)
# (a) absolute percent changes in gross requests between consecutive offers, so that prose can say "fell N percent" (review r01, C16);
#     same transitions and the same rounding as the signed v3 macros \G<fund><yyyymm>
for t in A3["transitions"]:
    if t["to_expiry"] >= "2025-12-01":
        nums[f"Gabs{t['fund']}{t['to_expiry'][:7].replace('-', '')}".translate(D2L)] = r(abs(100 * (t["to_tendered"] / t["from_tendered"] - 1)), 0)
# (b) HPS's June 2026 gross requests in millions of shares: the denominator of \CoxQueueShare (Cox Capital's 550,000-share offer, 8-K of 27 July 2026)
_hj = [o for o in OM if o["fund"] == "HLEND" and (o.get("scheduled_expiry") or o["expiry"])[:7] == "2026-06" and o.get("tendered")]
assert len(_hj) == 1; nums["HLENDJuneTenderedM"] = mn(_hj[0]["tendered"])
FFJ = J("filing_facts_v3.json"); assert r(100 * FFJ["HLEND_8K_20260727"]["cox_shares"] / _hj[0]["tendered"], 1) == "0.8"   # must equal the v3 macro \CoxQueueShare
# (c) Blackstone's enlarged March-2026 cap as a word, for "from five to seven percent" (review r01, C16; SC TO-I/A of 2 March 2026)
nums["BCREDUpsizeWord"] = WORDS[int(FFJ["BCRED_SCTOIA_20260302"]["cap_upsized_pct"])]
# (d) the two zero-tender offers named (review r01, D9): fund, scheduled expiry; one of them (Golub's) is among the six funds with a listed twin
_zt = sorted([o for o in OM if o.get("zero_tender")], key=lambda o: o.get("scheduled_expiry") or o["expiry"])
FUNDNAME = {"BCRED": "Blackstone", "OCIC": "Blue Owl Credit Income", "OTIC": "Blue Owl Technology Income", "ADS": "Apollo", "HLEND": "HPS", "ASIF": "Ares",
            "OSCF": "Oaktree", "FPCF": "Fidelity", "GCRED": "Golub", "PCAP": "Nuveen Churchill"}
nums["ZeroTenderOffersText"] = " and ".join(f"{FUNDNAME[o['fund']]}'s offer expiring {longdate(o.get('scheduled_expiry') or o['expiry'])}" for o in _zt)
nums["ZeroTenderTwinFunds"] = ", ".join(FUNDNAME[o["fund"]] for o in _zt if o["fund"] in {"BCRED", "OCIC", "OTIC", "ASIF", "GCRED", "OSCF"}) or "none"
nums["NZeroTenderTwin"] = WORDS[sum(1 for o in _zt if o["fund"] in {"BCRED", "OCIC", "OTIC", "ASIF", "GCRED", "OSCF"})]
# (e) the preliminary amendments filed before the pre-registration freeze (22 October 2026) for the nine offers then open (review r01, E23 / MUST-FIX 7):
#     result filings linked to those offers in the offer master with a filing date on or before the freeze and no tendered count
_open = [o for o in OM if o["commencement"] >= "2026-07-15" and o.get("tendered") is None]
assert len(_open) == 9, len(_open)
_prelim = sorted([(rf["filing_date"], o["fund"], rf.get("pct_requested")) for o in _open for rf in o.get("result_filings", []) if rf["filing_date"] <= "2026-10-22"])
nums["NPrelimBeforeFreeze"] = WORDS[len(_prelim)]
nums["PrelimBeforeFreezeFunds"] = ", ".join(FUNDNAME[f] for _, f, _ in _prelim)
for d_, f_, p_ in _prelim:
    nums[f"PrelimDate{f_}"] = longdate(d_)
# the statements those amendments made are quoted in the text from the filings (m2_tender_panel_v3.json evidence): BCRED 3 Sep "will fulfill repurchase requests
# representing 5% of shares outstanding"; FPCF 8 Sep "fulfilling all repurchase requests"; OSCF 16 Sep "tender requests for approximately 3.8% of shares"
# the statements those amendments made, read on EDGAR 2026-11-28 (accessions 0001213900-26-096935, 0001193125-26-384555, 0001193125-26-392291):
#   BCRED 3 Sep: "Overall repurchase requests in Q3 were an estimated $4.3 billion, representing approximately 10% of shares outstanding" and
#   "BCRED will fulfill repurchase requests representing 5% of shares outstanding" (the monitor parsed the 5, not the 10; the 10 is in no results JSON and is not used);
#   FPCF 8 Sep: "fulfilling all repurchase requests this quarter, which are estimated to be approximately 2.5% of shares outstanding";
#   OSCF 16 Sep: "approximately 7.2 million of Shares, or 3.8% of the outstanding Shares ... were validly tendered"; "100% of tender requests will be honored in full".
nums["OSCFPrelimReqPct"] = r(next(p_ for _, f_, p_ in _prelim if f_ == "OSCF"), 1)
nums["FPCFPrelimReqPct"] = r(next(p_ for _, f_, p_ in _prelim if f_ == "FPCF"), 1)
assert {f_ for _, f_, _ in _prelim} == {"BCRED", "FPCF", "OSCF"}, _prelim

# ---------------------------------------------------------------- share-weighted timing of the first-window rise (reviewer: count of windows vs shares)
done = [o for o in OM if o.get("tendered") is not None]
sch = lambda o: o.get("scheduled_expiry") or o["expiry"]
inc = {}
for f in sorted({o["fund"] for o in done}):
    seq = sorted([o for o in done if o["fund"] == f], key=sch)
    last25 = [o for o in seq if sch(o) < "2026-01-01"][-1]; first26 = [o for o in seq if sch(o) >= "2026-01-01"][0]
    inc[f] = (first26["tendered"] - last25["tendered"], sch(first26))
tot = sum(v[0] for v in inc.values()); after = sum(v[0] for v in inc.values() if v[1] > "2026-03-24")
nums["ShareRiseAfterDisclosurePct"] = r(100 * after / tot, 0)
nums["ShareRiseBlueOwlPct"] = r(100 * (inc["OCIC"][0] + inc["OTIC"][0]) / tot, 0)
nums["NFirstWindowsClosedAfter"] = WORDS[sum(1 for v in inc.values() if v[1] > "2026-03-24")]

# ---------------------------------------------------------------- BREIT peak month in words (the earlier macro prints the ISO month)
RE = J("reit_history_v3.json")
peak_month = max(RE["monthly"].items(), key=lambda kv: kv[1]["requests_nav_pct"])[0]
nums["BREITPeakMonthLong"] = dt.date.fromisoformat(peak_month + "-01").strftime("%B %Y")

# ---------------------------------------------------------------- macros added for the full-read review series, round 2 (2026-11-28)
# (a) which XBRL element each fund's balance-sheet series actually uses (review r02, MUST-FIX 7 / D15 and Exhibit S12 row D14). The collector
#     (code/collect_balance_sheet_xbrl.py) takes, for each series, the FIRST element of its priority list that the filer tags in any 10-Q/10-K;
#     results/balance_sheet_v3.json keeps that element under "concept" for every value. The lists are read here from the stored concepts, not retyped.
BSX = J("balance_sheet_v3.json")["panel"]
def _concepts(field, since="2025-06-30"):
    out = {}
    for f in BS_ORDER:
        cs = {v[field]["concept"].split(":")[1] for q, v in BSX[f].items() if field in v and q >= since}
        assert len(cs) <= 1, (f, field, cs)   # one element per fund and series over the comparison window
        out[f] = cs.pop() if cs else None
    return out
_cash, _debt, _undrawn, _rep = _concepts("cash"), _concepts("debt"), _concepts("undrawn_capacity"), _concepts("repurchases_paid")
def _funds_with(d, concept):
    return ", ".join(FUNDNAME[f] for f in BS_ORDER if d[f] == concept) or "none"
nums["CashConceptCarryingFunds"] = _funds_with(_cash, "CashAndCashEquivalentsAtCarryingValue"); nums["NCashConceptCarrying"] = WORDS[sum(1 for f in BS_ORDER if _cash[f] == "CashAndCashEquivalentsAtCarryingValue")]
nums["CashConceptCashFunds"] = _funds_with(_cash, "Cash"); nums["CashConceptRestrictedFunds"] = _funds_with(_cash, "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents")
nums["CashConceptNoneFunds"] = ", ".join(FUNDNAME[f] for f in BS_ORDER if _cash[f] is None) or "none"   # = no cash value in the series from 2025-06-30 on (OTIC: tagged Cash through 2024-09-30; see round-3 block below), NOT "tags no cash element"
assert set(_cash.values()) <= {"CashAndCashEquivalentsAtCarryingValue", "Cash", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents", None}, _cash
nums["DebtConceptCombinedFunds"] = _funds_with(_debt, "DebtLongtermAndShorttermCombinedAmount"); nums["DebtConceptLongTermFunds"] = _funds_with(_debt, "LongTermDebt")
assert set(_debt.values()) <= {"DebtLongtermAndShorttermCombinedAmount", "LongTermDebt"}, _debt
nums["UndrawnConceptFunds"] = _funds_with(_undrawn, "LineOfCreditFacilityRemainingBorrowingCapacity"); nums["NUndrawnFunds"] = WORDS[sum(1 for f in BS_ORDER if _undrawn[f])]
nums["NUndrawnNoneFunds"] = WORDS[sum(1 for f in BS_ORDER if not _undrawn[f])]   # funds with no borrowing-capacity element in the collector's list (a dash in Exhibits 7 and S11)
assert set(_undrawn.values()) <= {"LineOfCreditFacilityRemainingBorrowingCapacity", None}, _undrawn
nums["RepurchasesNoneFunds"] = ", ".join(FUNDNAME[f] for f in BS_ORDER if _rep[f] is None) or "none"
assert set(_rep.values()) <= {"PaymentsForRepurchaseOfCommonStock", None}, _rep
# the six funds with a cash fact at the 2026 quarter-ends (the text's "\NCashFundsTwentySix funds whose statements tag a cash fact"), by name,
# and whether the one restricted-cash filer is among them
_c26 = sorted({x["fund"] for x in BS if x["quarter_end"] >= "2026-01-01" and x.get("cash_pct_na") is not None}, key=BS_ORDER.index)
nums["CashFundsTwentySixNames"] = ", ".join(FUNDNAME[f] for f in _c26); assert WORDS[len(_c26)] == _v3["NCashFundsTwentySix"], (_c26, _v3["NCashFundsTwentySix"])
assert "OCIC" in _c26 and _cash["OCIC"] == "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"
# undrawn capacity relative to net assets, June 2025 -> June 2026: the count that rose (the text's "five of the six funds reporting it"), from the same rows
_und = {f: (byq[(f, "2025-06-30")].get("undrawn_pct_na"), byq[(f, "2026-06-30")].get("undrawn_pct_na")) for f in BS_ORDER}
_und = {f: v for f, v in _und.items() if v[0] is not None and v[1] is not None}
nums["NUndrawnYearFunds"] = WORDS[len(_und)]; nums["NUndrawnRoseYear"] = WORDS[sum(1 for a, b in _und.values() if b > a)]
# ---------------------------------------------------------------- macros added for the full-read review series, round 3 (2026-11-28)
def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else "none"
# (a) where the cash series ends (review r03, MUST-FIX 3 / D2). The collector reads ONE cash element per fund (the first of its list that the fund
#     ever tagged), so a fund that later tags cash under another element of the same list is not followed. From the frozen panel: the last
#     quarter-end with a cash value per fund; the funds with a value at June 2025 and none at June 2026; the fund with none at June 2025.
#     WHY the series ends is a filing fact read on EDGAR (XBRL companyfacts, 2026-11-28; recorded in the response log, round 3, not in any results
#     JSON): HLEND and GCRED tag CashAndCashEquivalentsAtCarryingValue through 2025-09-30 and, from 2025-12-31, Cash (HLEND) and/or
#     CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents (both); PCAP the same with 2025-06-30 as the last date; OTIC tags Cash through
#     2024-09-30 and the restricted-cash-inclusive element at every quarter-end. All four therefore tag cash under an element of the collector's list
#     at every 2025-26 quarter-end. Results frozen: no refill here (AUTHOR DECISION).
_cash_last = {f: max((q for q, v in BSX[f].items() if "cash" in v), default=None) for f in BS_ORDER}
_cash_j25 = [f for f in BS_ORDER if byq[(f, "2025-06-30")].get("cash_pct_na") is not None]
nums["NCashFundsJunTwentyFive"] = WORDS[len(_cash_j25)]
_ended = [f for f in _cash_j25 if byq[(f, "2026-06-30")].get("cash_pct_na") is None]
nums["CashSeriesEndedFunds"] = _and(FUNDNAME[f] for f in _ended)
nums["CashSeriesNoneJunTwentyFiveFunds"] = _and(FUNDNAME[f] for f in BS_ORDER if f not in _cash_j25)
_gap = [f for f in BS_ORDER if _cash_last[f] is not None and _cash_last[f] < "2026-06-30"]
assert set(_gap) == set(_ended) | {f for f in BS_ORDER if f not in _cash_j25}, (_gap, _ended)
for f in _gap:   # the summary rows (Exhibits 7 and S11) end where the panel ends
    assert all(byq[(f, q)].get("cash_pct_na") is None for q in ("2025-12-31", "2026-03-31", "2026-06-30") if q > _cash_last[f]), f
_by_last = {}
for f in _gap:
    _by_last.setdefault(_cash_last[f], []).append(f)
nums["CashSeriesEndText"] = _and(f"{dt.date.fromisoformat(q).strftime('%B %Y')} for {_and(FUNDNAME[f] for f in fs)}" for q, fs in sorted(_by_last.items(), reverse=True))
nums["NCashSeriesGapFunds"] = WORDS[len(_gap)]
assert _c26 == [f for f in BS_ORDER if f not in _gap], (_c26, _gap)
# (b) the Blackstone result amendment that reports the April 2026 payment for the March offer (review r03, D9: the dollar figure's source named once)
_m_paid = re.search(r"filed (\d{4}-\d{2}-\d{2})", FFJ["BCRED_SCTOIA_20260501"]["source"]); assert _m_paid
nums["BCREDPaidFilingDate"] = longdate(_m_paid.group(1))
# (c) the sample criterion as the data satisfy it (review r03, MUST-FIX 6 / D6): every offer opened from the fourth quarter of 2023; the earliest
#     commencement in the record, and Golub's first offer (opened in that quarter, expiring after every other fund's first). EDGAR submissions read
#     2026-11-28 (response log, round 3): no fund filed an SC TO-I in October 2023; Golub's and Ares's first-ever SC TO-I are the ones in the record.
_first = {}
for o in OM:
    if o["fund"] not in _first or o["commencement"] < _first[o["fund"]]["commencement"]:
        _first[o["fund"]] = o
assert all(v["commencement"][:7] in ("2023-11", "2023-12") for v in _first.values()), {k: v["commencement"] for k, v in _first.items()}
nums["FirstCommenceDate"] = longdate(min(v["commencement"] for v in _first.values()))
nums["GCREDFirstCommenceDate"] = longdate(_first["GCRED"]["commencement"]); nums["GCREDFirstExpiryDate"] = longdate(_first["GCRED"]["expiry"])
assert _first["GCRED"]["expiry"] == max(v["expiry"] for v in _first.values()), "Golub's first expiry is no longer the latest first expiry"
# (d) the schedule-of-investments comparison date in words (review r03, D10): the v3 macro \SOILastQ is an ISO month
nums["SOILastQLong"] = dt.date.fromisoformat(_v3["SOILastQ"] + "-01").strftime("%B %Y")

# (b) the pre-registration's recorded digest (review r02, MUST-FIX 3): the status line of the frozen plan records the SHA-256 of the frozen text
#     (with the status line itself removed). Read from the deposited file, never typed; dated amendments appended after the freeze mean the digest
#     of the deposited file as a whole differs, which the supplement says. No third-party timestamp exists (author decision pending).
_prereg_path = next(p for p in (BASE / "replication" / "preregistration" / "PREREG_Q4_2026.md", BASE / "preregistration" / "PREREG_Q4_2026.md") if p.exists())   # project layout, or the replication repository's
_prereg = _prereg_path.read_text()
_m = re.search(r"\*\*Status: FROZEN (\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) KST .*?SHA-256 of this file with this status line removed: `([0-9a-f]{64})`", _prereg)
assert _m, "pre-registration status line not found"
assert longdate(_m.group(1)) == nums["QFreezeDate"], (_m.group(1), nums["QFreezeDate"])
nums["PreregSHA"] = _m.group(3); nums["PreregSHAShort"] = _m.group(3)[:12]; nums["PreregFreezeTime"] = _m.group(2)
# (c) the number of share-issuance-convention 10-Qs read for the subscription sentence is not a results quantity; the accessions are recorded in the
#     response log (paper/reviews/jpm_series_2026-11-27/FOCUS_RESPONSE_LOG.md, round 2, MUST-FIX 8 / D2), not here.

# ---------------------------------------------------------------- macros added for the full-read review series, round 5 (2026-11-28)
# (a) every opening cap in the record is five percent (review r05, MUST-FIX 4 / D5 / E6): cap_pct is the percentage the commencement filing states
#     ("represent approximately 5% of the outstanding Shares"; Blue Owl 2023-25: "the value of 5.00% of the aggregate number of ... Shares outstanding").
#     The headroom variable (D10) subtracts five percent from every fund's last 2025-cycle request rate, which is therefore the right numerator for all ten.
assert all(o.get("cap_pct") == 5.0 for o in OM), sorted({(o["fund"], o["commencement"], o.get("cap_pct")) for o in OM if o.get("cap_pct") != 5.0})
nums["NCapFivePct"] = str(len(OM)); assert nums["NCapFivePct"] == _v3["NCommence"], (nums["NCapFivePct"], _v3["NCommence"])
# (b) offers filled above the opening cap (review r05, MUST-FIX 1, 2 / D1, D2 / E48): the offer master's 'upsized' flag (result-filing wording, or
#     accepted shares more than one percent above the commencement cap). Every one was filled in full. Legal form, read from the cached filings on
#     2026-11-28 (results/filings_cache): ASIF final of 2025-12-29 ("the Fund reserved the right ... to purchase additional outstanding Shares representing
#     up to 2.0% of the Fund's outstanding Shares without amending or extending the Offer as permitted by Rule 13e-4(f)(1)"; "accepted for purchase 100%");
#     OCIC final of 2026-01-29 ("The number of Shares validly tendered and not withdrawn exceeded the maximum ... Pursuant to Rule 13e-4(f)(1)(ii) ... the
#     Company purchased all"); BCRED amendment of 2026-03-02 ("upsize the offer to 7% of shares, the maximum amount permitted without changing the terms");
#     OSCF amendment of 2026-03-27 ("exercised its ability to purchase up to an additional 2.0% ... as permitted by Rule 13e-4(f)(1)"); OTIC amendment
#     No. 1 of 2025-12-23 (accession 0001628280-25-058787; in results/offer_filings_index.json) "increased to 65,771,325" shares and "extended until ...
#     January 8, 2026". 17 CFR 240.13e-4(f)(1) (read 2026-11-28 on eCFR, title 17 as of 2026-11-01, and re-read with the five cached filings in the
#     round-5 completion pass of 2026-11-28 08:xx KST): acceptance of "an additional amount of securities not to exceed two percent of the class
#     ... shall not be deemed to be an increase". So four of the five lie within that allowance (excess over the cap <= 2 percent of the fund's own
#     denominator) and one (OTIC) needed a formal amendment; the arithmetic below checks the classification against the offer master.
_above = sorted([o for o in OM if o.get("upsized")], key=lambda o: (o.get("scheduled_expiry") or o["expiry"], o["fund"]))
assert [(o["fund"], o.get("scheduled_expiry") or o["expiry"]) for o in _above] == [("ASIF", "2025-12-19"), ("OCIC", "2025-12-31"), ("OTIC", "2025-12-31"), ("BCRED", "2026-03-02"), ("OSCF", "2026-03-16")], _above
assert all(o["full_fill"] and o["accepted"] > o["cap_shares"] and o["fill_rate"] == 1.0 for o in _above)
nums["NAboveCap"] = WORDS[len(_above)]
_excess = {o["fund"]: 100 * (o["accepted"] - o["cap_shares"]) / o["shares_outstanding_basis"] for o in _above}
_within = [f for f, e in _excess.items() if e <= 2.0]; _amend = [f for f, e in _excess.items() if e > 2.0]
assert sorted(_within) == ["ASIF", "BCRED", "OCIC", "OSCF"] and _amend == ["OTIC"], _excess
nums["NAboveCapWithinTwoPct"] = WORDS[len(_within)]; nums["AboveCapByAmendmentFund"] = _and(FUNDNAME[f] for f in _amend)
_by_month = {}
for o in _above:
    _by_month.setdefault(dt.date.fromisoformat(o.get("scheduled_expiry") or o["expiry"]).strftime("%B %Y"), []).append(o["fund"])
def _poss(fs):
    fs = list(fs)
    if set(fs) >= {"OCIC", "OTIC"}:
        rest = [FUNDNAME[f] + "'s" for f in fs if f not in ("OCIC", "OTIC")]
        return _and(rest + ["both Blue Owl funds'"])
    return _and(FUNDNAME[f] + "'s" for f in fs)
nums["AboveCapOffersText"] = _and(f"{_poss(fs)} of {m}" for m, fs in _by_month.items())   # "Ares's and both Blue Owl funds' of December 2025 and Blackstone's and Oaktree's of March 2026"
nums["AboveCapOffersShort"] = "; ".join(f"{', '.join(fs)}, {m}" for m, fs in _by_month.items())   # for the Exhibit 1 note: "ASIF, OCIC, OTIC, December 2025; BCRED, OSCF, March 2026"
# above-cap offers by cycle (scheduled expiry year): three in the 2025 cycles (the December 2025 offers named in the introduction), two in the
# 2026 cycles (the conclusion's "enlarged offers" of March 2026) — review r05 round completion, 2026-11-28 (literal counts in the prose replaced)
_by_cycle = {}
for o in _above:
    _by_cycle.setdefault((o.get("scheduled_expiry") or o["expiry"])[:4], []).append(o["fund"])
assert sorted(_by_cycle["2025"]) == ["ASIF", "OCIC", "OTIC"] and sorted(_by_cycle["2026"]) == ["BCRED", "OSCF"], _by_cycle
nums["NAboveCapTwentyFiveCycle"] = WORDS[len(_by_cycle["2025"])]; nums["NAboveCapTwentySixCycle"] = WORDS[len(_by_cycle["2026"])]
# the OTIC amendment date, from the filings index: the one SC TO-I/A between the commencement and the result filing of the extended offer
_otic = next(o for o in _above if o["fund"] == "OTIC"); FIDX = J("offer_filings_index.json")
_amd = [x for x in FIDX["OTIC"] if x["form"] == "SC TO-I/A" and _otic["commencement"] < x["date"] < _otic["final_filing"]]
assert len(_amd) == 1 and _amd[0]["accession"] == "0001628280-25-058787", _amd
nums["OTICDecAmendDate"] = longdate(_amd[0]["date"])
# the change in gross requests into the window after each above-cap offer (the accommodation evidence of the article's queue section and Sponsors
# paragraph): the same transitions as the v3 \G<fund><yyyymm> macros; four rose, one fell
_nxt = {}
for o in _above:
    t_ = [t for t in A3["transitions"] if t["fund"] == o["fund"] and t["from_expiry"] == o["expiry"]]
    assert len(t_) == 1, (o["fund"], o["expiry"]); _nxt[o["fund"]] = t_[0]
    assert _v3[f"G{o['fund']}{t_[0]['to_expiry'][:7].replace('-', '')}".translate(D2L)] == r(100 * (t_[0]["to_tendered"] / t_[0]["from_tendered"] - 1), 0), o["fund"]
nums["NAboveCapNextRose"] = WORDS[sum(1 for t in _nxt.values() if t["to_tendered"] > t["from_tendered"])]
nums["NAboveCapNextFell"] = WORDS[sum(1 for t in _nxt.values() if t["to_tendered"] < t["from_tendered"])]
assert nums["NAboveCapNextRose"] == "four" and nums["NAboveCapNextFell"] == "one" and _nxt["OSCF"]["to_tendered"] < _nxt["OSCF"]["from_tendered"]
# (c) debt relative to net assets, June 2025 -> June 2026, at the three funds that never rationed (review r05, C4: "rationed or not" varied in the
#     Allocators paragraph); never-rationed = no rationed offer in the record
_never = [f for f in BS_ORDER if not any(o.get("rationed") for o in OM if o["fund"] == f)]
assert sorted(_never) == ["FPCF", "OSCF", "PCAP"], _never
nums["NNeverRationed"] = WORDS[len(_never)]; nums["NLevUpNeverRationed"] = WORDS[sum(1 for f in _never if f in lev_up)]
nums["LevUpNeverRationedWord"] = "all " + nums["NNeverRationed"] if nums["NLevUpNeverRationed"] == nums["NNeverRationed"] else nums["NLevUpNeverRationed"] + " of the " + nums["NNeverRationed"]

# ---------------------------------------------------------------- macros added for the full-read review series, round 6 (2026-11-28)
# (a) the balance-sheet series' retrieval date (review r06, D6 / advisory: the last admissible filing date for the "most recently filed value"
#     rule was not stated). results/balance_sheet_v3.json meta.source records the SEC XBRL companyfacts fetch date; every value in the panel carries
#     the filing date of the document it was read from, and the latest of them must precede the fetch. Both are read, never typed.
_bsmeta = J("balance_sheet_v3.json")["meta"]["source"]
_m_fetch = re.search(r"fetched (\d{4}-\d{2}-\d{2})", _bsmeta); assert _m_fetch, _bsmeta
_filed = [v["filed"] for f in BSX for q in BSX[f] for v in BSX[f][q].values() if isinstance(v, dict) and isinstance(v.get("filed"), str)]
assert _filed and max(_filed) <= _m_fetch.group(1), (max(_filed), _m_fetch.group(1))
nums["BSFetchDate"] = longdate(_m_fetch.group(1)); nums["BSLastFiledDate"] = longdate(max(_filed))

# ---------------------------------------------------------------- macros added for the full-read review series, round 7 (2026-11-28)
# (a) the first 2026-cycle windows that had closed before the first public proration disclosure (Ares, 24 March 2026): the complement of
#     \NFirstWindowsClosedAfter above. The abstract, key findings and "The record" had carried this count as a typed word ("seven") since the
#     first JPM build; it is now read from the offer master like its complement. Same date rule (scheduled expiry, strict inequality on the
#     disclosure date; no first window was scheduled to expire on 24 March 2026).
_n_before = sum(1 for v in inc.values() if v[1] <= "2026-03-24"); _n_after = sum(1 for v in inc.values() if v[1] > "2026-03-24")
assert not any(v[1] == "2026-03-24" for v in inc.values()) and _n_before + _n_after == len(inc) == 10, (_n_before, _n_after, len(inc))
assert WORDS[_n_after] == nums["NFirstWindowsClosedAfter"]
nums["NFirstWindowsClosedBefore"] = WORDS[_n_before]
# (b) the EDGAR scan behind "a daily scan of Schedule TO amendments on EDGAR from 28 July to 22 October 2026" (review r07, D7 / E25 / advisory 4:
#     the scan was not documented in the supplement). results/q3_monitor_log.json is written by code/monitor_q3_filings.py, which checks each of the
#     ten funds' EDGAR submission indexes for new SC TO-I/A forms and appends one "checks" entry per run; the three preliminary amendments the
#     article names (BCRED 2026-09-03, FPCF 2026-09-08, OSCF 2026-09-16) are among its parsed "new_filings". Counted through the freeze
#     (22 October 2026 23:28 KST, the pre-registration status line), never typed: runs, distinct calendar days with a run, calendar days in the
#     span from the first run to the freeze date, and the days in that span with no run (one: 5 August 2026).
_q3 = J("q3_monitor_log.json")
_fz_date, _fz_time = _m.group(1), _m.group(2)            # the pre-registration status line parsed above (asserted equal to \QFreezeDate)
_freeze_iso = f"{_fz_date}T{_fz_time}"
_runs = [c["at"] for c in _q3["checks"] if c["at"] <= _freeze_iso]
_run_days = sorted({a[:10] for a in _runs})
_d0 = dt.date.fromisoformat(_run_days[0]); _d1 = dt.date.fromisoformat(_fz_date)
_span = [str(_d0 + dt.timedelta(i)) for i in range((_d1 - _d0).days + 1)]
_missed = [d for d in _span if d not in set(_run_days)]
assert _run_days[0] == "2026-07-28" and _run_days[-1] == _fz_date, (_run_days[0], _run_days[-1])
assert len(_missed) == 1, _missed                       # the supplement sentence is written for one missed day; re-word it if this changes
_parsed = [nf for nf in _q3["new_filings"] if nf["date"] <= _fz_date]
_prelim_acc = {"0001213900-26-096935", "0001193125-26-384555", "0001193125-26-392291"}       # BCRED, FPCF, OSCF (round 1, MUST-FIX 7)
assert _prelim_acc <= {nf["accession"] for nf in _parsed}, "the three pre-freeze preliminary amendments are not all in the Q3 monitor log"
nums["NMonitorRuns"] = str(len(_runs)); nums["NMonitorDays"] = str(len(_run_days)); nums["NMonitorSpanDays"] = str(len(_span))
nums["MonitorFirstDate"] = longdate(_run_days[0]); nums["MonitorMissedDate"] = longdate(_missed[0])
nums["NMonitorParsed"] = WORDS[len(_parsed)] if len(_parsed) <= 10 else str(len(_parsed))

# ---------------------------------------------------------------- macros added for the full-read review series, round 8 (2026-11-28)
# (a) how many funds' debt series is the LongTermDebt element (review r08, MUST-FIX 4 / D3: the Allocators instruction to compare debt with the
#     underwriting baseline on one definition names the limitation of Exhibit 7's debt column, which omits borrowings the filer classes as
#     short-term at these funds). Counted from the same per-fund concepts as \DebtConceptLongTermFunds / \DebtConceptCombinedFunds above
#     (results/balance_sheet_v3.json -> concept, quarters from 2025-06-30), never typed; the two counts partition the ten funds.
_n_lt = sum(1 for f in BS_ORDER if _debt[f] == "LongTermDebt"); _n_cb = sum(1 for f in BS_ORDER if _debt[f] == "DebtLongtermAndShorttermCombinedAmount")
assert _n_lt + _n_cb == 10 and nums["DebtConceptLongTermFunds"].count(",") + 1 == _n_lt, (_n_lt, _n_cb, nums["DebtConceptLongTermFunds"])
nums["NDebtConceptLongTerm"] = WORDS[_n_lt]; nums["NDebtConceptCombined"] = WORDS[_n_cb]

# ---------------------------------------------------------------- macros added for the full-read review series, round 9 (2026-11-28)
# (a) the offers without a final result when the filings were collected, 16 October 2026 (review r09, MUST-FIX 2 / D1 / E9). "The record" had
#     identified them as "the nine offers that opened in August and September 2026, expiring between 31 August and 28 October", but ten offers
#     opened in that period and ten expire in that range: Ares's offer opened 20 August 2026 (expiring 18 September) has a final result, filed
#     25 September 2026. The count is read from the offer master (offers with no tendered count), asserted equal to \NCommence - \NOffers and to the
#     nine offers behind the \Prelim* macros above; the expiry range and the one offer inside it that has a result are read, never typed.
_nores = sorted([o for o in OM if o.get("tendered") is None], key=sch)
assert len(_nores) == int(_v3["NCommence"]) - int(_v3["NOffers"]) == 9, len(_nores)
assert {o["accession"] for o in _nores} == {o["accession"] for o in _open}
assert all(o["commencement"][:7] in ("2026-08", "2026-09") for o in _nores), [(o["fund"], o["commencement"]) for o in _nores]
_lo, _hi = sch(_nores[0]), sch(_nores[-1])
assert _lo[:4] == _hi[:4] == "2026" and (_lo, _hi) == ("2026-08-31", "2026-10-28"), (_lo, _hi)
nums["NOffersNoResult"] = WORDS[len(_nores)]
nums["NoResultExpiryFirst"] = dt.date.fromisoformat(_lo).strftime("%-d %B")      # the year is printed once, with the last date of the range
nums["NoResultExpiryLast"] = longdate(_hi)
_inrange_done = [o for o in OM if _lo <= sch(o) <= _hi and o.get("tendered") is not None]
assert [(o["fund"], sch(o), o.get("final_filing")) for o in _inrange_done] == [("ASIF", "2026-09-18", "2026-09-25")], _inrange_done
nums["NoResultRangeExceptionText"] = _and(f"{FUNDNAME[o['fund']]}'s of {dt.date.fromisoformat(sch(o)).strftime('%-d %B')}" for o in _inrange_done)
assert sum(1 for o in OM if "2026-08-01" <= o["commencement"] <= "2026-09-30") == len(_nores) + len(_inrange_done) == 10   # the ten openings of Aug-Sep 2026
# (b) Blue Owl's cap denomination (review r09, MUST-FIX 4 / D2 / E6). The commencement filings of OCIC and OTIC state the cap as "the value of
#     5.00% of the aggregate number of ... shares outstanding" (a dollar amount) in every offer opened before 26 August 2026 -- the 2023-25 offers AND
#     the February and May 2026 offers -- and as "up to N shares ... 5.00% of ... shares outstanding as of June 30, 2026" from 26 August 2026 on. The
#     text had said "2023-25 offers". The switch date is read from the cap_pct evidence sentences, asserted the same for both funds and clean (no
#     dollar statement on or after it, none in shares before it); the 2023-25 denominators are dollar cap / the mean of the three classes' most
#     recent net offering prices (cap_shares_source; re-derived from the evidence sentences in the round-10 block (b) below) and
#     the 2026 rates of the two dollar-denominated 2026 openings are the result filings' stated percentages (tendered_pct_basis = pct_requested).
def _dollar_cap(o):
    return "the value of" in dict(o["evidence"]).get("cap_pct", "")
_bo = [o for o in OM if o["fund"] in ("OCIC", "OTIC")]
assert all(dict(o["evidence"]).get("cap_pct") for o in _bo), "a Blue Owl offer lacks the cap_pct evidence sentence"
_switch = min(o["commencement"] for o in _bo if not _dollar_cap(o))
assert all(_dollar_cap(o) == (o["commencement"] < _switch) for o in _bo), sorted((o["fund"], o["commencement"], _dollar_cap(o)) for o in _bo)
assert {o["fund"] for o in _bo if o["commencement"] == _switch} == {"OCIC", "OTIC"} and _switch == "2026-08-26", _switch
assert all(str(o.get("cap_shares_source", "")).startswith("offer dollar amount") for o in _bo if _dollar_cap(o) and sch(o) < "2026-01-01")
for o in _bo:
    if _dollar_cap(o) and sch(o) >= "2026-01-01" and o.get("tendered") is not None:
        assert o.get("cap_shares") is None and o["tendered_pct_basis"] in {rf.get("pct_requested") for rf in o["result_filings"]}, (o["fund"], o["commencement"])
nums["BlueOwlShareCapDate"] = longdate(_switch)
# (c) the range of headroom across the ten funds (found on the way, round 9). The text's "runs from 3.3 points at Golub to -10.4 at Blue Owl Technology
#     Income" was the range over the six twin-sample funds (the v3 \Headroom<fund> macros come from `headroom`); the ten-fund specifications D and E
#     in the same paragraph include Fidelity (4.0) and Nuveen Churchill (3.9), so the sentence now prints the ten-fund maximum. Read from
#     m2_regressions_v3.json `headroom_all_ten` (same definition: five less the last 2025-cycle request rate, scheduled expiry), checked against
#     the offer master's last 2025-cycle request rate for every fund.
_h10 = G["headroom_all_ten"]
assert set(_h10) == set(BS_ORDER) and all(abs(_h10[f] - G["headroom"][f]) < 0.01 for f in G["headroom"]), _h10
assert max(_h10, key=_h10.get) == "FPCF" and min(_h10, key=_h10.get) == "OTIC", _h10
_last25 = {f: [o for o in sorted([o for o in OM if o["fund"] == f and o.get("tendered") is not None], key=sch) if sch(o) < "2026-01-01"][-1] for f in BS_ORDER}
assert all(abs(5 - _last25[f]["tendered_pct_basis"] - _h10[f]) < 0.02 for f in BS_ORDER), {f: (5 - _last25[f]["tendered_pct_basis"], _h10[f]) for f in BS_ORDER}
nums["HeadroomFPCF"] = r(_h10["FPCF"], 1)
assert r(_h10["OTIC"], 1) == _v3["HeadroomOTIC"] and r(_h10["GCRED"], 1) == _v3["HeadroomGCRED"], (_h10["OTIC"], _h10["GCRED"])

# ---------------------------------------------------------------- macros added for the full-read review series, round 10 (2026-11-28)
# (a) Ares's correction of 17 November 2026 to its September 2026 result (review r10, MUST-FIX 2 / D1 / E3). "The record" had said the correction
#     "alters no rate, bound or test at the precision reported". The reviewer recomputed Exhibit 5's June->September Ares row from the printed
#     numbers and found that the floor (shares, to the unit) and the ceiling (percent, one decimal) do change. Checked here from the frozen results
#     only: the frozen row (results/m2_analysis_v3.json `transitions`; results/prereg_q4_results.json `baseline` ASIF) against the corrected counts
#     (prereg_q4_results.json `other_new_filings`: the SC TO-I/A of 2026-11-17, accession 0001104659-26-129092). What does NOT change at its
#     printed precision is asserted one by one: the request rate (Exhibit 2, 1 dp; offer master 2 dp), the fill rate (2 dp), the oversubscription
#     (2 dp), the June->September growth (1 dp; its absolute 0-dp macro), the Exhibit 6 ceiling and stock share (0 dp) and the stock classification;
#     Ares is pending in the autumn test, so it is in none of the nine-fund tests (P1b, P3). Results frozen: the correction is not incorporated; the
#     two corrected bounds are macros for the supplement's D1 row, and the article says the bounds would change (no invariance claim).
_bA = Q["baseline"]["ASIF"]
_corrA = [o for o in Q.get("other_new_filings", []) if o["fund"] == "ASIF" and o.get("tendered") and o.get("accepted")]
assert len(_corrA) == 1 and _corrA[0]["stated_expiry"] == _bA["latest_scheduled_expiry"] == "2026-09-18", _corrA
_corrA = _corrA[0]
_trA = [t for t in A3["transitions"] if t["fund"] == "ASIF" and t["to_expiry"] == _bA["latest_scheduled_expiry"]]
assert len(_trA) == 1, _trA
_trA = _trA[0]
_omSep = [o for o in OM if o["fund"] == "ASIF" and sch(o) == _bA["latest_scheduled_expiry"]][0]
_omJun = [o for o in OM if o["fund"] == "ASIF" and sch(o) == _trA["from_expiry"]][0]
assert _omSep["tendered"] == _bA["T_latest"] == _trA["to_tendered"] and _omSep["accepted"] == _bA["A_latest"]
_UprevA = _omJun["tendered"] - _omJun["accepted"]
assert _UprevA == _bA["U_prev"] == _trA["prev_unfilled"], (_UprevA, _bA["U_prev"], _trA["prev_unfilled"])
# the frozen Exhibit 5 row reproduces from the offer master
assert _trA["new_request_floor"] == _bA["NewFloor_latest"] == _bA["T_latest"] - _UprevA
assert r(_trA["max_resubmission_share_pct"], 1) == r(100 * _UprevA / _bA["T_latest"], 1) == r(100 * _bA["ceiling_share_latest"], 1)
# the correction's two increments are the macros already printed in "The record"
assert f"{int(_corrA['tendered'] - _bA['T_latest']):,}" == nums["QCorrectionSharesASIF"] and f"{int(_corrA['accepted'] - _bA['A_latest']):,}" == nums["QCorrectionAcceptedASIF"]
_floorC = _corrA["tendered"] - _UprevA; _ceilC = 100 * _UprevA / _corrA["tendered"]
assert r(_floorC, 0) != r(_trA["new_request_floor"], 0), "the corrected floor equals the printed one — the reviewer's D1 would be wrong"
assert r(_ceilC, 1) != r(_trA["max_resubmission_share_pct"], 1), "the corrected ceiling equals the printed one — the reviewer's D1 would be wrong"
_basisA = _omSep["shares_outstanding_basis"]
assert r(100 * _corrA["tendered"] / _basisA, 1) == r(_omSep["tendered_pct_basis"], 1) and r(100 * _corrA["tendered"] / _basisA, 2) == r(_omSep["tendered_pct_basis"], 2)
assert r(_corrA["accepted"] / _corrA["tendered"], 2) == r(_omSep["fill_rate"], 2) and r(_corrA["tendered"] / _corrA["accepted"], 2) == r(_omSep["oversub"], 2)
_gC = 100 * (_corrA["tendered"] / _omJun["tendered"] - 1)
assert r(_gC, 1) == r(_trA["growth_pct"], 1) and r(abs(_gC), 0) == nums["GabsASIFBZBFZI"] == r(abs(_trA["growth_pct"]), 0)
assert r(_ceilC, 0) == nums["QResubCeilASIF"] == nums["QStockShareASIF"] and (_ceilC / 100 > 0.5) == (Q["groups"]["ASIF"] == "stock")
assert "ASIF" in pending and "ASIF" not in F and "ASIF" not in Q["reported"], "Ares must be pending for 'no test verdict' to hold"
nums["QCorrectionFloorASIF"] = r(_floorC, 0); nums["QCorrectionCeilASIF"] = r(_ceilC, 1)
nums["QFrozenFloorASIF"] = r(_trA["new_request_floor"], 0); nums["QFrozenCeilASIF"] = r(_trA["max_resubmission_share_pct"], 1)
print(f"  round 10 (a): Ares Jun->Sep floor {nums['QFrozenFloorASIF']} -> {nums['QCorrectionFloorASIF']}, ceiling {nums['QFrozenCeilASIF']} -> {nums['QCorrectionCeilASIF']} percent under the correction; rate/fill/oversubscription/growth/Exhibit-6 ceiling unchanged at printed precision")
# (b) Blue Owl's 2023-25 denominators (review r10, MUST-FIX 3 / D2 / E-register U). "The record", the Exhibit S1 note and D4 had said "divided by
#     the net offering price in the same document", which does not identify the share class. The implemented rule (code/build_offer_master.py,
#     cap_shares_source) is: offer dollar amount / the arithmetic mean, equally weighted, of the three share classes' (S, D, I) most recent net
#     offering prices per share, all three quoted as of one date in the offer document itself. Re-derived here from the evidence sentences stored
#     in the offer master for every one of the 18 dollar-denominated 2023-25 offers: the three prices and their single date are parsed from the
#     `nav_classes` sentence, the dollar amount from the `offer_dollars` sentence, and round(amount / mean) must equal the stored cap_shares.
_SRC_BO = "offer dollar amount ÷ mean of the three classes' most recent net offering prices"
_bo25 = [o for o in _bo if _dollar_cap(o) and sch(o) < "2026-01-01"]
assert len(_bo25) == 18 and {o["fund"] for o in _bo25} == {"OCIC", "OTIC"} and all(o.get("cap_shares_source") == _SRC_BO for o in _bo25), [(o["fund"], o["commencement"], o.get("cap_shares_source")) for o in _bo25]
_NAVC = re.compile(r"On (\w+ \d{1,2}, \d{4}), our most recent net offering prices per Share for our Class S Shares, Class D Shares,? and Class I Shares were \$(\d+\.\d+), \$(\d+\.\d+),? and \$(\d+\.\d+), respectively")
for o in _bo25:
    _ev = dict(o["evidence"])
    _m = _NAVC.search(_ev["nav_classes"])
    assert _m, (o["fund"], o["commencement"], _ev["nav_classes"])
    _amt = float(re.search(r"\$\s?([\d,]+(?:\.\d+)?)", _ev["offer_dollars"]).group(1).replace(",", ""))
    _prices = [float(_m.group(i)) for i in (2, 3, 4)]
    assert round(_amt / (sum(_prices) / 3)) == o["cap_shares"], (o["fund"], o["commencement"], _amt, _prices, o["cap_shares"])
    _pd = dt.datetime.strptime(_m.group(1), "%B %d, %Y").date(); _cd = dt.date.fromisoformat(o["commencement"])
    assert 0 <= (_cd - _pd).days <= 7, (o["fund"], o["commencement"], _m.group(1))   # one price date per document, within a week before the opening
    assert round(o["cap_shares"] / (o["cap_pct"] / 100)) == o["shares_outstanding_basis"]
print("  round 10 (b): 18 Blue Owl 2023-25 dollar caps re-derived as amount / mean(Class S, D, I most recent net offering prices, one date per document)")

# ---------------------------------------------------------------- definitions table for the online supplement
# The 14 rows are the DEFS list of make_tables_v3.py (single source; read with ast so that the script is not executed). The "Source" and
# "Applied in" columns reference the earlier manuscript's labels; they are mapped to the JPM article's exhibit numbers (read from the compiled
# main_jpm.aux, never typed) and to the supplement's section numbers.
import ast
src = (BASE / "code" / "make_tables_v3.py").read_text()
tree = ast.parse(src)
DEFS = None
for node in tree.body:
    if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "DEFS" for t in node.targets):
        DEFS = ast.literal_eval(node.value)
assert DEFS and len(DEFS) == 14, "DEFS list not found in make_tables_v3.py"
aux = BASE / "paper" / "tex_jpm" / "main_jpm.aux"
exnum = {}
if aux.exists():
    for m in re.finditer(r"\\newlabel\{((?:ex|eq):[^}]+)\}\{\{([^}]*)\}", aux.read_text()):
        exnum[m.group(1)] = m.group(2)
def EX(lbl, fallback):
    return f"Exhibit {exnum[lbl]}" if lbl in exnum else fallback
def AEQ(lbl):
    """Article equation number read from main_jpm.aux ('??' if the article has not been compiled), for the supplement's cross-references."""
    return exnum.get(lbl, "??")
for _lbl, _name in (("eq:threshold", "ArtEqThreshold"), ("eq:motives", "ArtEqMotives"), ("eq:decomp", "ArtEqDecomp"), ("eq:specA", "ArtEqSpecA"),
                    ("eq:specC", "ArtEqSpecC"), ("eq:stockflow", "ArtEqStockflow")):
    nums[_name] = AEQ(_lbl)
for _lbl, _name in (("ex:requests", "ArtExRequests"), ("ex:gates", "ArtExGates"), ("ex:twins", "ArtExTwins"), ("ex:regressions", "ArtExRegressions"),
                    ("ex:transitions", "ArtExTransitions"), ("ex:q4", "ArtExQfour"), ("ex:balance", "ArtExBalance")):
    nums[_name] = exnum.get(_lbl, "??")
saux = BASE / "paper" / "tex_jpm" / "supplement_jpm.aux"          # equation numbers of the supplement (S1, S2, ...), read after its first compile
eqnum = {}
if saux.exists():
    for m in re.finditer(r"\\newlabel\{(eq:[^}]+)\}\{\{([^}]*)\}", saux.read_text()):
        eqnum[m.group(1)] = m.group(2)
def EQ(lbl, section):
    return f"equation ({eqnum[lbl]}) of Section {section}" if lbl in eqnum else f"the {lbl.split(':')[1]} equation of Section {section}"
sexnum = {}                                                        # supplement exhibit numbers (S1, S2, ...), read from its aux after the first compile
if saux.exists():
    for m in re.finditer(r"\\newlabel\{(tab:[^}]+)\}\{\{([^}]*)\}", saux.read_text()):
        sexnum[m.group(1)] = m.group(2)
def SX(lbl, fallback):
    return f"Exhibit {sexnum[lbl]}" if lbl in sexnum else fallback
# (b) round 6, MUST-FIX 6: the article names the supplement's mark-comparison exhibit ("every vehicle in Exhibit S5 ..."); its number is read from the
#     supplement's aux like the other cross-document references, so a renumbering of the supplement cannot leave a stale literal in the article.
nums["SuppExMarks"] = sexnum.get("tab:marks", "S5")
if "tab:marks" not in sexnum:
    print("WARNING: supplement aux not found; \\SuppExMarks falls back to S5 — re-run after compiling the supplement")
LABEL_MAP = [
    (r"Tables~\\ref\{tab:sample\}, \\ref\{tab:gates\}, \\ref\{tab:transitions\}", lambda: f"{SX('tab:sample','Exhibit S1')}; {EX('ex:gates','Exhibit 2')}, {EX('ex:transitions','Exhibit 5')}"),
    (r"Tables~\\ref\{tab:gates\}, \\ref\{tab:transitions\}, \\ref\{tab:h3\}", lambda: f"{EX('ex:gates','Exhibit 2')}, {EX('ex:transitions','Exhibit 5')}; {SX('tab:h3','Exhibit S10')}"),
    (r"Tables~\\ref\{tab:gates\}, \\ref\{tab:transitions\}", lambda: f"{EX('ex:gates','Exhibit 2')}, {EX('ex:transitions','Exhibit 5')}"),
    (r"Tables~\\ref\{tab:sample\}, \\ref\{tab:gates\}", lambda: f"{SX('tab:sample','Exhibit S1')}; {EX('ex:gates','Exhibit 2')}"),
    (r"Tables~\\ref\{tab:marks_quarterly\}, \\ref\{tab:marks_largest\}", lambda: f"{SX('tab:marks_quarterly','Exhibit S6')}, {SX('tab:marks_largest','Exhibit S7').replace('Exhibit ','')}"),
    (r"Table~\\ref\{tab:transitions\}", lambda: EX('ex:transitions', 'Exhibit 5')),
    (r"Table~\\ref\{tab:regressions\}", lambda: EX('ex:regressions', 'Exhibit 4')),
    (r"Table~\\ref\{tab:discounts\}", lambda: SX("tab:discounts", "Exhibit S4")),
    (r"Table~\\ref\{tab:marks\}", lambda: SX("tab:marks", "Exhibit S5")),
    (r"Table~\\ref\{tab:balance\}", lambda: f"{EX('ex:balance', 'Exhibit 7')}; {SX('tab:balanceq', 'Exhibit S11')}"),
    (r"Figure~\\ref\{fig:requests\}", lambda: EX('ex:requests', 'Exhibit 1')),
    (r"Figure~\\ref\{fig:twins\}", lambda: EX('ex:twins', 'Exhibit 3')),
    (r"equations~\(\\ref\{eq:decomp\}\)--\(\\ref\{eq:specC\}\)", lambda: f"equations ({AEQ('eq:decomp')})--({AEQ('eq:specC')}) of the article; Section S2"),
    (r"equations~\(\\ref\{eq:specA\}\)--\(\\ref\{eq:specC\}\)", lambda: f"equations ({AEQ('eq:specA')})--({AEQ('eq:specC')}) of the article; Section S2"),
    (r"equation~\(\\ref\{eq:specA\}\)", lambda: f"equation ({AEQ('eq:specA')}) of the article; Section S2"),
    (r"equation~\(\\ref\{eq:specC\}\)", lambda: f"equation ({AEQ('eq:specC')}) of the article; Section S2"),
    (r"equation~\(\\ref\{eq:decomp\}\)", lambda: f"equation ({AEQ('eq:decomp')}) of the article"),
    (r"equation~\\ref\{eq:decomp\}", lambda: f"equation ({AEQ('eq:decomp')}) of the article"),
    (r"Appendix~\\ref\{app:model\}, equation~\(\\ref\{eq:stockflow\}\)", lambda: EQ("eq:stockflow", "S1") + f" (equation ({AEQ('eq:stockflow')}) of the article)"),
    (r"equation~\(\\ref\{eq:stockflow\}\)", lambda: EQ("eq:stockflow", "S1")),
    (r"equation~\(\\ref\{eq:mark\}\)", lambda: EQ("eq:mark", "S4")),
    (r"equation~\\ref\{eq:mark\}", lambda: EQ("eq:mark", "S4")),
    (r"Appendix~\\ref\{app:model\}", lambda: "Section S1"),
    (r"Appendix~\\ref\{app:soi\}", lambda: "Section S4"),
    (r"Sections~\\ref\{sec:stockflow\}, \\ref\{sec:policy\}", lambda: "the article, ``The queue after the first gate'' and ``Implications for allocators, sponsors and supervisors''"),
    (r"Section~\\ref\{sec:definitions\}", lambda: "the article, ``The gate as a contract'' and ``The record''"),
    (r"Section~\\ref\{sec:stockflow\}", lambda: "the article, ``The queue after the first gate''"),
    (r"Section~\\ref\{sec:design\}", lambda: "the article, ``The record''; Section S2"),
    (r"Section~\\ref\{sec:horserace\}", lambda: "the article, ``Discounts, disclosures and requests''"),
    (r"Section~\\ref\{sec:data\}", lambda: "the article, ``The record''"),
    (r"Section~\\ref\{sec:marks\}", lambda: "Section S4"),
    (r"Section~\\ref\{sec:balance\}", lambda: "the article, ``Where the adjustment landed''"),
]
def remap(s):
    for pat, rep in LABEL_MAP:
        s = re.sub(pat, lambda m: rep(), s)
    s = s.replace("Section S2; equations", "equations")   # D9: the section pointer is repeated after the equation range
    assert "\\ref{" not in s, f"unmapped reference in definitions row: {s}"
    return s
_cols = lambda fr: "".join(f">{{\\raggedright\\arraybackslash}}p{{\\dimexpr {f:.3f}\\linewidth-2\\tabcolsep\\relax}}" for f in fr)
_full = ["\\begin{longtable}{" + _cols([0.065, 0.180, 0.430, 0.185, 0.140]) + "}",
         "\\caption{Definitions of the measures used in the article, in full}\\label{tab:defs_full}\\\\",
         "\\toprule No. & Term & Conceptual and operational definition & Source & Applied in \\\\ \\midrule \\endfirsthead",
         "\\multicolumn{5}{l}{\\footnotesize Exhibit~\\thetable\\ (continued)}\\\\ \\toprule No. & Term & Conceptual and operational definition & Source & Applied in \\\\ \\midrule \\endhead",
         "\\midrule\\multicolumn{5}{r}{\\footnotesize continued on next page}\\\\ \\endfoot", "\\bottomrule \\endlastfoot"]
for d in DEFS:
    # a definition may span several physical rows ("<<ROWBREAK>>" in the DEFS text): a longtable cannot break one row across pages, and D14's
    # single row overflowed page 28 of the supplement in every build through round 6 (its last words were clipped; review r06 MUST-FIX 1)
    parts = [remap(p) for p in d[3].split("<<ROWBREAK>>")]
    rows_ = [f"{d[0]} & {d[1]} & {parts[0]} & {remap(d[4]).replace('~',' ')} & {remap(d[5]).replace('~',' ')} \\\\"] + [f" & & {p} & & \\\\" for p in parts[1:]]
    rows_[-1] += " \\addlinespace[2pt]"
    _full.extend(rows_)
_full.append("\\end{longtable}")
(OUT / "defs_jpm_full.tex").write_text("\n".join(_full) + "\n")
nums["NDefsJPM"] = str(len(DEFS))

# ---------------------------------------------------------------- write macros and compile
(OUT / "numbers_jpm.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in nums.items()) + "\n")
print("macros:", len(nums))
for p in sorted(OUT.glob("T_*.tex")):
    res = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-output-directory", str(OUT), str(p)], capture_output=True, text=True)
    if not (OUT / (p.stem + ".pdf")).exists() or "Fatal error" in res.stdout:
        print("COMPILE ERROR", p.name); print(res.stdout[-1500:])
for p in sorted(OUT.glob("T_*.pdf")):
    info = subprocess.run(["pdfinfo", str(p)], capture_output=True, text=True).stdout
    m = re.search(r"Page size:\s+([0-9.]+) x ([0-9.]+) pts", info)
    print(f"  {p.name:24s} {float(m.group(1)):7.1f} x {float(m.group(2)):6.1f} pt")
