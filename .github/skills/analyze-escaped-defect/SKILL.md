---
name: analyze-escaped-defect
mode: agent
description: "Post-incident analysis — which signal layer should have caught it, link to original verdict, and prevent next time."
---

<!-- markdownlint-disable MD033 -->
<!--
HOW TO CUSTOMIZE THIS SKILL
===========================

This skill is a universal template. It works out of the box for **any
language, framework, platform, tracker, or team** — the four-layer signal
model and post-incident discipline are universal; only the integration
points change. You'll get sharper, faster reports if you fill in the
per-repo specifics below.

**How placeholders work**: `{{NAME}}` strings are **documentation
placeholders, not runtime variables** — nothing substitutes them
automatically. The agent reads this file, then reads
`.assert-iq/config.yaml` to find the corresponding key (cited next to
each placeholder). If the key is absent, the agent infers from repo
signals or asks you. Wire the values once in `.assert-iq/config.yaml`
and they flow into every skill that references them — no per-skill
editing required.

1. **Tracker** — `{{TRACKER_NAME}}` is your work-item system. Examples:
   - Azure DevOps (work item IDs like `AB#1234` or `#1234`)
   - Jira (keys like `PROJ-1234`)
   - GitHub Issues (`#1234`, `owner/repo#1234`)
   - GitLab Issues (`#1234`, `group/project#1234`)
   - Linear (`ENG-1234`)
   - Asana, Shortcut, ClickUp, Trello, monday.com — use whatever ID format
     your team links from commits and PRs
   Set this in `.assert-iq/config.yaml > tracker.system`.

2. **Tracker fetch path** — `{{TRACKER_MCP}}` is the mechanism the agent
   uses to pull the defect record. Options in priority order:
   - MCP server wired in `.assert-iq/config.yaml > mcp.<system>` (preferred
     when available — ADO, Jira, GitHub, GitLab, Linear all have MCPs).
   - CLI fallback (`gh issue view`, `glab issue view`, `az boards work-item
     show`, `jira issue view`).
   - Manual paste — the user provides the defect description and timeline
     inline. The skill still works; it just can't auto-fetch history.

3. **Incident / telemetry source** — `{{INCIDENT_SOURCE}}` is where the
   bug was first observed in production. Examples:
   - APM / observability: Datadog, New Relic, Dynatrace, Application
     Insights, Honeycomb, Sentry, Rollbar, Splunk
   - Customer-support tooling: Zendesk, Intercom, Salesforce Service Cloud
   - On-call paging: PagerDuty, Opsgenie, VictorOps
   - Internal dogfood / bug reports
   Specify the URL or query the analyst should consult.

4. **Test backlog destination** — `{{TEST_BACKLOG_LOCATION}}` is where new
   regression-test work items land. Defaults to the same tracker as the
   defect, under whatever epic / label your team uses for QE work (e.g.
   `qe/regression`, `area-path/Quality`, `team:platform-qe`). Wired via
   `.assert-iq/config.yaml > bug_reporter.auto_create_threshold` and
   `tracker.regression_area_path`.

5. **Test artifact targets** — when a regression test is recommended, the
   skill calls into the appropriate generator (`generate-automated-unit-
   test`, `generate-automated-api-test`, `generate-automated-ui-test`, or
   the manual-test / exploratory-charter skills). Those skills are
   independently customizable to your framework / language — see their
   own HOW TO CUSTOMIZE blocks.

6. **Component / pattern lookup** — to detect whether an escape is part of
   a pattern, the skill queries recent escapes on the same component or
   root cause. Configure the lookup in
   `.assert-iq/config.yaml > escape_analysis.pattern_lookup`:
   - `tracker_query` — saved query / JQL / WIQL / GitHub search string
   - `lookback_days` (default `90`)
   - `pattern_threshold` (default `3` escapes on the same component
     within the lookback window triggers a "pattern" classification).
   - `match_rca_category` (default `true`) — also count prior escapes
     with the same RCA category (item 11). No effect without a taxonomy.

7. **Report sink** — by default the report is written to
   `escaped-defect-report.md` at the repo root. Override the path in
   `.assert-iq/config.yaml > escape_analysis.report_path`. (Structured
   QI signal emission is separate — see the `signals` section in
   `.assert-iq/config.yaml`.)

