#!/usr/bin/env python3
"""
Assert.IQ escapes-by-RCA-category report.

The first consumer of the `escape.analysis` signal (signal-schema 0.3.0+).
Reads those signals from the signal sink and counts escapes per root-cause
category for a reporting quarter, with a trend over the preceding quarters.
`/measure-qi-impact` embeds the result in its dashboard. This script is the
single implementation: the skill must not re-count by hand.

Usage:
    python3 escape-categories.py [--quarter 2026-Q4] [--trend-quarters 4]
                                 [--format json|html] [--output FILE]
                                 [--sink DIR] [--taxonomy FILE] [--config FILE]

On Windows use `python` or `py -3` (the python.org installer ships no
python3.exe).

COUNTING RULES (each one is a decision, so each one is written down)

  * Period: an escape belongs to the quarter of its `observed_at`, the date it
    surfaced. Records with no parseable `observed_at` are counted as `undated`
    and left out of every quarter rather than guessed into one.
  * One defect, one count: a defect analyzed more than once keeps a single
    record. Precedence is confirmed > proposed > pending > not_applicable,
    then the last one read (files in sorted path order, lines in order).
  * Only `proposed` and `confirmed` records have a category. `pending` and
    `not_applicable` are reported as totals, never as a category.
  * The taxonomy's `terminal_category` ("not a defect") is never counted as an
    escape, even if a record carrying it reaches the sink.
  * Categories are grouped by `rca_taxonomy_ref`, so a label from one taxonomy
    revision is never merged with the same label from another.
  * Empty is not zero: with no escape signals, no taxonomy, or no escapes in
    the quarter, `status` says which, and the HTML says it in words.

Output carries categories, counts and defect IDs only (the signal itself
carries nothing else). Exit code 0, including the empty states; 2 on a usage
or environment error.

Stdlib only.
"""

import argparse
import html
import importlib.util
import json
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

_HERE = Path(__file__).resolve().parent
STATUS_RANK = {"not_applicable": 0, "pending": 1, "proposed": 2, "confirmed": 3}
DEFAULT_SINK = ".assert-iq/runs/"
DEFAULT_TAXONOMY = ".assert-iq/rca-taxonomy.yaml"
DEFAULT_THRESHOLD = 3


# ---------------------------------------------------------------------------
# Config and taxonomy (reuses verdict-recorder's stdlib YAML subset reader)
# ---------------------------------------------------------------------------

