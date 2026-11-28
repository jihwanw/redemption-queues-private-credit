# Pre-specified test for the next tender cycle: queue stock versus new demand

**Status: FROZEN 2026-10-22 23:28 KST by the author (Jihwan Woo), before any next-cycle results filing (first expected 2026-10-24, OCIC/OTIC; the Q4 monitor reported no new filings as of 2026-10-22). SHA-256 of this file with this status line removed: `36e5b40df280da04df0c967ff4712f218336a4eb440600d621433bc7a392dc92`. Any edit after this point is recorded as a dated amendment at the bottom of this file and does not alter the committed tests P1--P3.**

Manuscript: "Redemption Queues behind Quarterly Gates: Requests, Rationing, and Balance-Sheet Adjustment in Semi-Liquid Private Credit Funds, 2024–2026" (working title of the JFS re-edit; the JFSR version, "Do Redemption Gates Discipline or Destabilize?", was rejected 2026-10-09). Predecessor pre-registration: draft v3 §3.3 (2026-07-28) for the 2026Q3 cycle, whose committed result is reported in the manuscript §5.6.

## 1. What is known at the time of writing

Results filings (SC TO-I/A) observed through 2026-10-09, latest per fund:

| Fund | Latest results filing | Gross tendered | Accepted | Oversub. | Unfilled in prior offer | Resubmission ceiling share of latest queue | Group |
|---|---|---|---|---|---|---|---|
| OCIC | 2026-07-24 | 395.4M | 105.2M | 3.76 | 358.0M | 90% | stock-dominated |
| OTIC | 2026-07-24 | 109.9M | 14.4M | 7.61 | 102.7M | 93% | stock-dominated |
| ASIF | 2026-09-25 | 50.4M | 19.3M | 2.62 | 37.1M | 74% | stock-dominated |
| GCRED | 2026-08-11 | 9.0M | all (no proration) | 1.00 | 6.3M | 69% | stock-dominated |
| BCRED | 2026-08-04 | 191.8M | 93.1M | 2.06 | 0 (March offer filled 100%) | 0% | flow-dominated |
| HLEND | 2026-08-04 | 66.7M | 25.1M | 2.66 | 21.0M | 31% | flow-dominated |
| ADS | 2026-08-06 | 101.5M | 30.2M | 3.36 | 36.6M | 36% | flow-dominated |
| FPCF | 2026-07-29 | 1.55M | all | 1.00 | 0 | 0% | never gated |
| PCAP | 2026-07-31 | 1.40M | all | 1.00 | 0 | 0% | never gated |
| OSCF | 2026-08-14 | 8.86M | all (99.99% accepted) | 1.00 | 0 | 0% | never gated |

Source: `results/offer_master_v3.json` (offer-keyed, evidence-backed rebuild of 2026-10-16/18). Pre-freeze update 2026-10-19: the 2026-10-09 draft carried BCRED's prior unfilled as 66.8M from a mis-tabulated March offer; the data census found that BCRED's March 2026 offer (133,689,552 shares) was accepted in full, so its prior unfilled stock is 0 and its ceiling share 0% (group unchanged: flow-dominated). OSCF's final results do state accepted shares (99.99% of tenders), so OSCF enters as never gated rather than excluded; P3 keeps StockShare = 0 for it.

Group rule (fixed here): **stock-dominated** if the resubmission ceiling share of the latest queue exceeds 50 percent; **flow-dominated** otherwise among funds that prorated in 2026; **never gated** if no 2026 proration.

No fund has filed results for its next offer. Expected next results filings: OCIC, OTIC ~2026-10-24; FPCF ~10-28; BCRED, HLEND ~11-02; ADS, PCAP ~11-05; GCRED ~11-11; OSCF ~11-13; ASIF ~12-28.

## 2. Hypothesis

Appendix A (revised 2026-10-09), equation (stock–flow): under continued rationing with a stable threshold, gross tenders evolve as T_{n+1} = (1 − f) T_n + N_{n+1}. The first term is a stock of resubmitted requests that drains geometrically; the second is new demand. Where the latest queue is mostly stock, the next queue should be **smaller**; where it is mostly new flow, the model makes **no sign prediction** for the next cycle (the peak may come in the next cycle or later).

## 3. Committed tests

