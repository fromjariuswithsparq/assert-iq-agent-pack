---
name: measure-qi-impact
mode: agent
description: "Generate quarterly business impact dashboard — measure ROI, escape reduction, triage savings"
---

# Measure QI Impact

Convert QI verdicts, coverage data, and flake records into **business metrics a VP buys on**.

## Inputs

- **Baseline metrics** (from `.assert-iq/business-metrics/baseline.json`)
  - Escape rate (per quarter, pre-QI)
  - Triage hours (per quarter, pre-QI)
  - Cycle time (days, PR→release, pre-QI)
  - Capture date of baseline
  
- **Reporting period** (default: quarterly, configurable in `config.yaml`)

- **Cost model** (from `config.yaml > business_metrics`)
  - Escape incident cost ($)
  - Engineer burden rate ($/hour)

- **Escape analyses** (optional) — `escape.analysis` signals written by
  `/analyze-escaped-defect` to the signal sink (`config.yaml > signals.sink.path`).
  Feeds the "Escapes by root-cause category" section.

## Procedure

1. **Load config:** Read `.assert-iq/config.yaml > business_metrics`
2. **Load baseline:** Read `.assert-iq/business-metrics/baseline.json`
3. **Query verdict archive:** Read all verdicts in reporting period from `.assert-iq/verdicts/archive/`
4. **Count metrics:**
   - Escapes prevented = count of "red" verdicts (verdicts that predicted risk)
   - Triage hours saved = flake investigation + rootcause analysis hours
   - Cycle time improvement = PR→release time delta vs baseline
5. **Compute ROI:**
   - Economic value = (escapes prevented × incident cost) + (triage hours saved × burden rate)
6. **Escapes by root-cause category:** run the helper for the reporting
   quarter, once per format:

   ```bash
   python3 .assert-iq/analysis/escape-categories.py --quarter YYYY-QN --output .assert-iq/business-metrics/reports/YYYY-QN-rca.json
   python3 .assert-iq/analysis/escape-categories.py --quarter YYYY-QN --format html --output .assert-iq/business-metrics/reports/YYYY-QN-rca.html
   ```

   (On Windows use `python` or `py -3`: the python.org installer ships no
   `python3.exe`.) Embed the HTML `<section>` in the dashboard as is, and put
   the JSON under `rca_categories` in the JSON report. **Do not re-count by
   hand**: the script is the single implementation of the counting rules
   (quarter by `observed_at`, one record per defect, only `proposed` /
   `confirmed` carry a category, the "not a defect" category never counts,
   categories split by taxonomy revision). When its `status` is not `ok`,
   the section states what is missing (no signals, no taxonomy, no escapes
   this quarter, none categorized yet). Show that sentence; never turn it
   into zeros.
7. **Generate dashboard:** 
   - **HTML output** → `.assert-iq/business-metrics/reports/YYYY-QN-report.html` (VP-ready, visually engaging)
   - **JSON output** → `.assert-iq/business-metrics/reports/YYYY-QN-report.json` (for trending)
8. **Return:** Markdown summary with link to HTML dashboard

## Output Format

### HTML Dashboard (`YYYY-QN-report.html`)

**Visual Design:**
- Hero section: "QI Business Impact — Q3 2026"
- Metric cards (4 columns, responsive):
  - **Escape Rate Improvement** — Baseline vs current (red→green), % delta, $XXX value
  - **Triage Hours Reclaimed** — Hours saved, $XXX value
  - **Cycle-Time Improvement** — Days delta, extra cycles/year
  - **ROI Per Defect** — Multiplier (16.7x), net value
- Summary bar: "YTD Total Economic Value: $850,000+"
- Section: **Escapes by root-cause category** — the helper's `<section>`:
  per-category confirmed / proposed counts, share, a four-quarter trend, a
  "repeated" flag at `escape_analysis.pattern_lookup.pattern_threshold`, and
  how many escapes trace to refinement rather than a component. Aggregate
  only: no defect IDs, no defect text, no names.