def _recorder():
    spec = importlib.util.spec_from_file_location("verdict_recorder", _HERE / "verdict-recorder.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _get(cfg, dotted, default=None):
    cur = cfg
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return default if cur in (None, "") else cur


def load_taxonomy(path, rec):
    """Return {present, source, terminal_category, implicates{name: value}}.

    The subset reader drops block sequences, so `categories` is read by a
    small parser for the template's shape: a list of flat `key: value` maps.
    """
    info = {"path": str(path), "present": False, "source": None,
            "terminal_category": None, "implicates": {}}
    p = Path(path)
    if not p.is_file():
        return info
    raw = p.read_text(encoding="utf-8-sig")
    try:
        import yaml  # optional
        doc = yaml.safe_load(raw) or {}
        cats = doc.get("categories") or []
    except ImportError:
        doc = rec._parse_config_subset(raw)
        cats = _parse_category_list(raw, rec)
    names = [c.get("name") for c in cats if isinstance(c, dict) and c.get("name")]
    info["present"] = bool(names)
    info["source"] = doc.get("source") or None
    info["terminal_category"] = doc.get("terminal_category") or None
    info["implicates"] = {c["name"]: c.get("implicates") for c in cats
                          if isinstance(c, dict) and c.get("name")}
    return info


def _parse_category_list(raw, rec):
    items, cur, in_block, item_indent = [], None, False, None
    for line in raw.splitlines():
        content = rec._strip_comment(line).rstrip()
        if not content.strip():
            continue
        indent = len(content) - len(content.lstrip(" "))
        text = content.strip()
        if indent == 0:
            in_block = text.startswith("categories:")
            continue
        if not in_block:
            continue
        if text.startswith("- "):
            cur = {}
            items.append(cur)
            item_indent = indent
            text = text[2:].strip()
        elif cur is None or indent <= item_indent:
            continue
        key, sep, value = text.partition(":")
        if sep:
            cur[key.strip()] = rec._coerce_scalar(value)
    return items


# ---------------------------------------------------------------------------
# Signals
# ---------------------------------------------------------------------------

def iter_payloads(sink):
    """Yield (payload, unreadable_count_delta) from *.json and *.jsonl."""
    root = Path(sink)
    if not root.is_dir():
        return
    for f in sorted(p for p in root.rglob("*") if p.suffix in (".json", ".jsonl") and p.is_file()):
        try:
            text = f.read_text(encoding="utf-8-sig")
        except OSError:
            yield None
            continue
        if f.suffix == ".jsonl":
            for line in text.splitlines():
                if line.strip():
                    try:
                        yield json.loads(line)
                    except json.JSONDecodeError:
                        yield None
        else:
            try:
                doc = json.loads(text)
            except json.JSONDecodeError:
                yield None
                continue
            for item in (doc if isinstance(doc, list) else [doc]):
                yield item


def parse_ts(raw):
    if not isinstance(raw, str) or not raw:
        return None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def quarter_of(dt):
    return "%d-Q%d" % (dt.year, (dt.month - 1) // 3 + 1)


def quarter_bounds(q):
    m = re.fullmatch(r"(\d{4})-Q([1-4])", q or "")
    if not m:
        raise ValueError("quarter must look like 2026-Q4, got %r" % q)
    y, n = int(m.group(1)), int(m.group(2))
    start = date(y, 3 * n - 2, 1)
    end = date(y + (n == 4), 1 if n == 4 else 3 * n + 1, 1)
    return start, date.fromordinal(end.toordinal() - 1)


def previous_quarters(q, count):
    y, n = int(q[:4]), int(q[-1])
    out = []
    for _ in range(count):
        out.append("%d-Q%d" % (y, n))
        n -= 1
        if n == 0:
            y, n = y - 1, 4
    return list(reversed(out))


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def build_report(sink, taxonomy, quarter, trend_quarters, threshold):
    totals = {"escape_signals_read": 0, "duplicates_collapsed": 0,
              "unreadable_records": 0, "undated": 0, "excluded_terminal": 0}
    latest = {}  # defect_id -> record
    for payload in iter_payloads(sink):
        if payload is None:
            totals["unreadable_records"] += 1
            continue
        if not isinstance(payload, dict) or payload.get("signal_type") != "escape.analysis":
            continue
        ea = payload.get("escape_analysis")
        if not isinstance(ea, dict) or not ea.get("defect_id"):
            totals["unreadable_records"] += 1
            continue
        totals["escape_signals_read"] += 1
        key = ea["defect_id"]
        if key in latest:
            totals["duplicates_collapsed"] += 1
            if STATUS_RANK.get(ea.get("rca_status"), -1) < STATUS_RANK.get(latest[key].get("rca_status"), -1):
                continue
        latest[key] = ea

    start, end = quarter_bounds(quarter)
    trend_keys = previous_quarters(quarter, trend_quarters)
    terminal = taxonomy["terminal_category"]
    status_counts = {s: 0 for s in STATUS_RANK}
    groups = {}  # (ref, category) -> {confirmed, proposed, defect_ids}
    trend = {}   # (ref, category) -> {quarter: n}

    for ea in latest.values():
        observed = parse_ts(ea.get("observed_at"))
        if observed is None:
            totals["undated"] += 1
            continue
        q = quarter_of(observed)
        status = ea.get("rca_status")
        category = ea.get("rca_category")
        if terminal and category == terminal:
            if q == quarter:
                totals["excluded_terminal"] += 1
            continue
        if q == quarter and status in status_counts:
            status_counts[status] += 1
        if status not in ("proposed", "confirmed") or not category:
            continue
        key = (ea.get("rca_taxonomy_ref") or None, category)
        if q in trend_keys:
            trend.setdefault(key, {k: 0 for k in trend_keys})[q] += 1
        if q == quarter:
            g = groups.setdefault(key, {"confirmed": 0, "proposed": 0, "defect_ids": []})
            g[status] += 1
            g["defect_ids"].append(ea["defect_id"])

    categorized = status_counts["proposed"] + status_counts["confirmed"]
    in_period = sum(status_counts.values())
    by_ref = {}
    for (ref, cat), g in groups.items():
        total = g["confirmed"] + g["proposed"]
        known = ref == taxonomy["source"] or ref is None
        by_ref.setdefault(ref, []).append({
            "category": cat,
            "implicates": taxonomy["implicates"].get(cat) if known else None,
            "confirmed": g["confirmed"],
            "proposed": g["proposed"],
            "total": total,
            "share_pct": round(100.0 * total / categorized, 1) if categorized else 0.0,
            "repeated": total >= threshold,
            "defect_ids": sorted(g["defect_ids"]),
        })
    by_taxonomy = []
    for ref in sorted(by_ref, key=lambda r: (r is None, r or "")):
        rows = sorted(by_ref[ref], key=lambda r: (-r["total"], r["category"]))
        by_taxonomy.append({"taxonomy_ref": ref, "categories": rows})

    implicates_summary = {}
    for block in by_taxonomy:
        for row in block["categories"]:
            label = row["implicates"] or "unknown"
            implicates_summary[label] = implicates_summary.get(label, 0) + row["total"]

    if totals["escape_signals_read"] == 0:
        status, message = "no_signals", (
            "No escape.analysis signals found in %s. Run /analyze-escaped-defect with the "
            "signal sink wired (config: signals.sink) to populate this section." % sink)
    elif in_period == 0:
        status, message = "no_escapes_in_period", (
            "No analyzed escapes were observed in %s." % quarter)
    elif categorized == 0 and status_counts["not_applicable"] == in_period:
        status, message = "no_taxonomy", (
            "Escapes in %s were analyzed without an RCA taxonomy, so none has a category. "
            "Create .assert-iq/rca-taxonomy.yaml from the template to enable it." % quarter)
    elif categorized == 0:
        status, message = "no_categories_yet", (
            "Escapes in %s have no category yet (pending)." % quarter)
    else:
        status, message = "ok", None

    totals.update({
        "escapes_in_period": in_period,
        "categorized": categorized,
        "confirmed": status_counts["confirmed"],
        "proposed": status_counts["proposed"],
        "pending": status_counts["pending"],
        "not_applicable": status_counts["not_applicable"],
    })
    return {
        "report": "escapes_by_rca_category",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "period": {"quarter": quarter, "start": start.isoformat(), "end": end.isoformat()},
        "status": status,
        "message": message,
        "sink": str(sink),
        "taxonomy": {k: taxonomy[k] for k in ("path", "present", "source", "terminal_category")},
        "pattern_threshold": threshold,
        "totals": totals,
        "by_taxonomy": by_taxonomy,
        "implicates_summary": implicates_summary,
        "trend": {
            "quarters": trend_keys,
            "series": [
                {"taxonomy_ref": ref, "category": cat, "counts": [counts[k] for k in trend_keys]}
                for (ref, cat), counts in sorted(trend.items(), key=lambda kv: (kv[0][0] or "", kv[0][1]))
            ],
        },
    }


def render_html(r):
    """A self-contained <section> for the /measure-qi-impact dashboard."""
    e = lambda v: html.escape("" if v is None else str(v), quote=True)
    t = r["totals"]
    out = ['<section class="qi-rca" aria-labelledby="qi-rca-h">',
           '<h2 id="qi-rca-h">Escapes by root-cause category — %s</h2>' % e(r["period"]["quarter"])]
    if r["status"] != "ok":
        out.append('<p class="qi-rca-empty" role="status">%s</p>' % e(r["message"]))
        out.append("</section>")
        return "\n".join(out)
    out.append('<p>%d escapes observed in the quarter: %d with a category (%d confirmed by the bug '
               'owner, %d proposed), %d pending, %d analyzed without a taxonomy.</p>'
               % (t["escapes_in_period"], t["categorized"], t["confirmed"], t["proposed"],
                  t["pending"], t["not_applicable"]))
    quarters = r["trend"]["quarters"]
    series = {(s["taxonomy_ref"], s["category"]): s["counts"] for s in r["trend"]["series"]}
    for block in r["by_taxonomy"]:
        ref = block["taxonomy_ref"]
        out.append('<table class="qi-rca-table">')
        out.append("<caption>Taxonomy: %s</caption>" % e(ref or "unrecorded revision"))
        out.append('<thead><tr><th scope="col">Category</th><th scope="col">Points at</th>'
                   '<th scope="col">Confirmed</th><th scope="col">Proposed</th>'
                   '<th scope="col">Share</th><th scope="col">Trend (%s to %s)</th></tr></thead><tbody>'
                   % (e(quarters[0]), e(quarters[-1])))
        for row in block["categories"]:
            flag = ' <strong class="qi-rca-repeated">repeated</strong>' if row["repeated"] else ""
            trend = " → ".join(str(n) for n in series.get((ref, row["category"]), []))
            out.append('<tr><th scope="row">%s%s</th><td>%s</td><td>%d</td><td>%d</td>'
                       '<td>%.1f%%</td><td>%s</td></tr>'
                       % (e(row["category"]), flag, e(row["implicates"] or "—"), row["confirmed"],
                          row["proposed"], row["share_pct"], e(trend)))
        out.append("</tbody></table>")
    refinement = r["implicates_summary"].get("refinement", 0)
    if refinement:
        out.append('<p class="qi-rca-note">%d of %d categorized escapes trace to how stories are '
                   'refined (acceptance criteria, requirements), not to a component.</p>'
                   % (refinement, t["categorized"]))
    if t["proposed"]:
        out.append('<p class="qi-rca-note">Proposed categories await bug-owner confirmation in the '
                   'tracker; treat them as provisional.</p>')
    out.append("</section>")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Escapes by RCA category (escape.analysis signals)")
    ap.add_argument("--quarter", help="Reporting quarter, e.g. 2026-Q4 (default: the current quarter, UTC)")
    ap.add_argument("--trend-quarters", type=int, default=4, help="Quarters in the trend, including --quarter")
    ap.add_argument("--format", choices=["json", "html"], default="json")
    ap.add_argument("--output", help="Write here instead of stdout")
    ap.add_argument("--config", default=".assert-iq/config.yaml")
    ap.add_argument("--sink", help="Signal sink directory (default: config signals.sink.path)")
    ap.add_argument("--taxonomy", help="RCA taxonomy file (default: config escape_analysis.rca.taxonomy_path)")
    args = ap.parse_args(argv)

    try:
        rec = _recorder()
        cfg = rec.load_config(args.config) or {}
        quarter = args.quarter or quarter_of(datetime.now(timezone.utc))
        quarter_bounds(quarter)
        if args.trend_quarters < 1:
            raise ValueError("--trend-quarters must be at least 1")
    except Exception as exc:  # noqa: BLE001 — environment or usage error
        print("escape-categories: %s" % exc, file=sys.stderr)
        return 2

    sink = args.sink or _get(cfg, "signals.sink.path", DEFAULT_SINK)
    tax_path = args.taxonomy or _get(cfg, "escape_analysis.rca.taxonomy_path", DEFAULT_TAXONOMY)
    threshold = _get(cfg, "escape_analysis.pattern_lookup.pattern_threshold", DEFAULT_THRESHOLD)
    taxonomy = load_taxonomy(tax_path, rec)
    report = build_report(sink, taxonomy, quarter, args.trend_quarters, int(threshold))
    text = render_html(report) if args.format == "html" else json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