8. **Privacy / blameless framing** — this skill is *systemic learning*,
   not performance review. The governance section below is non-negotiable
   regardless of tier. Do not weaken it.

9. **Five Whys discipline** — `.assert-iq/config.yaml >
   escape_analysis.five_whys`:
   - `max_depth` (default `7`) — runaway guard only. A short chain
     that reaches an evidence-exhausted root is correct.
   - `require_evidence_per_link` (default `true`, recommended locked)
     — every "why" must cite a concrete fact: timeline entry, commit
     SHA, PR review comment, test file, coverage report, dashboard
     query, alert rule, incident note, support ticket, or process
     artifact. Unevidenced links are marked `[ASSUMPTION]` and pause
     the chain.
   - `anti_pattern_capture` (default `ask`) — `ask` prompts before
     appending to the Anti-Patterns appendix below; `off` disables
     capture. `auto` is deliberately not offered — silent self-edits
     to the skill are forbidden.

10. **Workspace topology** — inherits
    `.assert-iq/config.yaml > workspace.role` (`monorepo` | `prod` |
    `tests`, default `monorepo`). The introducing commit, the
    Change-layer drill-down in the Five Whys chain, and the
    "responsible code path" both live in the **prod repo**. When
    `role=tests`, fetch these from `workspace.companion_repo` via
    MCP → local path → manual paste per
    `.assert-iq/workspace-topology.md`. If the companion is
    unavailable, mark the Change
    layer (and any Five Whys link that depends on prod-side
    evidence) as UNGRADED with
    `reason: "companion_repo_unset"`; do **not** infer the
    introducing commit from test history alone. The post-mortem
    still proceeds on the remaining evidenced layers — stating the
    gap is the correct behavior, not a failure.

11. **RCA taxonomy (optional)** — some teams record a root-cause
    category on every bug. The categories are team-specific, so this
    skill embeds none. It reads them from the file named by
    `.assert-iq/config.yaml > escape_analysis.rca.taxonomy_path`
    (default `.assert-iq/rca-taxonomy.yaml`): `source`, `categories[]`
    (`name`, `definition`, `example`, optional `implicates`),
    `selection_rules[]`, and an optional `terminal_category` meaning
    "not a defect". Start from `.assert-iq/rca-taxonomy.template.yaml`,
    a nine-category example. While the file is absent, step 4 is
    skipped and `rca_status` is `not_applicable`.
    `escape_analysis.rca.tracker_field` names the tracker field the bug
    owner sets to confirm a category; the next run reads it back.
-->

# Analyze escaped defect

A defect escaped to production. This skill drives QI maturity by asking
the only question that matters: which signal layer should have caught it,
and what changes so the next one doesn't?

This is a **learning skill, not a blame skill**.

The skill is **tracker-, framework-, language-, and platform-agnostic** —
it works with whatever work-item system, test stack, and observability
pipeline your team already uses (see `{{TRACKER_NAME}}`,
`{{INCIDENT_SOURCE}}`, and `{{TEST_BACKLOG_LOCATION}}` in the
customization block above).

## Inputs

- **Escaped defect ID** in your tracker's native format
  (`{{TRACKER_NAME}}`) — required. Fetch via `{{TRACKER_MCP}}` if wired,
  otherwise via CLI or manual paste.
- **Incident / observation reference** (optional) — link or query into
  `{{INCIDENT_SOURCE}}` (APM, support ticket, on-call page, dogfood
  report) that surfaced the bug.
- **Affected component or surface area** (optional but recommended) —
  enables the pattern lookup in step 7.

## Procedure

1. **Pull the defect** and establish the timeline:
   - When was the bug introduced (commit, PR, work item)
   - When was it released
   - When was it observed
   - When was it fixed

   If `escape_analysis.rca.tracker_field` is set, also read that field
   on the defect. A value there was set by a person and is the
   confirmation step 4 waits for.

