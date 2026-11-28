"""prereg_q4_test.py — the pre-registered next-cycle tests P1–P3, run daily as results arrive.

Specification: replication/preregistration/PREREG_Q4_2026.md (frozen 2026-10-22 23:28 KST; SHA-256 in the file). This script implements
§3 literally and does not alter the tests. Written 2026-10-24, after the freeze and before any next-cycle result filing existed
(the monitor log held zero new filings when the script was first run).

Inputs
  results/offer_master_v3.json   baseline: the latest result per fund filed by BASELINE_CUTOFF (the frozen §1 table was computed from this
                                 file; the script recomputes it and refuses to run if the recomputation disagrees with the frozen groups)
  results/q4_monitor_log.json    next results: SC TO-I/A filings after 2026-09-26 parsed by monitor_q4_filings.py (tendered, accepted, date)
  replication/preregistration/Q4_CONDITIONING_FLAGS.json   optional: funds flagged under §4 (cap change, suspension, third-party tender,
                                 merger/listing, material credit event), {"FUND": "reason"}; tests are then reported with and without them
Outputs
  results/prereg_q4_results.json          everything computed, with the inputs each number came from
  paper/reviews/PREREG_Q4_STATUS.md       dated status: which funds have reported, P1(a)/(b), P2, P3 (interim until DEADLINE), flags
  stdout                                  one summary line; a line starting with "NOTIFY:" when the state changed since the last run
Usage
  python code/prereg_q4_test.py [--log PATH] [--out PATH] [--status PATH]   (the options exist for testing with a synthetic log)
"""
import argparse, json, math, sys
from datetime import date, datetime
from itertools import combinations, permutations
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent.parent
BASELINE_CUTOFF = "2026-10-09"          # §1: "Results filings (SC TO-I/A) observed through 2026-10-09, latest per fund"
DEADLINE = "2026-11-20"                 # §3: P1/P3 use next results filed by 2026-11-20; later filers go to the §5 addendum
# §1 group rule, fixed at the freeze: stock-dominated if the resubmission ceiling share of the latest queue > 50%; flow-dominated otherwise
# among funds that prorated in 2026; never gated if no 2026 proration.
GROUPS = {"OCIC": "stock", "OTIC": "stock", "ASIF": "stock", "GCRED": "stock",
          "BCRED": "flow", "HLEND": "flow", "ADS": "flow",
          "FPCF": "never", "PCAP": "never", "OSCF": "never"}


def baseline(offers):
    """Latest result per fund by BASELINE_CUTOFF, the prior offer's unfilled shares, the 2025 mean gross tender; recompute the §1 groups."""
    out = {}
    for f in sorted({o["fund"] for o in offers}):
        rows = sorted([o for o in offers if o["fund"] == f], key=lambda o: o["scheduled_expiry"] or o["expiry"])
        done = [o for o in rows if o.get("final_filing") and o["final_filing"] <= BASELINE_CUTOFF and o.get("tendered") is not None]
        latest, prev = done[-1], done[-2]
        def acc(o): return o["tendered"] if (o.get("accepted") is None and o.get("full_fill")) else o["accepted"]
        T, A = latest["tendered"], acc(latest); Tp, Ap = prev["tendered"], acc(prev)
        U_prev = max(0.0, Tp - Ap); U_latest = max(0.0, T - A)
        gated_2026 = any(o.get("prorated") and (o["scheduled_expiry"] or o["expiry"]).startswith("2026") for o in done)
        ceiling = min(1.0, U_prev / T)
        group = "never" if not gated_2026 else ("stock" if ceiling > 0.5 else "flow")
        out[f] = {"latest_final_filing": latest["final_filing"], "latest_scheduled_expiry": latest["scheduled_expiry"],
                  "T_latest": T, "A_latest": A, "U_latest": U_latest, "prorated_latest": bool(latest.get("prorated")),
                  "omega_latest": float(latest["oversub"]) if latest.get("prorated") else 1.0,
                  "U_prev": U_prev, "ceiling_share_latest": ceiling, "gated_2026": gated_2026,
                  "StockShare": 0.0 if group == "never" else U_prev / T,          # §3 P3: 0 for never-gated funds (incl. OSCF)
                  "NewFloor_latest": max(0.0, T - U_prev),
                  "mean_T_2025": float(np.mean([o["tendered"] for o in rows if (o["scheduled_expiry"] or o["expiry"]).startswith("2025")])),
                  "group_recomputed": group, "group_frozen": GROUPS[f],
                  "next_offer_open": [(o["commencement"], o["scheduled_expiry"]) for o in rows if o not in done]}
    return out


