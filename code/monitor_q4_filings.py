"""
Q4-2026 (next-cycle) tender filing monitor for the pre-specified stock-vs-flow test
(replication/preregistration/PREREG_Q4_2026.md). Clone of monitor_q3_filings.py with a
new cutoff and log; the parser is unchanged. The Q3 monitor and h3_test.py are left as
they were so the manuscript's committed Q3 result stays reproducible.
Run daily: python3 code/monitor_q4_filings.py
"""
import json, re, sys, time, urllib.request
from pathlib import Path
from datetime import datetime
from html import unescape

BASE = Path(__file__).resolve().parent.parent
RESULTS = BASE / "results"
LOG = RESULTS / "q4_monitor_log.json"
UA = {"User-Agent": "Jihwan Woo jihwan.woo@kakao.com (academic research)"}

FUNDS = {"BCRED": "0001803498", "OCIC": "0001812554", "ADS": "0001837532",
         "HLEND": "0001838126", "ASIF": "0001918712", "OSCF": "0001872371",
         "FPCF": "0001920453", "GCRED": "0001930087", "PCAP": "0001911066",
         "OTIC": "0001869453"}
CUTOFF = "2026-09-26"   # after the last Q3-cycle result (ASIF 2026-09-25)

# expected next results-filing dates (from historical cadence, for reference)
EXPECTED = {"OCIC": "~2026-10-24", "OTIC": "~2026-10-24", "FPCF": "~2026-10-28",
            "BCRED": "~2026-11-02", "HLEND": "~2026-11-02", "ADS": "~2026-11-05",
            "PCAP": "~2026-11-05", "GCRED": "~2026-11-11", "OSCF": "~2026-11-13",
            "ASIF": "~2026-12-28"}

def get(url, as_json=True, retries=3):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            return json.loads(data) if as_json else data.decode(errors="replace")
        except Exception:
            if i == retries - 1:
                raise
            time.sleep(1.5 * (i + 1))

def strip_html(h):
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", h, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", unescape(t))

# 2026-11-27 parser fix (after the 2026-11-20 deadline; see PREREG_Q4_2026.md, implementation note of that date): (i) a stray period
# between the number and "Shares" ("accepted for purchase 101,609,211. Shares", OCIC SC TO-I/A 2026-10-26) is tolerated; (ii) a sentence
# stating acceptance of "100% of the Shares" (or "all" shares) validly tendered sets accepted = tendered, which is the manuscript's own
# definition of accepted shares (D2) and the convention the offer master already uses (full_fill). Before the fix four final amendments
# (FPCF 10-28, PCAP 11-04, GCRED 11-10, OSCF 11-13) and OCIC's (10-26) were logged with accepted = None and so fell out of P1–P3.
SHARE_NUM = re.compile(
    r"(?<![$\d.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?)\.?\s+(?:Class\s+[A-Z]+[-\s]*)?(?:common\s+)?[Ss]hares")
FULL_ACCEPT = re.compile(
    r"accepted\s+for\s+(?:purchase|repurchase)\s+(?:100\s*%|all)\s+of\s+the\s+(?:Class\s+[A-Z]+[^.]{0,80}?)?[Ss]hares"
    r"|(?:purchased|repurchased)\s+all\s+(?:validly\s+|properly\s+)?tendered", re.I)
# 2026-11-27 parser fix (ii), same day, after the first JPM cross-review: a result filing is attributed to the OFFER whose expiry it states,
# not to the fund's calendar. ASIF's SC TO-I/A of 2026-11-17 (0001104659-26-129092) is "Amendment No. 3 … to correct certain information
# contained in Amendment No. 2 … filed … on September 25, 2026 in connection with a third-party administrative error" and states "The Offer
# expired … on September 18, 2026": a corrected final of the baseline offer (50,412,264 tendered against 50,400,325 in Amendment No. 2),
# not the next offer's result. The parser now records the stated expiry ("expired at … on <date>") and whether the filing says it corrects
# an earlier amendment; prereg_q4_test.py uses the expiry to admit only results of offers that expired after the baseline offer.
EXPIRED = re.compile(r"(?:offer\s+expired|offer\s+will\s+expire|expiration\s+(?:date|time)\s+(?:of\s+the\s+offer\s+)?(?:was|is)).{0,90}?\bon\s+"
                     r"((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4})", re.I | re.S)
CORRECTS = re.compile(r"(?:to\s+correct|correct(?:s|ing)?\s+certain\s+information|administrative\s+error|amended\s+final\s+amendment)", re.I)


def _iso(mdy):
    return datetime.strptime(mdy.replace(",", ""), "%B %d %Y").strftime("%Y-%m-%d")