2. **Run the Five Whys causal chain — MANDATORY on every escape,
   including obvious ones.** Non-skippable. Discipline over depth.
   A short chain that terminates early at a genuine root is correct;
   skipping is not. The chain prevents pattern-match-to-known-fix
   drift and is the core of systemic learning.

   Before starting, check the **Anti-Patterns** appendix at the
   bottom of this skill for a matching escape signature. If a match
   is found, note the signature ID, then still run a (short) chain
   to *ratify* the match against the current defect — never shortcut
   purely on pattern recognition.

   Chain rules:

   - **Start from the customer-visible symptom** (the defect as
     observed in production, not as filed in the tracker), then ask:
     why did this reach production?
   - **Each "why" must cite concrete evidence**: a timeline entry,
     commit SHA, PR review comment, test file path, coverage report
     gap, dashboard query, alert rule, incident note, support ticket,
     or process artifact (e.g. AC document, risk register entry).
     Cite inline (`PR #1234 review thread`, `coverage.xml: 0% on
     PaymentService.RefundAsync`, `dashboard "checkout-errors" has
     no alert <500/min`).
   - **Tag each link's confidence**: `evidenced` (artifact cited),
     `inferred` (reasoned from cited evidence), `assumed` (no
     evidence — pauses the chain).
   - **Render the chain inline in the working response**, not only
     in the final report, so the user can intervene precisely at the
     drifting link.
   - **Stop rule = evidence exhaustion**, not layer boundary. Keep
     asking "why" until the next answer cannot be backed by evidence
     in the tracker, repo, telemetry, or wired MCP sources. Code,
     tests, process, culture, and tooling are all in-scope for the
     chain. The action scope (regression test, signal addition,
     process change, infra change) is bounded separately in step 6.
   - **Runaway guard**: depth cap `escape_analysis.five_whys.max_depth`
     (default 7). If reached without exhausting evidence, declare
     insufficient evidence per the Stop conditions.
   - **Contradictory evidence mid-chain**: single chain only — pick
     the higher-confidence branch, continue, log the discarded branch
     in the report. No parallel chains.
   - **When the user pushes back**: revise the specific challenged
     link with new evidence. Do **not** restart the chain or swap the
     responsible layer to please the user. Hold position when every
     link is `evidenced`; defer or re-investigate only when any link
     is `inferred` or `assumed`.
   - **When the user states the root cause**: still produce the
     chain from the symptom to validate or contradict.
   - **Blameless rule applies mid-chain**: name systems, processes,
     and signals — never individuals. "Author skipped tests" is a
     blame framing; "PR template did not require risk-band
selection on payment-service changes" is a systemic framing.
     Reframe whenever a link drifts toward blame.

   Record the terminal link as the **systemic root cause**. The next
   step's layer identification falls out of where evidence ran out.

3. **Identify which signal layer should have caught it.** The
   responsible layer must follow from the terminal link of the chain
   — do **not** select a layer before the chain terminates.

   - **Change layer** — was the introducing change small, low-risk on paper,
     and snuck through? Or was it high-risk and inadequately scrutinized?
   - **Protection layer** — was there a coverage gap on the affected
     surface? A missing test? A test that exists but didn't catch this
     class of failure?
   - **Trust layer** — was there a covering test that was flaky, blocked,
     or skipped at the time of release?
   - **Outcome layer** — were there earlier signals (telemetry, support
     tickets, dogfood reports) in `{{INCIDENT_SOURCE}}` that were missed
     or under-weighted?

