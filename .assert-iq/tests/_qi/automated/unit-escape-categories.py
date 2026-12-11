#!/usr/bin/env python3
"""
UNIT: escapes-by-RCA-category report (.assert-iq/analysis/escape-categories.py).

WHY THIS EXISTS

Schema 0.3.0 gave escape.analysis signals an `rca_category`, and the reason to
carry it at all is the trend: which root causes keep producing escapes. This
script is the first, and only, consumer, and /measure-qi-impact embeds its
output in a VP dashboard. A miscount there is a confident wrong number in front
of the people who fund the work, so every counting rule in the script's
docstring is pinned here:

  C  Counting: quarter by observed_at, one record per defect (status
     precedence, then last read), only proposed/confirmed carry a category,
     the terminal "not a defect" category is never an escape, categories split
     by taxonomy revision, repeated-category flag at the pattern threshold.
  E  Empty states say what is missing; they never render as zeros.
  H  HTML is a self-contained, escaped <section>.
  R  Reader: the stdlib taxonomy parser (used when PyYAML is absent) reads the
     shipped template; the CLI exits 2 on bad usage.
  F  Every fixture payload validates against signal-schema.json, so the
     fixtures cannot drift from the real signal.

PORTABILITY: stdlib only. Run from the repo root.
"""

import importlib.util
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SCRIPT = ROOT / ".assert-iq" / "analysis" / "escape-categories.py"
SCHEMA = ROOT / ".assert-iq" / "signal-schema.json"
TEMPLATE = ROOT / ".assert-iq" / "rca-taxonomy.template.yaml"
REF = "example: RCA Selection Guide for Bug Reporting, v1"
OLD_REF = "example: RCA Selection Guide for Bug Reporting, v0"

PASSED = 0
FAILED = 0


def ok(msg):
    global PASSED
    PASSED += 1
    print("✅ " + msg)


def bad(msg, detail=""):
    global FAILED
    FAILED += 1
    print("❌ " + msg)
    if detail:
        print("     " + str(detail))


def check(label, cond, detail=""):
    (ok if cond else (lambda m: bad(m, detail)))(label)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sig(did, status, category, observed, ref=REF, **extra):
    ea = {"defect_id": did, "tracker_system": "jira", "rca_status": status,
          "causal_chain_stop_reason": "evidence_exhausted", "rca_taxonomy_ref": ref,
          "gap_summary": "SECRET-GAP-TEXT"}
    if observed is not None:
        ea["observed_at"] = observed
    if category is not None:
        ea["rca_category"] = category
    ea.update(extra)
    return {"run_id": "r-" + did, "commit_sha": "abc", "maturity_tier": "mid",
            "signal_type": "escape.analysis", "escape_analysis": ea}