def next_results(log, funds, base):
    """Per fund, the first new filing (by filing date) that states both tendered and accepted shares AND reports an offer that expired after the
    fund's baseline offer; every other new filing is listed with the reason it is not used.
    2026-11-27 implementation fix (after the first JPM cross-review; P1–P3 unchanged): a filing whose stated expiry is not after the baseline
    offer's scheduled expiry is a corrected final of the baseline offer, not the next result (ASIF SC TO-I/A 2026-11-17, Amendment No. 3,
    "to correct certain information contained in Amendment No. 2 … in connection with a third-party administrative error", offer expired
    2026-09-18). A filing with no parsable expiry is admitted only if it does not say it corrects an earlier amendment."""
    nxt, other = {}, []
    for e in sorted(log.get("new_filings", []), key=lambda e: (e["date"], e["accession"])):
        f = e["fund"]
        if f not in funds: continue
        exp = e.get("stated_expiry"); base_exp = base[f]["latest_scheduled_expiry"]
        is_next_offer = (exp > base_exp) if exp else (not e.get("corrects_earlier_amendment"))
        if e.get("tendered") and e.get("accepted") and f not in nxt and is_next_offer:
            nxt[f] = {"date": e["date"], "accession": e["accession"], "T_next": float(e["tendered"]), "A_next": float(e["accepted"]),
                      "stated_expiry": exp, "prorated_lang": bool(e.get("prorated_lang")), "by_deadline": e["date"] <= DEADLINE}
        else:
            note = ("no accepted count yet (preliminary?)" if not e.get("accepted")
                    else f"corrected final of the baseline offer (stated expiry {exp} not after baseline expiry {base_exp})" if not is_next_offer
                    else "later filing of a fund that already reported")
            other.append({"fund": f, "date": e["date"], "accession": e["accession"], "tendered": e.get("tendered"), "accepted": e.get("accepted"),
                          "stated_expiry": exp, "note": note})
    return nxt, other


def exact_perm_two_group(g_stock, g_flow):
    """P1(b): one-sided exact permutation p for mean(stock) - mean(flow) over all assignments of the group labels."""
    vals = np.array(g_stock + g_flow); n_s = len(g_stock); obs = np.mean(g_stock) - np.mean(g_flow)
    diffs = [vals[list(c)].mean() - np.delete(vals, list(c)).mean() for c in combinations(range(len(vals)), n_s)]
    return {"observed_diff": obs, "p_one_sided": float(np.mean([d <= obs + 1e-12 for d in diffs])), "assignments": len(diffs), "attainable_min_p": 1.0 / len(diffs)}