4. **Classify the root cause (RCA category) — only when a taxonomy is
   configured.** Read the taxonomy file named by
   `escape_analysis.rca.taxonomy_path`. If it is absent or has no
   categories, skip this step: `rca_status: not_applicable`,
   `rca_category: null`. Say so in one line of the report; do not
   invent categories.

   - **Read-back first.** If step 1 found a value in the tracker's RCA
     field, the bug owner has decided: `rca_status: confirmed`,
     `rca_category` = that value. Do not overwrite it. If the chain
     points to a different category, report the disagreement with the
     supporting link and leave the decision with the owner. If the
     value is not a category in the current taxonomy, say so (the
     taxonomy may have been revised) and still record it as given.
   - **Select only after the cause is understood.** If the chain
     stopped with `insufficient_evidence` or `depth_cap`, or its
     terminal link is `assumed`, the cause is not understood:
     `rca_status: pending`, `rca_category: null`. In the report, list
     the evidence to pull next and 2 to 3 hypotheses, each labeled
     with the category it would imply. Hypotheses stay in the report;
     they never go into the signal.
   - **Select from the terminal link, not the symptom.** Apply the
     taxonomy's `selection_rules` in order. The category describes
     the underlying cause the chain ended on: a crash in new code
     whose chain ends at an acceptance criterion nobody wrote belongs
     to the AC category, not the coding one. Record the 1-based index
     of the supporting link (`rca_supporting_link`), normally the
     terminal one; if it is not, say why.
   - **Name the runner-up** (`rca_runner_up`) when a second category
     plausibly applies, with one line on why it lost.
   - **Propose, never write.** The result is `rca_status: proposed`.
     Do not write the tracker field unless the user asks for it in
     this turn. If they do, writing it is the human confirmation:
     tell them the next run will read it back as `confirmed`, and if
     they are not the bug owner suggest leaving it to the owner.
   - **Blameless.** A category names a cause, never a person. Write
     `gap_summary` in systemic terms even when the category is
     "Incorrect Design/Coding" or similar.
   - **"Not a defect" short path.** If the selected or confirmed
     category is the taxonomy's `terminal_category` (e.g.
     "Invalid Bug"), the chain still stands, but no layer is
     responsible (drop the step 3 result), and skip steps 5–7 and
     the step 9 capture: no layer gaps, no regression test, no
     pattern count, no Anti-Patterns row. Do not emit the
     `escape.analysis` signal and do not link the defect to a verdict
     as an escape: it would count against calibration as an escape
     that never happened. The report states the short path was taken
     and that a rejected proposal means re-running for the full
     analysis.

5. **For each layer, identify the *specific* gap.** Avoid generic
   statements like "more testing." Be precise — name the file, the test,
   the metric, the dashboard, the review step.

6. **Recommend changes** — at most one per layer, ranked by leverage:
   - **Regression test** — the specific test (automated, manual, or
     exploratory) that would have caught it. Generate the test artifact
     by invoking the appropriate generator skill for your framework.
   - **Signal addition** — a metric or signal that would have surfaced
     earlier. Specify where it lives (`{{INCIDENT_SOURCE}}` dashboard,
     log query, alert rule) and who owns it.
   - **Process change** — only when a process gap is the real cause
     (e.g., AC review missing, risk band not set). Be sparing here.
   - **Infrastructure / environment** — only when the gap is environmental
     (CI runner config, test data, secrets management, etc.).

7. **Identify whether this is a one-off or part of a pattern.** Run the
   pattern-lookup query configured in
   `.assert-iq/config.yaml > escape_analysis.pattern_lookup` (lookback
   default `90` days, threshold default `3` on the same component). If a
   pattern is detected, recommend focused remediation across all related
   work, not just this defect. **Reconcile with the Anti-Patterns
   appendix** below — the tracker query is external evidence; the
   appendix is the skill's internal memory. Both must be consulted.

   When `pattern_lookup.match_rca_category` is on and step 4 produced a
   category (`proposed` or `confirmed`), also count prior escapes in the
   same window with the same category: from the tracker's RCA field if
   wired, and from earlier `escape.analysis` signals in the signal sink.
   Say how many of the matches are only `proposed`. The same
   `pattern_threshold` applies. Never count the `terminal_category`. A
   repeated category whose `implicates` is `refinement` (acceptance
   criteria, requirements) points at how stories are refined, not at a
   component: aim the remediation at the refinement step.

8. **Output an escaped-defect analysis report** containing:
   - Timeline (introduced \u2192 released \u2192 observed \u2192 fixed)
   - **The full Five Whys chain** with per-link evidence citations,
     confidence tags (`evidenced` / `inferred` / `assumed`), and the
     stop reason
   - Discarded-branch log (if contradictory evidence was encountered)
   - Layer-by-layer gap analysis (Change / Protection / Trust /
     Outcome), tied to the terminal link of the chain
   - RCA category: the category and its status, runner-up and
     supporting link; or, when `pending`, the evidence to pull and the
     labeled hypotheses; or one line saying no taxonomy is configured
   - Recommended changes (ranked by leverage, one per layer max)
   - Pattern assessment (one-off vs. systemic, with linked prior
     escapes from the tracker query, the RCA-category count, and the
     Anti-Patterns appendix)
   - Owners and timeline for each recommendation
   - Traceability reference back to the defect ID in `{{TRACKER_NAME}}`
   - Anti-Patterns lookup result: matched signature ID, or the
     proposed-new-signature row awaiting confirmation (see step 9)