def main():
    print("=== UNIT: escapes by RCA category ===")
    ec = load("escape_categories", SCRIPT)
    rec = ec._recorder()
    validator = load("escape_schema_test", HERE / "unit-escape-analysis-schema.py")
    schema = json.load(open(SCHEMA, encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix="aiq-rca-"))
    try:
        return run(ec, rec, validator, schema, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run(ec, rec, validator, schema, tmp):
    taxonomy = ec.load_taxonomy(TEMPLATE, rec)

    # ---- fixtures ---------------------------------------------------------
    main_lines = [
        sig("A-1", "confirmed", "Acceptance Criteria", "2026-10-03T00:00:00Z"),
        sig("A-2", "proposed", "Acceptance Criteria", "2026-11-03T00:00:00Z"),
        sig("A-3", "proposed", "Regression", "2026-12-31T23:59:59Z"),      # last second of Q4
        sig("A-4", "pending", None, "2026-12-01T00:00:00Z"),
        sig("A-5", "proposed", "Acceptance Criteria", "2026-08-01T00:00:00Z"),  # Q3: trend only
        sig("A-6", "proposed", "Regression", "2027-01-01T00:00:00Z"),      # Q1 next year: out
        sig("A-7", "proposed", "Invalid Bug", "2026-11-10T00:00:00Z"),     # terminal: never counted
        sig("A-8", "proposed", "Data Issue", None),                        # undated
        sig("A-9", "confirmed", "Acceptance Criteria", "2026-11-20T00:00:00Z", ref=OLD_REF),
        sig("A-10", "not_applicable", None, "2026-10-15T00:00:00Z"),
        sig("A-2", "confirmed", "Acceptance Criteria", "2026-11-03T00:00:00Z"),  # upgrade: wins
        sig("A-1", "pending", None, "2026-10-03T00:00:00Z"),                     # downgrade: loses
        sig("A-11", "confirmed", "Acceptance Criteria", "2026-12-02T00:00:00Z"),
        {"run_id": "x", "commit_sha": "c", "maturity_tier": "mid", "signal_type": "pr.risk_assessed"},
    ]
    sink = tmp / "sink"
    (sink / "2026").mkdir(parents=True)
    (sink / "2026" / "escapes.jsonl").write_text(
        "\n".join(json.dumps(x) for x in main_lines) + "\n{not json\n", encoding="utf-8")
    (sink / "batch.json").write_text(json.dumps([
        sig("A-12", "proposed", "<script>alert(1)</script>", "2026-10-20T00:00:00Z"),
    ]), encoding="utf-8")

    # ---- F: fixtures are real signals -------------------------------------
    invalid = []
    for p in main_lines[:-1]:
        errs = validator.validate(p, schema)
        if errs:
            invalid.append((p["escape_analysis"]["defect_id"], errs[0]))
    check("F1: every fixture payload validates against signal-schema.json", not invalid, invalid)

    # ---- C: counting ------------------------------------------------------
    r = ec.build_report(sink, taxonomy, "2026-Q4", 4, 3)
    t = r["totals"]
    check("C1: status ok", r["status"] == "ok", r["status"])
    check("C2: signals read = 14 escape.analysis records, .jsonl and .json (other types ignored)",
          t["escape_signals_read"] == 14, t["escape_signals_read"])
    check("C3: malformed line counted as unreadable, not dropped silently",
          t["unreadable_records"] == 1, t["unreadable_records"])
    check("C4: re-analyzed defects collapsed to one record each",
          t["duplicates_collapsed"] == 2, t["duplicates_collapsed"])
    check("C5: undated escape counted as undated, in no quarter", t["undated"] == 1, t["undated"])
    check("C6: terminal category excluded from escapes", t["excluded_terminal"] == 1
          and "Invalid Bug" not in json.dumps(r["by_taxonomy"]), t)
    # In Q4: A-1 conf, A-2 conf, A-3 prop, A-4 pend, A-9 conf(old), A-10 n/a, A-11 conf, A-12 prop
    check("C7: escapes in period = 8 (31 Dec in, 1 Jan out, Aug out)",
          t["escapes_in_period"] == 8, t["escapes_in_period"])
    check("C8: status split confirmed 4 / proposed 2 / pending 1 / n/a 1",
          (t["confirmed"], t["proposed"], t["pending"], t["not_applicable"]) == (4, 2, 1, 1), t)

    blocks = {b["taxonomy_ref"]: {c["category"]: c for c in b["categories"]} for b in r["by_taxonomy"]}
    ac = blocks.get(REF, {}).get("Acceptance Criteria", {})
    check("C9: precedence — A-1 stays confirmed, A-2 upgraded to confirmed",
          (ac.get("confirmed"), ac.get("proposed"), ac.get("defect_ids")) == (3, 0, ["A-1", "A-11", "A-2"]), ac)
    check("C10: same label under another taxonomy revision is a separate group",
          blocks.get(OLD_REF, {}).get("Acceptance Criteria", {}).get("total") == 1, list(blocks))
    check("C11: implicates comes from the current taxonomy only",
          ac.get("implicates") == "refinement"
          and blocks[OLD_REF]["Acceptance Criteria"]["implicates"] is None, ac)
    check("C12: repeated flag at the pattern threshold (3)",
          ac.get("repeated") is True and blocks[REF]["Regression"]["repeated"] is False)
    check("C13: share is of categorized escapes (3 of 6 = 50.0%)", ac.get("share_pct") == 50.0, ac)
    check("C14: rows sorted by total, descending",
          [c["category"] for c in r["by_taxonomy"][0]["categories"]][0] == "Acceptance Criteria")
    series = {(s["taxonomy_ref"], s["category"]): s["counts"] for s in r["trend"]["series"]}
    check("C15: trend spans 2026-Q1..Q4 and puts the August escape in Q3",
          r["trend"]["quarters"] == ["2026-Q1", "2026-Q2", "2026-Q3", "2026-Q4"]
          and series.get((REF, "Acceptance Criteria")) == [0, 0, 1, 3], series)
    check("C16: trend crosses a year boundary",
          ec.previous_quarters("2027-Q1", 3) == ["2026-Q3", "2026-Q4", "2027-Q1"])
    out = json.dumps(r)
    check("C17: no free text from the signal reaches the report (gap_summary)",
          "SECRET-GAP-TEXT" not in out)

    # ---- H: html ----------------------------------------------------------
    h = ec.render_html(r)
    check("H1: HTML is one <section> with a labelled heading",
          h.startswith('<section class="qi-rca" aria-labelledby="qi-rca-h">') and h.endswith("</section>"))
    check("H2: category text is HTML-escaped",
          "<script>" not in h and "&lt;script&gt;" in h)
    check("H3: HTML names proposed categories as provisional and the refinement share",
          "provisional" in h and "how stories are refined" in h)
    check("H4: HTML carries no defect IDs (dashboard is aggregate-only)", "A-11" not in h)

    # ---- E: empty states --------------------------------------------------
    def status_of(lines, name):
        d = tmp / name
        d.mkdir()
        (d / "s.jsonl").write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
        return ec.build_report(d, taxonomy, "2026-Q4", 4, 3)

    e1 = ec.build_report(tmp / "missing", taxonomy, "2026-Q4", 4, 3)
    check("E1: missing sink → no_signals", e1["status"] == "no_signals", e1["status"])
    eh = ec.render_html(e1)
    check("E2: empty HTML states the gap in words, no table, no zeros",
          'role="status"' in eh and "<table" not in eh and ">0<" not in eh)
    e3 = status_of([main_lines[-1]], "other-types")
    check("E3: only other signal types → no_signals", e3["status"] == "no_signals", e3["status"])
    e4 = status_of([sig("Q-1", "proposed", "Regression", "2026-05-01T00:00:00Z")], "out-of-period")
    check("E4: nothing observed in the quarter → no_escapes_in_period",
          e4["status"] == "no_escapes_in_period", e4["status"])
    e5 = status_of([sig("N-1", "not_applicable", None, "2026-10-01T00:00:00Z")], "no-tax")
    check("E5: all not_applicable → no_taxonomy", e5["status"] == "no_taxonomy", e5["status"])
    e6 = status_of([sig("P-1", "pending", None, "2026-10-01T00:00:00Z")], "pending")
    check("E6: all pending → no_categories_yet", e6["status"] == "no_categories_yet", e6["status"])

    # ---- R: readers and CLI -----------------------------------------------
    cats = ec._parse_category_list(TEMPLATE.read_text(encoding="utf-8"), rec)
    check("R1: stdlib parser reads all 9 template categories with implicates",
          len(cats) == 9 and all(c.get("name") and c.get("implicates") for c in cats),
          [c.get("name") for c in cats])
    sub = rec._parse_config_subset(TEMPLATE.read_text(encoding="utf-8"))
    check("R2: stdlib reader finds terminal_category and source",
          sub.get("terminal_category") == "Invalid Bug" and sub.get("source") == REF, sub)
    saved = sys.modules.get("yaml", "absent")
    sys.modules["yaml"] = None  # makes `import yaml` raise ImportError
    try:
        no_yaml = ec.load_taxonomy(TEMPLATE, rec)
    finally:
        if saved == "absent":
            sys.modules.pop("yaml", None)
        else:
            sys.modules["yaml"] = saved
    check("R2b: load_taxonomy without PyYAML matches the result with it (when installed)",
          no_yaml["present"] and no_yaml["terminal_category"] == "Invalid Bug"
          and no_yaml["source"] == REF and len(no_yaml["implicates"]) == 9
          and no_yaml["implicates"] == taxonomy["implicates"], no_yaml)
    check("R3: absent taxonomy file → present is false",
          ec.load_taxonomy(tmp / "nope.yaml", rec)["present"] is False)
    check("R4: quarter bounds for Q4 and Q1",
          [d.isoformat() for d in ec.quarter_bounds("2026-Q4")] == ["2026-10-01", "2026-12-31"]
          and [d.isoformat() for d in ec.quarter_bounds("2027-Q1")] == ["2027-01-01", "2027-03-31"])
    cwd = os.getcwd()
    try:
        os.chdir(ROOT)
        import io, contextlib
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc_bad = ec.main(["--quarter", "2026-Q5"])
        outfile = tmp / "out.json"
        rc_ok = ec.main(["--quarter", "2026-Q4", "--sink", str(sink),
                         "--taxonomy", str(TEMPLATE), "--output", str(outfile)])
        parsed = json.loads(outfile.read_text(encoding="utf-8"))
    finally:
        os.chdir(cwd)
    check("R5: CLI exits 2 on a malformed quarter", rc_bad == 2, rc_bad)
    check("R6: CLI exits 0 and writes parseable JSON", rc_ok == 0 and parsed["status"] == "ok")

    print("")
    print("Results: %d PASS, %d FAIL" % (PASSED, FAILED))
    return 0 if FAILED == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