def p3_regression(y, stock, lnw):
    """Δln T = a + b·StockShare + c·ln ω: OLS with HC1 standard errors (statsmodels) and an exact permutation p for b (StockShare permuted
    across funds, ln ω held fixed; all distinct permutations when n ≤ 10, by the Frisch–Waugh residual form)."""
    import statsmodels.api as sm
    X = sm.add_constant(np.column_stack([stock, lnw]), has_constant="add")
    fit = sm.OLS(y, X).fit(cov_type="HC1")
    b, c = fit.params[1], fit.params[2]
    Z = np.column_stack([np.ones_like(lnw), lnw]); M = np.eye(len(y)) - Z @ np.linalg.pinv(Z)   # residual-maker on [1, ln ω]
    y_r = M @ y
    n = len(y); perms = np.array(list(permutations(stock))) if n <= 10 else None
    if perms is None:
        rng = np.random.default_rng(20261022); perms = np.array([rng.permutation(stock) for _ in range(200000)])
    Xr = perms @ M.T; bs = (Xr @ y_r) / np.einsum("ij,ij->i", Xr, Xr)
    return {"n": n, "b_StockShare": float(b), "se_HC1_b": float(fit.bse[1]), "p_HC1_b_two_sided": float(fit.pvalues[1]),
            "c_ln_omega": float(c), "se_HC1_c": float(fit.bse[2]), "p_HC1_c_two_sided": float(fit.pvalues[2]),
            "a": float(fit.params[0]), "r2": float(fit.rsquared),
            "perm_p_b_one_sided": float(np.mean(bs <= b + 1e-12)), "perm_draws": int(len(bs)), "perm_exact": bool(n <= 10)}


def run(log_path, out_path, status_path, flags_path):
    offers = json.loads((BASE / "results" / "offer_master_v3.json").read_text())["offers"]
    base = baseline(offers)
    mismatch = {f: (v["group_recomputed"], v["group_frozen"]) for f, v in base.items() if v["group_recomputed"] != v["group_frozen"]}
    if mismatch: sys.exit(f"frozen groups disagree with the offer master: {mismatch} — stop; do not change GROUPS without a dated amendment")
    log = json.loads(log_path.read_text()) if log_path.exists() else {"checks": [], "new_filings": []}
    nxt, other = next_results(log, set(base), base)
    flags = json.loads(flags_path.read_text()) if flags_path.exists() else {}
    today = str(date.today()); deadline_passed = today > DEADLINE

    def tests(exclude=()):
        res = {"funds": {}, "P1b": None, "P3": None}
        for f, r in nxt.items():
            if f in exclude or not r["by_deadline"]: continue
            b = base[f]; g = math.log(r["T_next"]) - math.log(b["T_latest"])
            floor_next = max(0.0, r["T_next"] - b["U_latest"])
            row = {"group": GROUPS[f], "T_latest": b["T_latest"], "T_next": r["T_next"], "A_next": r["A_next"], "g": g,
                   "StockShare": b["StockShare"], "ln_omega_latest": math.log(b["omega_latest"]),
                   "NewFloor_next": floor_next, "NewFloor_latest": b["NewFloor_latest"], "mean_T_2025": b["mean_T_2025"],
                   "floor_over_mean2025": floor_next / b["mean_T_2025"] if b["mean_T_2025"] else None}
            if GROUPS[f] == "stock":
                row["P1a_g_negative"] = g < 0                                   # P1(a): g_i < 0 for every stock-dominated fund
                row["P2_floor_le_2x_mean2025"] = floor_next <= 2 * b["mean_T_2025"]   # P2: drain complete
            elif GROUPS[f] == "flow":
                row["P2_floor_direction_vs_latest"] = "rose" if floor_next > b["NewFloor_latest"] else ("fell" if floor_next < b["NewFloor_latest"] else "unchanged")
            res["funds"][f] = row
        gs = [v["g"] for v in res["funds"].values() if v["group"] == "stock"]; gf = [v["g"] for v in res["funds"].values() if v["group"] == "flow"]
        if gs and gf: res["P1b"] = exact_perm_two_group(gs, gf)
        if len(res["funds"]) >= 5:
            fs = sorted(res["funds"]); y = np.array([res["funds"][f]["g"] for f in fs])
            res["P3"] = dict(p3_regression(y, np.array([res["funds"][f]["StockShare"] for f in fs]), np.array([res["funds"][f]["ln_omega_latest"] for f in fs])),
                             funds=fs, status="final (deadline passed)" if deadline_passed or len(fs) == 10 else "INTERIM — committed sample is all funds filing by " + DEADLINE)
        return res

    main = tests(); without_flagged = tests(exclude=tuple(flags)) if flags else None
    late = {f: r for f, r in nxt.items() if not r["by_deadline"]}
    result = {"run_at": datetime.now().isoformat(timespec="seconds"), "spec": "replication/preregistration/PREREG_Q4_2026.md (frozen 2026-10-22)",
              "baseline_cutoff": BASELINE_CUTOFF, "deadline": DEADLINE, "deadline_passed": deadline_passed, "groups": GROUPS, "baseline": base,
              "next_results": nxt, "other_new_filings": other, "late_filers_addendum": late, "conditioning_flags": flags,
              "tests": main, "tests_without_flagged": without_flagged,
              "reported": sorted(f for f, r in nxt.items() if r["by_deadline"]), "pending": sorted(f for f in base if f not in nxt)}
    prev = json.loads(out_path.read_text()) if out_path.exists() else {}
    changed = prev.get("reported") != result["reported"] or prev.get("deadline_passed") != deadline_passed or bool(late) != bool(prev.get("late_filers_addendum"))
    out_path.write_text(json.dumps(result, indent=1, default=float) + "\n")
    status_path.write_text(status_md(result))
    n = len(result["reported"]); gated = [f for f in result["reported"] if GROUPS[f] != "never"]
    line = f"prereg Q4 — {today}: {n}/10 funds reported by the deadline ({len(gated)} of 7 gated); pending {result['pending']}; P1(b) {'computed' if main['P1b'] else 'needs both groups'}; P3 {main['P3']['status'] if main['P3'] else 'needs ≥5 funds'}"
    print(line)
    if changed and (n or deadline_passed or late):
        print("NOTIFY: " + (f"new next-cycle result(s): {result['reported']}; " if n else "") + (f"late filer(s): {sorted(late)}; " if late else "") + ("deadline 2026-11-20 passed — P1/P3 sample is now final; " if deadline_passed else "") + f"see {status_path.relative_to(BASE) if status_path.is_relative_to(BASE) else status_path}")
    return result