9. **Capture learning — update the Anti-Patterns appendix.** After
   the report is produced:
   - If the chain matched an existing signature, increment its
     `Recurrences` count and update `Last seen`. This may be done in
     the same turn; surface the change in the response.
   - If the chain produced a **new** signature, draft the proposed
     row (signature, root cause, diagnostic shortcut, first seen,
     recurrences = 1) and **ask the user before appending**. Asking
     is mandatory — `auto` capture is not offered. If the response
     would end before the append can be performed, include the
     proposed row and the explicit ask as the final block of the
     response so the user can approve next turn.
   - Entries must be paraphrased / pattern-level and **blameless**.
     **Never** paste defect descriptions verbatim, customer PII,
     internal URLs, secrets, support-ticket bodies, or individual
     names into the appendix.
   - The goal is to make the skill sharper over time — a matched
     signature in step 2 lets future invocations reach the systemic
     root faster without sacrificing the discipline of the chain.

## Stop conditions

- The Five Whys chain hits an `[ASSUMPTION]` link that cannot be
  resolved with available evidence — pause the chain, surface the
  unevidenced link, and recommend the specific evidence needed
  (timeline detail, PR review thread, coverage report, dashboard
  query, on-call note) before continuing. Do **not** advance the
  chain by guessing.
- The chain reaches `max_depth` without exhausting evidence — declare
  insufficient evidence; recommend further investigation rather than
  acting on a half-formed root.

## Governance

- This skill is **post-incident learning**. It is **not** a performance
  review of the engineer who introduced the change. Frame findings as
  systemic. This rule is non-negotiable regardless of maturity tier.
- Do **not** recommend "more testing" generically. Every recommendation
  must name the specific signal, test, dashboard, or process change.
- Surface findings that implicate process or culture (not just code) when
  the evidence warrants \u2014 this is where QI maturity advances.
- Add the recommended regression test to the team's test backlog via
  `{{TRACKER_NAME}}` (into `{{TEST_BACKLOG_LOCATION}}`) if
  `bug_reporter.auto_create_threshold` permits. Otherwise present the
  draft work item for human review.
- Preserve any existing traceability comments on tests or code touched
  by the recommendations (`AB#`, Jira key, etc.).
- The RCA category is a **proposal** until a person sets the tracker
  field. Never write that field unless the user asks in the same turn,
  and never overwrite a value a person already set.

### Five Whys discipline (anti-drift)

- The chain is **mandatory** on every escape, including obvious
  ones. Skipping is forbidden; short chains are fine when the root
  is reached early.
- Every link must be evidenced or explicitly tagged `[ASSUMPTION]`.
  Unevidenced advancement is forbidden.
- The responsible layer (step 3) must follow from the terminal link
  of the chain. **Never** pick a layer before the chain terminates.
- When challenged by the user, revise the specific link with new
  evidence — do **not** restart the chain or swap the layer to
  satisfy the user. Hold position when every link is `evidenced`;
  defer or re-investigate only when any link is `inferred` or
  `assumed`.
- When the user states the root cause directly, still produce the
  chain from the symptom to validate or contradict.
- Contradictory evidence mid-chain: single chain only — pick the
  higher-confidence branch and log the discarded branch in the
  report. No parallel chains.
- **Blameless framing applies to every link**. Reframe any link that
  drifts toward individual blame into a systemic statement (process,
  tooling, signal, convention).

### Verdict Linkage (v1.7.0+)

**REQUIRED: Link escape to original verdict for calibration.** When escape is discovered on a PR
that was previously assessed by `/risk-assess-pr` or a release assessed by `/release-confidence`
(skip this on the step 4 "not a defect" short path; record the found `verdict_id` as
`linked_verdict_id` in the signal):