**P1 (primary; exact permutation).** For every 2026-gated fund with accepted-share counts whose next results filing is available by **2026-11-20**, compute g_i = ln T_{i,next} − ln T_{i,latest}. Predictions: (a) g_i < 0 for every stock-dominated fund; (b) mean g over stock-dominated funds is lower than over flow-dominated funds. For (b), the exact one-sided permutation p-value over all assignments of the group labels (expected 6 funds, 3 and 3, so 20 assignments and an attainable minimum of 0.05). Report (a) fund by fund regardless of outcome.

**P2 (secondary; levels).** For the same funds, compute NewFloor_{i,next} = max{0, T_{i,next} − Unfilled_{i,latest}} and report it against the fund's 2025 mean gross tender. Prediction: for stock-dominated funds the floor is at most twice the 2025 mean (drain complete). For flow-dominated funds, report whether the floor rises or falls relative to NewFloor_{i,latest}; no sign is predicted.

**P3 (committed regression; all ten funds with a next-cycle filing by 2026-11-20).**
Δln T_{i,next} = a + b · StockShare_i + c · ln ω_{i,latest} + e_i,
where StockShare_i = Unfilled_{i,latest−1} / T_{i,latest} (0 for never-gated funds, including OSCF) and ω_{i,latest} is the latest oversubscription ratio (1 if no proration). Prediction: b < 0. The model predicts c ≈ 0 once StockShare is controlled: the depth of the latest gate should not predict the next queue beyond its stock content (this is the point on which the JFSR referee and the manuscript's §5.6 split disagreed). Report HC1 p-values and an exact permutation p-value for b (n ≈ 10).

**Falsification.** If stock-dominated funds' gross tenders rise in the next cycle, the stock–flow reading of Appendix A is rejected and the manuscript's original "gates queue it, and the queue grows" conclusion is reinstated in stronger form. We commit to reporting either outcome in the main text.

## 4. Conditioning events

If, between 2026-10-09 and a fund's next results filing, the fund announces a change in its repurchase cap, a suspension of the offer, a third-party tender offer for its shares, a merger or listing, or a material credit event (a non-accrual increase of more than two percentage points of cost disclosed in a 10-Q), the fund is flagged and all tests are reported with and without it.

## 5. Late filers

Funds whose next results are filed after 2026-11-20 (ASIF ~12-28; OCIC/OTIC's subsequent offers) are reported in an addendum if they arrive before the manuscript is resubmitted, using the same tests; they are not used to alter P1–P3.

## 6. Data collection

`code/monitor_q4_filings.py` (cutoff 2026-09-26; log `results/q4_monitor_log.json`), same parser as the Q3 monitor. The Q3 monitor and `code/h3_test.py` are left untouched so the manuscript's committed Q3 result remains reproducible.

## Amendments

(none to the committed tests after freezing)

- 2026-10-24 19:55 KST (implementation, not an amendment): `code/prereg_q4_test.py` implements §3 P1–P3 literally and runs twice daily after the monitor (launchd `com.jihwanw.q4monitor`, `code/daily_q4_check.sh`), writing `results/prereg_q4_results.json` and `paper/reviews/PREREG_Q4_STATUS.md` and posting a desktop notification when a next result arrives or the 2026-11-20 deadline passes. It recomputes the §1 baseline from `results/offer_master_v3.json` and stops if the recomputed groups differ from the frozen table (they do not). Conditioning events (§4) are recorded by hand in `replication/preregistration/Q4_CONDITIONING_FLAGS.json`. At the time of writing the monitor log held zero next-cycle filings. The Q3 launchd job was retired the same day (its cycle complete).

## Pre-freeze updates (draft still open)

- 2026-10-19: title line, BCRED and OSCF rows and the P3 note updated to the verified offer master (`results/offer_master_v3.json`); group assignments unchanged except OSCF (excluded → never gated). Recomputed table (latest result per fund filed by 2026-10-09): OCIC 91%, OTIC 93%, ASIF 74%, GCRED 69% stock-dominated; ADS 36%, HLEND 31%, BCRED 0% flow-dominated; FPCF, PCAP, OSCF never gated.

- 2026-10-23 09:55 KST (after freeze; does not touch P1--P3): the manuscript's working title now ends "2023--2026" instead of "2024--2026", to match the sample's first offers (late 2023).

- 2026-11-27 15:5x KST (implementation, not an amendment; after the 2026-11-20 deadline): the monitor's parser had logged five final amendments filed by the deadline with no accepted-share count, so `prereg_q4_test.py` had excluded them from P1–P3 (status of 2026-11-27 10:11: n = 5, "pending: FPCF, GCRED, OCIC, OSCF, PCAP"). Reading the five filings on EDGAR shows all five are final amendments reporting results: OCIC 2026-10-26 (0001628280-26-067327; "accepted for purchase 101,609,211. Shares on a pro rata basis", a stray period after the number that split the sentence); FPCF 2026-10-28 (0001193125-26-436362), PCAP 2026-11-04 (0001911066-26-000112), GCRED 2026-11-10 (0001930087-26-000124) and OSCF 2026-11-13 (0001193125-26-461006), each stating "accepted for purchase 100% of the … Shares … validly tendered", which is accepted = tendered under definition D2 of the manuscript and the `full_fill` convention of the offer master. Fix in `code/monitor_q4_filings.py` (tolerate the stray period; map the 100%/all-accepted sentence to accepted = tendered; `--reparse-missing` re-parses logged entries with accepted = None, keeping the original parse under `original_parse`), then `prereg_q4_test.py` re-run unchanged. Committed sample is now all ten funds (7 of 7 gated). Results: P1(a) g < 0 at OCIC (−0.147), OTIC (−0.012), GCRED (−0.013); ASIF +0.000; P1(b) mean g stock − flow = +0.084, exact one-sided permutation p = 0.971 (35 assignments); P3 (n = 10) b = +0.164 (HC1 s.e. 0.125, two-sided p 0.189; exact permutation p 0.950), c = +0.004 (p 0.940). Superseded outputs kept in `results/_superseded/` (prereg_q4_results_before_parserfix_2026-11-27T1011.json, q4_monitor_log_before_parserfix_2026-11-27.json, PREREG_Q4_STATUS_before_parserfix_2026-11-27T1011.md). Tests P1–P3, groups and the deadline are unchanged.

- 2026-11-27 21:4x KST (implementation, not an amendment; found by the first JPM cross-review of the same evening): the monitor had logged ASIF's SC TO-I/A of 2026-11-17 (0001104659-26-129092) as ASIF's next result. Read on EDGAR, that filing is "Amendment No. 3 (the 'Amended Final Amendment') … to correct certain information contained in Amendment No. 2 … filed … on September 25, 2026 in connection with a third-party administrative error" and states "The Offer expired at 4:00 p.m., Eastern Time, on September 18, 2026": a corrected final of the **baseline** offer (50,412,264 tendered and 19,268,702 accepted, against 50,400,325 / 19,264,139 in Amendment No. 2), not the December-cycle result that §1 expected in late December. Fix: `monitor_q4_filings.py` now records each filing's stated expiry ("The Offer expired … on <date>") and whether it says it corrects an earlier amendment (`--reparse-all` re-parsed the ten logged entries; every other fund's next result states an expiry after its baseline offer: FPCF and BCRED 2026-08-31, HLEND 09-04, OSCF 09-11, ADS 09-14, PCAP 09-28, OCIC and OTIC 09-30, GCRED 10-28); `prereg_q4_test.py` admits a next result only if its stated expiry is after the baseline offer's scheduled expiry, and lists the ASIF filing under "other new filings (not used)". The committed sample is therefore **nine funds (6 of 7 gated); ASIF is a late filer under §5** (its December offer's result expected ~2026-12-28; to be reported in the addendum if it arrives before resubmission). Results (P1–P3 unchanged): P1(a) g < 0 at all three stock-dominated funds that reported (OCIC −0.147, OTIC −0.012, GCRED −0.013); P1(b) mean g stock − flow = +0.070, exact one-sided permutation p = 0.950 (20 assignments, minimum 0.050); P2 floor ≤ 2× 2025 mean at OCIC and OTIC, not at GCRED; P3 (n = 9) b = +0.135 (HC1 s.e. 0.144, two-sided p 0.346; exact permutation p 0.889 over 362,880 permutations), c = +0.010 (p 0.875), R² = 0.28. The direction of every result is as before the fix. The ASIF baseline keeps the Amendment No. 2 values (the offer master was built from filings through 2026-10-16); the correction raises its tendered count by 11,939 shares (0.02%) and its accepted count by 4,563 shares, which changes no group, bound or statistic at the reported precision. Superseded outputs: `results/_superseded/prereg_q4_results_before_expiryfix_2026-11-27T2145.json`, `q4_monitor_log_before_expiryfix_2026-11-27T2145.json`, `PREREG_Q4_STATUS_before_expiryfix_2026-11-27T2145.md`.