def status_md(r):
    m = lambda x: f"{x/1e6:,.2f}M"
    L = [f"# Pre-registered Q4-2026 tests — status {r['run_at'][:16]}", "",
         f"Specification: `{r['spec']}` (tests P1–P3 unchanged). Baseline: latest result per fund filed by {r['baseline_cutoff']}. "
         f"Committed sample: next results filed by **{r['deadline']}** ({'passed' if r['deadline_passed'] else 'not yet passed'}). Generated by `code/prereg_q4_test.py`; do not edit by hand.", "",
         "## Reporting status", "", "| Fund | Group | Latest (baseline) T / A / ω | Next result | T_next / A_next | g = ln T_next − ln T_latest |", "|---|---|---|---|---|---|"]
    for f in sorted(r["baseline"], key=lambda f: (list(r["groups"]).index(f))):
        b = r["baseline"][f]; n = r["next_results"].get(f); t = r["tests"]["funds"].get(f)
        L.append(f"| {f} | {r['groups'][f]} | {m(b['T_latest'])} / {m(b['A_latest'])} / {b['omega_latest']:.2f} (final {b['latest_final_filing']}) | "
                 + (f"{n['date']} ({'by deadline' if n['by_deadline'] else '**late — addendum**'}) | {m(n['T_next'])} / {m(n['A_next'])} | {t['g']:+.3f}" if n and t else (f"{n['date']} (late — addendum) | {m(n['T_next'])} / {m(n['A_next'])} | — " if n else "pending | — | — ")) + " |")
    if r["other_new_filings"]:
        L += ["", "Other new filings (not used): " + "; ".join(f"{o['fund']} {o['date']} {o['accession']} ({o['note']})" for o in r["other_new_filings"])]
    T = r["tests"]
    L += ["", "## P1 — primary", ""]
    st = [f for f, v in T["funds"].items() if v["group"] == "stock"]
    L += ["(a) g_i < 0 for every stock-dominated fund: " + (", ".join(f"{f} {'✓' if T['funds'][f]['P1a_g_negative'] else '✗'} ({T['funds'][f]['g']:+.3f})" for f in sorted(st)) if st else "no stock-dominated fund has reported")]
    if T["P1b"]:
        p = T["P1b"]; L += [f"(b) mean g stock − mean g flow = {p['observed_diff']:+.3f}; exact one-sided permutation p = {p['p_one_sided']:.3f} over {p['assignments']} assignments (attainable minimum {p['attainable_min_p']:.3f})."]
    else: L += ["(b) needs at least one reporting fund in each group."]
    L += ["", "## P2 — secondary (levels)", "", "| Fund | Group | NewFloor_next | 2025 mean T | floor / 2× mean | NewFloor_latest | verdict |", "|---|---|---|---|---|---|---|"]
    for f, v in sorted(T["funds"].items()):
        if v["group"] == "never": continue
        verdict = (("floor ≤ 2× 2025 mean ✓" if v["P2_floor_le_2x_mean2025"] else "floor > 2× 2025 mean ✗") if v["group"] == "stock" else f"floor {v['P2_floor_direction_vs_latest']} vs latest (no sign predicted)")
        L.append(f"| {f} | {v['group']} | {m(v['NewFloor_next'])} | {m(v['mean_T_2025'])} | {v['NewFloor_next']/(2*v['mean_T_2025']):.2f} | {m(v['NewFloor_latest'])} | {verdict} |")
    L += ["", "## P3 — committed regression Δln T = a + b·StockShare + c·ln ω", ""]
    if T["P3"]:
        q = T["P3"]; L += [f"Status: **{q['status']}** (n = {q['n']}: {', '.join(q['funds'])}).",
                           f"b = {q['b_StockShare']:+.3f} (HC1 s.e. {q['se_HC1_b']:.3f}, two-sided p {q['p_HC1_b_two_sided']:.3f}; exact one-sided permutation p {q['perm_p_b_one_sided']:.3f} over {q['perm_draws']:,} {'permutations' if q['perm_exact'] else 'Monte-Carlo draws'}). Prediction b < 0.",
                           f"c = {q['c_ln_omega']:+.3f} (HC1 s.e. {q['se_HC1_c']:.3f}, p {q['p_HC1_c_two_sided']:.3f}). Prediction c ≈ 0 once StockShare is controlled. R² = {q['r2']:.2f}."]
    else: L += ["Runs once at least five funds have reported; final when the deadline has passed (all funds filing by then)."]
    L += ["", "## §4 conditioning flags", "", (("; ".join(f"{f}: {w}" for f, w in r["conditioning_flags"].items()) + " — tests above include these funds; `tests_without_flagged` in the results JSON excludes them.") if r["conditioning_flags"] else "none recorded (`replication/preregistration/Q4_CONDITIONING_FLAGS.json`; check each reporting fund's 8-Ks and 10-Q for cap changes, suspensions, third-party tenders, mergers/listings, non-accrual +2pp of cost)")]
    if r["late_filers_addendum"]:
        L += ["", "## §5 late filers (addendum, not used in P1–P3)", ""] + [f"- {f}: filed {v['date']}, T_next {m(v['T_next'])}, A_next {m(v['A_next'])}" for f, v in sorted(r["late_filers_addendum"].items())]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default=str(BASE / "results" / "q4_monitor_log.json"))
    ap.add_argument("--out", default=str(BASE / "results" / "prereg_q4_results.json"))
    ap.add_argument("--status", default=str(BASE / "paper" / "reviews" / "PREREG_Q4_STATUS.md"))
    ap.add_argument("--flags", default=str(BASE / "replication" / "preregistration" / "Q4_CONDITIONING_FLAGS.json"))
    a = ap.parse_args()
    run(Path(a.log), Path(a.out), Path(a.status), Path(a.flags))