```python
# 1. LOAD RECORDER
try:
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "verdict_recorder", 
        Path(".assert-iq/analysis/verdict-recorder.py")
    )
    verdict_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verdict_module)
except Exception as e:
    verdict_module = None

# 2. QUERY VERDICT SINK FOR ORIGINAL ASSESSMENT
if verdict_module:
    import json
    from pathlib import Path
    
    verdicts_dir = Path(".assert-iq/verdicts/archive")
    matching_verdicts = []
    
    # Search for verdicts matching the introducing PR or release
    for jsonl_file in verdicts_dir.rglob("verdicts-*.jsonl"):
        with open(jsonl_file, 'r') as f:
            for line in f:
                verdict = json.loads(line)
                # Match on pr_id (for PR escapes) or release_id (for release escapes)
                if verdict.get("pr_id") == str(introducing_pr_id):
                    matching_verdicts.append(verdict)
    
    # 3. LINK ESCAPE TO ORIGINAL VERDICT
    if matching_verdicts:
        original_verdict = max(matching_verdicts, key=lambda v: v.get("issued_at"))
        
        # Determine which layer failed
        layer_scores = original_verdict.get("layer_scores", {})
        failed_layer = None
        for layer_name, layer_info in layer_scores.items():
            if isinstance(layer_info, dict) and layer_info.get("score", 1.0) < 0.5:
                failed_layer = layer_name
                break
        
        # Record linkage by appending to audit trail
        print(f"🔗 Linked escape {defect_id} to verdict {original_verdict.get('verdict_id')}")
        print(f"   Original verdict band: {original_verdict.get('verdict_band')}")
        print(f"   Layer that failed: {failed_layer or 'multiple'}")
        print(f"   → This escape will be used to calibrate future verdicts")
        
        return {
            "linked": True,
            "verdict_id": original_verdict.get("verdict_id"),
            "original_band": original_verdict.get("verdict_band"),
            "failed_layer": failed_layer
        }
    else:
        print(f"⚠️ No original verdict found for PR {introducing_pr_id}")
        print(f"   Escape will be analyzed, but calibration linkage skipped")
        return {"linked": False}
```

**Why this matters**: Linking escapes to original verdicts enables:
- **Calibration accuracy** — measure if verdict was right or wrong
- **Per-layer fidelity** — which layers are strongest, which need work
- **Brier score trending** — longitudinal prediction accuracy
- **Drift detection** — alert if verdict quality degrades over time

**Implementation guide**: See `.assert-iq/VERDICT_INTEGRATION_GUIDE.md` (Pattern 3)

### Self-update discipline (Anti-Patterns appendix)

- Anti-Patterns table edits are **user-gated**. The agent may
  **never** append, edit, or reorder rows without explicit
  confirmation in the same turn. `auto` capture mode is not offered.
- Recurrence increments on a clear signature match may be applied in
  the same turn, but must be surfaced in the response.
- Entries are paraphrased, pattern-level, and **blameless**. **No**
  defect descriptions verbatim, customer PII, internal URLs, secrets,
  support-ticket bodies, or individual names.
- If the response would end before the proposed row can be appended,
  include the proposed row and the explicit ask as the final block of
  the response so the user can approve next turn.
- The appendix is the skill's long-term memory. Prefer updating an
  existing signature over creating a near-duplicate, and propose
  retiring rows that have not recurred in 12 months.
## Output

An `escaped-defect-report.md` artifact (or the path configured in
`.assert-iq/config.yaml > escape_analysis.report_path`) with the
sections listed in step 8 — including the full Five Whys chain, the
RCA category, and the Anti-Patterns lookup result — plus any generated
regression-test files produced by the downstream test-generator skill.

## Signals emitted

When the QI signal sink is wired, this skill emits one signal per
analyzed escape conforming to `.assert-iq/signal-schema.json` (v0.3.0+):
`signal_type: "escape.analysis"` plus the envelope's required `run_id`,
`commit_sha` (HEAD at analysis time) and `maturity_tier`, and an
`escape_analysis` object, which the schema requires for this signal
type. Not emitted on the step 4 "not a defect" short path.