def parse_filing(cik, accession):
    acc = accession.replace("-", "")
    idx = get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc}/index.json")
    best = {"tendered": None, "accepted": None, "prorated_lang": False,
            "pct_requested": None, "pct_fulfilled": None, "evidence": [], "full_accept_lang": False,
            "stated_expiry": None, "corrects_earlier_amendment": False}
    for item in idx["directory"]["item"]:
        n = item["name"]
        if not n.lower().endswith((".htm", ".html")) or "index" in n.lower() \
           or "filingfees" in n.lower():
            continue
        try:
            text = strip_html(get(
                f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc}/{n}",
                as_json=False))
        except Exception:
            continue
        if re.search(r"pro\s*rata\s+basis|prorat", text, re.I):
            best["prorated_lang"] = True
        m_exp = EXPIRED.search(text)
        if m_exp and best["stated_expiry"] is None:
            try:
                best["stated_expiry"] = _iso(m_exp.group(1)); best["evidence"].append(("expiry", text[max(0, m_exp.start() - 60):m_exp.end() + 20]))
            except ValueError:
                pass
        if CORRECTS.search(text):
            best["corrects_earlier_amendment"] = True
        text = re.sub(r"(\d)\.\s+([Ss]hares)", r"\1 \2", text)   # stray period after a share count ("101,609,211. Shares") would split the sentence
        for s in re.split(r"(?<=\.)\s+", text):
            low = s.lower()
            nums = [float(m.group(1).replace(",", "")) for m in SHARE_NUM.finditer(s)]
            if re.search(r"(?:validly|properly)\s+tendered|were\s+tendered", low) and nums:
                tot = sum(nums)
                if best["tendered"] is None or tot > best["tendered"]:
                    best["tendered"] = tot
                    best["evidence"].append(("tendered", s[:300]))
            if re.search(r"accepted\s+for\s+(?:purchase|repurchase)|(?:has\s+)?(?:purchased|repurchased)\b", low) and nums:
                tot = sum(nums)
                if best["accepted"] is None or tot > best["accepted"]:
                    best["accepted"] = tot
                    best["evidence"].append(("accepted", s[:300]))
            if FULL_ACCEPT.search(s):
                best["full_accept_lang"] = True
                best["evidence"].append(("accepted_full", s[:300]))
            m = re.search(r"repurchase\s+requests?[^.]{0,120}?([\d.]+)\s*%\s+of\s+shares", s, re.I)
            if m:
                best["pct_requested"] = float(m.group(1))
                best["evidence"].append(("pct_requested", s[:300]))
        time.sleep(0.15)
    if best["accepted"] is None and best["full_accept_lang"] and best["tendered"]:
        best["accepted"] = best["tendered"]       # definition D2 of the manuscript: "accepted for purchase 100% of the Shares" => A = T
    return best

def reparse_missing(log, everything=False):
    """Re-parse logged filings whose accepted count is None (parser fix (i)); with everything=True re-parse all logged filings so that the
    stated expiry and the corrected-amendment flag (parser fix (ii)) are attached. The original parse is kept under 'original_parse'."""
    n = 0
    for e in log["new_filings"]:
        if everything or e.get("accepted") is None:
            r = parse_filing(FUNDS[e["fund"]], e["accession"])
            e["original_parse"] = {"tendered": e.get("tendered"), "accepted": e.get("accepted"), "parsed_at": e.get("parsed_at")}
            e.update({"tendered": r["tendered"], "accepted": r["accepted"],
                      "oversub_ratio": (round(r["tendered"] / r["accepted"], 3) if r["tendered"] and r["accepted"] else None),
                      "prorated_lang": r["prorated_lang"], "pct_requested": r["pct_requested"], "evidence": r["evidence"][:8],
                      "full_accept_lang": r["full_accept_lang"], "stated_expiry": r["stated_expiry"],
                      "corrects_earlier_amendment": r["corrects_earlier_amendment"], "reparsed_at": datetime.now().isoformat()})
            print(f"  re-parsed {e['fund']} {e['date']} {e['accession']}: tendered={r['tendered']}, accepted={r['accepted']}, "
                  f"expiry={r['stated_expiry']}, corrects_earlier={r['corrects_earlier_amendment']}")
            n += 1
    return n

if "--reparse-missing" in sys.argv or "--reparse-all" in sys.argv:
    log = json.loads(LOG.read_text())
    k = reparse_missing(log, everything="--reparse-all" in sys.argv)
    log["checks"].append({"at": datetime.now().isoformat(), "reparse_missing": k, "all": "--reparse-all" in sys.argv})
    LOG.write_text(json.dumps(log, indent=2))
    print(f"re-parsed {k} entries -> {LOG}")
    sys.exit(0)

log = json.loads(LOG.read_text()) if LOG.exists() else {"checks": [], "new_filings": []}
known = {(f["fund"], f["accession"]) for f in log["new_filings"]}

print(f"Q4 monitor — {datetime.now():%Y-%m-%d %H:%M} (cutoff {CUTOFF})")
found_any = False
for tick, cik in FUNDS.items():
    try:
        d = get(f"https://data.sec.gov/submissions/CIK{cik}.json")
    except Exception as e:
        print(f"  {tick}: submissions ERR {str(e)[:80]}")
        continue
    rec = d["filings"]["recent"]
    for form, acc, dt in zip(rec["form"], rec["accessionNumber"], rec["filingDate"]):
        if form == "SC TO-I/A" and dt > CUTOFF and (tick, acc) not in known:
            found_any = True
            print(f"  ★ NEW: {tick} SC TO-I/A filed {dt} — parsing...")
            r = parse_filing(cik, acc)
            ratio = (round(r["tendered"] / r["accepted"], 3)
                     if r["tendered"] and r["accepted"] else None)
            entry = {"fund": tick, "date": dt, "accession": acc,
                     "tendered": r["tendered"], "accepted": r["accepted"],
                     "oversub_ratio": ratio, "prorated_lang": r["prorated_lang"],
                     "pct_requested": r["pct_requested"],
                     "evidence": r["evidence"][:6],
                     "stated_expiry": r["stated_expiry"], "corrects_earlier_amendment": r["corrects_earlier_amendment"],
                     "parsed_at": datetime.now().isoformat()}
            log["new_filings"].append(entry)
            print(f"     tendered={r['tendered']}, accepted={r['accepted']}, "
                  f"ratio={ratio}, prorate_lang={r['prorated_lang']}")
    time.sleep(0.2)

if not found_any:
    print("  no new filings yet. Expected next:", EXPECTED)

log["checks"].append({"at": datetime.now().isoformat(), "found_new": found_any})
LOG.write_text(json.dumps(log, indent=2))
print(f"Log -> {LOG}")