- Recommendation: "✅ Renew Assert.IQ"
- Footnote: "Full data in YYYY-QN-report.json"

**HTML Requirements:**
- Responsive design (mobile-friendly)
- CSS styling embedded (no external dependencies)
- Color scheme: green (improvement), red (baseline), neutral (data)
- Accessibility: semantic HTML, ARIA labels, high contrast
- Print-friendly CSS

### JSON Report (`YYYY-QN-report.json`)

```json
{
  "report_id": "2026-Q3",
  "period": "2026-07-01 to 2026-09-30",
  "generated_at": "2026-09-30T23:59:59Z",
  "baseline": {
    "escape_rate_per_quarter": 12,
    "triage_hours_per_quarter": 200,
    "cycle_time_days": 18,
    "capture_date": "2026-05-01"
  },
  "current_period": {
    "verdicts_analyzed": 127,
    "escape_rate_per_quarter": 8,
    "triage_hours_per_quarter": 80,
    "cycle_time_days": 16
  },
  "metrics": {
    "escape_reduction": {
      "baseline": 12,
      "current": 8,
      "prevented": 4,
      "percent_improvement": 33,
      "economic_value": 200000
    },
    "triage_hours_saved": {
      "investigation_hours": 45,
      "rootcause_analysis_hours": 75,
      "total_hours": 120,
      "burden_rate": 85,
      "economic_value": 10200
    },
    "cycle_time": {
      "baseline_days": 18,
      "current_days": 16,
      "improvement_percent": 11,
      "extra_cycles_per_year": 8
    },
    "roi_per_defect": 16.7
  },
  "rca_categories": {
    "status": "ok",
    "totals": { "escapes_in_period": 8, "categorized": 6, "confirmed": 4, "proposed": 2, "pending": 1, "not_applicable": 1 },
    "by_taxonomy": [
      { "taxonomy_ref": "RCA Selection Guide, v1",
        "categories": [ { "category": "Acceptance Criteria", "implicates": "refinement", "confirmed": 3, "proposed": 0, "total": 3, "share_pct": 50.0, "repeated": true } ] }
    ],
    "trend": { "quarters": ["2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3"], "series": ["..."] }
  },
  "total_economic_value": 850000,
  "ytd_total": 850000,
  "recommendation": "Renew Assert.IQ"
}
```

## Configuration (in `.assert-iq/config.yaml`)

```yaml
business_metrics:
  enabled: true
  escape_incident_cost: 50000          # Avg cost to business of one prod incident
  engineer_burden_rate: 85             # $/hour all-in (salary + benefits + overhead)
  baseline_path: .assert-iq/business-metrics/baseline.json
  reporting_period: quarterly          # monthly | quarterly | annual
  report_sink: .assert-iq/business-metrics/reports/
  auto_generate: quarterly             # or false (manual only)
```

## Implementation Notes

- **Data sources:**
  - Verdicts → `.assert-iq/verdicts/archive/YYYY/MM/verdicts-DD.jsonl`
  - Flake records → `signals.sink` (if configured) or fallback to zero
  - Cycle time → Git commit timestamps (PR created → merged) or CI logs
  - Escapes by RCA category → `escape.analysis` signals in `signals.sink`,
    counted by `.assert-iq/analysis/escape-categories.py` (stdlib only)
  
- **Non-blocking:** If baseline not found, report "Baseline not set; provide `.assert-iq/business-metrics/baseline.json` to enable ROI tracking"

- **Quarterly generation:** Automatic if `auto_generate: quarterly` in config (runs at quarter boundary, archives report)

- **Trending:** Each report appended to index; user can generate trend analysis over multiple quarters

## Renewal Talking Points (Embedded in Dashboard)

After metrics computed, include:
- "✅ We prevented X production incidents (saved $X)"
- "⏱️ We reclaimed X hours of triage time (worth $X)"
- "🚀 We released 8 extra times this year due to faster cycles"
- "📊 Measured ROI: 16.7x per defect prevented"
- "🎯 Next steps: Continue investment to expand to [adjacent team/service]"