The `escape_analysis` object carries:
`defect_id`, `tracker_system`, `introduced_commit`, `introduced_at`,
`released_at`, `observed_at`, `fixed_at`, `responsible_layer`,
`rca_category`, `rca_status` (`pending` | `proposed` | `confirmed`
| `not_applicable`), `rca_runner_up`, `rca_supporting_link`,
`rca_taxonomy_ref`, `gap_summary`, `recommendations[]` (`type`,
`layer`, `owner`, `target_date`), `pattern_detected`,
`related_defect_ids[]`, `causal_chain_depth`, `causal_chain_stop_reason`
(`evidence_exhausted` | `actionable_root` | `depth_cap`
| `insufficient_evidence`), `unevidenced_links_count`,
`anti_pattern_match` (signature ID or `null`), `anti_pattern_proposed`
(boolean — true when a new signature was proposed for user
confirmation), and `linked_verdict_id`.

Every field is an identifier, enum, count or date, except
`gap_summary`, which is one paraphrased, blameless line. The object
rejects any field not listed (`additionalProperties: false`): defect
text, customer data, URLs and names have nowhere to go. `owner` is a
role or team. Use `null` for an UNGRADED value (`introduced_commit`
when the companion repo is unavailable, `responsible_layer` when the
chain did not terminate) — never a guess. `rca_category` is `null`
exactly when `rca_status` is `pending` or `not_applicable`; the schema
enforces it.

## Grade escape-point code with oracle (v1.6.0+)

After identifying the code or test that should have caught the defect,
optionally grade that test with oracle to verify it meets quality
standards:

```
/grade-with-rubric <test_that_missed_defect>  --rubric-id=test-unit-v1.0
```

This reveals if the escape was due to **test quality gaps** (assertion
clarity, independence, determinism, focus) vs. gaps in test scope.
Oracle verdicts feed future anti-pattern recommendations.

## Anti-Patterns appendix

The skill's long-term memory. Each row is a reusable escape signature
with its evidence-backed systemic root cause and a diagnostic shortcut
for future invocations. Rows are added **only with user confirmation**
(see step 9 and the Self-update discipline section). Recurrence
increments may be applied automatically on a clear match but must be
surfaced in the response. Entries are blameless and pattern-level.

| Signature | Root cause | Diagnostic shortcut | First seen | Last seen | Recurrences |
| --- | --- | --- | --- | --- | --- |
| _(empty — seeded by user-confirmed captures from step 9)_ | | | | | |

## Verdict Linkage & Calibration (v1.7.0+)

When analyzing an escaped defect, link it to the original PR risk assessment verdict
for calibration feedback:

1. **Query verdict sink** — Search `.assert-iq/verdicts/archive/` for the PR
   that shipped the defect:
   ```bash
   grep -r "\"pr_id\": \"$PR_ID\"" .assert-iq/verdicts/archive/ | \
     jq '.verdict_id, .verdict_band, .layer_scores'
   ```

2. **Analyze misprediction** — Compare original verdict band to escape discovery:
   - Original band: GREEN → Escape discovered → **FALSE POSITIVE** (Brier penalty)
   - Original band: AMBER → Escape on AMBER layer → **Expected** (no penalty)
   - Original band: RED → Mitigated before release → **Avoided** (calibration credit)

3. **Record linkage** — Update the original verdict record with escape metadata:
   ```json
   "linked_escape": {
     "defect_id": "BUG-4521",
     "discovery_date": "2026-08-15T10:30:00Z",
     "layer_failure": "protection",  // which layer's weakness led to escape
     "escape_severity": "p1"
   }
   ```

4. **Update calibration metrics** — Recompute Brier score across all verdicts:
   ```bash
   python3 .assert-iq/analysis/calibration.py --window-days 90 --with-escapes
   ```

5. **Surface drift alerts** — If Brier score on green-band verdicts exceeds
   threshold (default 0.15), alert via `.assert-iq/memory/` entry and trigger
   dream regression check.

**Implementation guide**: See `.assert-iq/VERDICT_INTEGRATION_GUIDE.md` (Pattern 3)
