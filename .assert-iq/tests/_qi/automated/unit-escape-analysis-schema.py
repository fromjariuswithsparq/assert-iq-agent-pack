#!/usr/bin/env python3
"""
UNIT: the escape.analysis signal is defined, validates, and matches its skill.

WHY THIS EXISTS

analyze-escaped-defect's "Signals emitted" section promised an
`escape.analysis` signal for several releases while signal-schema.json had no
such signal_type and no object to carry it. The only escape fields were an
untyped `verdict.linked_escape` and `layers.outcome.escapes_30d`. Every escape
signal ever emitted was unvalidated, and nothing noticed, because every check
looked at the schema or at the skill but never at both.

Schema 0.3.0 defines the signal. This test pins it in three ways:

  S  Schema shape: escape.analysis is in the signal_type enum alongside every
     earlier value (additive), the escape_analysis object exists, and the
     declared schema version is 0.3.0 or later.
  V  Validation: example payloads validate and known-bad payloads are
     rejected, including the RCA status/category consistency rules, the
     privacy guard (no undeclared free-text fields), and the requirement that
     an escape.analysis payload carry its escape_analysis object. Payloads
     that predate 0.3.0 must still validate.
  P  Parity: the field list in the skill's "Signals emitted" section is
     exactly the schema's escape_analysis properties. That gap is the original
     defect.
  T  Taxonomy (pack checkout only): no RCA taxonomy is active by default, and
     the shipped template's terminal_category is one of its own categories.

THE VALIDATOR

The suite is stdlib-only (see unit-test-dependencies.sh), so there is no
jsonschema package to lean on. `validate()` below implements the draft-07
subset this schema uses. It REFUSES any keyword it does not implement, so a
future schema edit cannot pass here merely because the keyword was ignored:
extend the validator, do not loosen the refusal. `format` is treated as an
annotation, which is the draft-07 default.

PORTABILITY: stdlib only. Forces UTF-8 stdout (Windows consoles default to
cp1252). Run from the repo root.
"""

import copy
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SCHEMA_PATH = ".assert-iq/signal-schema.json"
SKILL_PATH = ".github/skills/analyze-escaped-defect/SKILL.md"
EXAMPLE_PATH = ".assert-iq/examples/escape-analysis.signal.example.json"
TEMPLATE_PATH = ".assert-iq/rca-taxonomy.template.yaml"
ACTIVE_TAXONOMY_PATH = ".assert-iq/rca-taxonomy.yaml"

PRE_030_SIGNAL_TYPES = ["pr.risk_assessed", "coverage.analysis",
                        "release.confidence", "hotspot.map_generated",
                        "estimate.generated"]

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
        print("     " + detail)


# --------------------------------------------------------------------------
# Minimal draft-07 validator
# --------------------------------------------------------------------------

ANNOTATIONS = {"$schema", "$comment", "title", "description", "version",
               "format", "default", "examples"}
IMPLEMENTED = {"type", "enum", "const", "required", "properties",
               "additionalProperties", "items", "minimum", "maximum",
               "minLength", "allOf", "if", "then", "else"}


class UnsupportedKeyword(Exception):
    pass


def _type_ok(value, t):
    if t == "null":
        return value is None
    if t == "boolean":
        return isinstance(value, bool)
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if t == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if t == "string":
        return isinstance(value, str)
    if t == "array":
        return isinstance(value, list)
    if t == "object":
        return isinstance(value, dict)
    raise UnsupportedKeyword("type " + repr(t))


def _eq(a, b):
    # JSON equality: True is not 1.
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    return a == b


def validate(value, schema, path="$"):
    """Return a list of error strings; empty means valid."""
    if schema is True or schema == {}:
        return []
    if schema is False:
        return [path + ": no value allowed here"]
    unknown = set(schema) - ANNOTATIONS - IMPLEMENTED
    if unknown:
        raise UnsupportedKeyword("%s: %s" % (path, sorted(unknown)))

    errs = []
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_type_ok(value, t) for t in types):
            errs.append("%s: expected type %s" % (path, types))
            return errs
    if "enum" in schema and not any(_eq(value, e) for e in schema["enum"]):
        errs.append("%s: %r not in enum" % (path, value))
    if "const" in schema and not _eq(value, schema["const"]):
        errs.append("%s: %r != const %r" % (path, value, schema["const"]))
    num = isinstance(value, (int, float)) and not isinstance(value, bool)
    if num and "minimum" in schema and value < schema["minimum"]:
        errs.append("%s: %r < minimum %r" % (path, value, schema["minimum"]))
    if num and "maximum" in schema and value > schema["maximum"]:
        errs.append("%s: %r > maximum %r" % (path, value, schema["maximum"]))
    if isinstance(value, str) and "minLength" in schema and len(value) < schema["minLength"]:
        errs.append("%s: shorter than minLength" % path)
    if isinstance(value, dict):
        for req in schema.get("required", []):
            if req not in value:
                errs.append("%s: missing required %r" % (path, req))
        props = schema.get("properties", {})
        for k, v in value.items():
            if k in props:
                errs.extend(validate(v, props[k], path + "." + k))
            elif "additionalProperties" in schema:
                errs.extend(validate(v, schema["additionalProperties"], path + "." + k))
    if isinstance(value, list) and "items" in schema:
        for i, v in enumerate(value):
            errs.extend(validate(v, schema["items"], "%s[%d]" % (path, i)))
    for sub in schema.get("allOf", []):
        errs.extend(validate(value, sub, path))
    if "if" in schema:
        if not validate(value, schema["if"], path):
            if "then" in schema:
                errs.extend(validate(value, schema["then"], path))
        elif "else" in schema:
            errs.extend(validate(value, schema["else"], path))
    return errs


def _validator_self_test():
    """The validator must fail closed on a keyword it does not know."""
    try:
        validate("x", {"pattern": "^x$"})
    except UnsupportedKeyword:
        return True
    return False


# --------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------

def envelope(**ea):
    base = {
        "defect_id": "AB#1234",
        "tracker_system": "ado",
        "rca_status": "proposed",
        "rca_category": "Acceptance Criteria",
        "causal_chain_stop_reason": "evidence_exhausted",
    }
    base.update(ea)
    for k in [k for k, v in ea.items() if v is DROP]:
        del base[k]
    return {
        "run_id": "r-1", "commit_sha": "abc123", "maturity_tier": "mid",
        "signal_type": "escape.analysis",
        "escape_analysis": base,
    }


DROP = object()


def main():
    print("=== UNIT: escape.analysis signal schema ===")

    try:
        schema = json.load(open(SCHEMA_PATH, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        bad("S0: %s does not parse" % SCHEMA_PATH, str(e))
        return 1

    if _validator_self_test():
        ok("V0: validator fails closed on unimplemented keywords")
    else:
        bad("V0: validator silently ignored an unknown keyword")
        return 1

    # ---- S: shape ---------------------------------------------------------
    props = schema.get("properties", {})
    enum = props.get("signal_type", {}).get("enum", [])
    if "escape.analysis" in enum:
        ok("S1: 'escape.analysis' is a signal_type")
    else:
        bad("S1: 'escape.analysis' missing from signal_type enum", str(enum))
    missing_old = [t for t in PRE_030_SIGNAL_TYPES if t not in enum]
    if missing_old:
        bad("S2: earlier signal_type values were removed (not additive)", str(missing_old))
    else:
        ok("S2: every pre-0.3.0 signal_type value is still accepted")
    ea = props.get("escape_analysis")
    if isinstance(ea, dict) and ea.get("type") == "object":
        ok("S3: escape_analysis object is defined")
    else:
        bad("S3: escape_analysis object is not defined")
        return 1
    if "escape_analysis" in schema.get("required", []):
        bad("S4: escape_analysis is top-level required — breaks every other signal type")
    else:
        ok("S4: escape_analysis is not top-level required")
    ver = schema.get("version", "")
    m = re.match(r"^(\d+)\.(\d+)\.(\d+)$", ver)
    if m and (int(m.group(1)), int(m.group(2))) >= (0, 3):
        ok("S5: schema declares version %s (>= 0.3.0)" % ver)
    else:
        bad("S5: schema version missing or below 0.3.0", repr(ver))

    # ---- V: validation ----------------------------------------------------
    def expect(label, payload, valid):
        try:
            errs = validate(payload, schema)
        except UnsupportedKeyword as e:
            bad(label + " — schema uses a keyword the validator does not implement", str(e))
            return
        if valid and not errs:
            ok(label)
        elif not valid and errs:
            ok(label + " (rejected: %s)" % errs[0])
        elif valid:
            bad(label + " — expected valid", "; ".join(errs[:3]))
        else:
            bad(label + " — expected rejection, but it validated")

    try:
        example = json.load(open(EXAMPLE_PATH, encoding="utf-8"))
        expect("V1: shipped example payload validates", example, True)
    except Exception as e:  # noqa: BLE001
        bad("V1: %s does not parse" % EXAMPLE_PATH, str(e))
        example = envelope()

    expect("V2: proposed, runner-up, one recommendation",
           envelope(rca_runner_up="Requirements Issue", rca_supporting_link=3,
                    responsible_layer="protection",
                    recommendations=[{"type": "regression_test", "layer": "protection",
                                      "owner": "checkout-qe", "target_date": "2026-12-31"}]), True)
    expect("V3: pending, null category and null layer",
           envelope(rca_status="pending", rca_category=None, responsible_layer=None,
                    causal_chain_stop_reason="insufficient_evidence",
                    introduced_commit=None), True)
    expect("V4: not_applicable with category omitted",
           envelope(rca_status="not_applicable", rca_category=DROP), True)
    expect("V5: confirmed with category",
           envelope(rca_status="confirmed", rca_category="Regression"), True)
    expect("V6: pre-0.3.0 payload with no signal_type still validates",
           {"run_id": "r", "commit_sha": "c", "maturity_tier": "early",
            "layers": {"change": {}, "protection": {}, "trust": {}, "outcome": {},
                       "decision": {"release_confidence": "green"}}}, True)
    expect("V7: pre-0.3.0 estimate.generated payload still validates",
           {"run_id": "r", "commit_sha": "c", "maturity_tier": "mid",
            "signal_type": "estimate.generated",
            "estimate": {"estimate_id": "e1", "scale": "fibonacci"}}, True)
    expect("V8: verdict.linked_escape typed object validates",
           {"run_id": "r", "commit_sha": "c", "maturity_tier": "mid",
            "verdict": {"linked_escape": {"defect_id": "BUG-4521",
                                          "discovery_date": "2026-08-15T10:30:00Z",
                                          "layer_failure": "protection",
                                          "escape_severity": "p1"}}}, True)
    expect("V9: verdict.linked_escape null still validates",
           {"run_id": "r", "commit_sha": "c", "maturity_tier": "mid",
            "verdict": {"linked_escape": None}}, True)

    expect("N1: rca_status 'maybe'", envelope(rca_status="maybe"), False)
    expect("N2: missing defect_id", envelope(defect_id=DROP), False)
    expect("N3: missing causal_chain_stop_reason",
           envelope(causal_chain_stop_reason=DROP), False)
    no_obj = envelope()
    del no_obj["escape_analysis"]
    expect("N4: signal_type escape.analysis without escape_analysis object", no_obj, False)
    expect("N5: proposed with null category", envelope(rca_category=None), False)
    expect("N6: confirmed with empty-string category",
           envelope(rca_status="confirmed", rca_category=""), False)
    expect("N7: pending with a category set",
           envelope(rca_status="pending", rca_category="Data Issue"), False)
    expect("N8: not_applicable with a runner-up set",
           envelope(rca_status="not_applicable", rca_category=None,
                    rca_runner_up="Data Issue"), False)
    expect("N9: undeclared free-text field (privacy guard)",
           envelope(defect_description="Customer jane@example.com could not pay"), False)
    expect("N10: undeclared field inside a recommendation",
           envelope(recommendations=[{"type": "process_change", "assignee": "a.person"}]), False)
    expect("N11: unknown recommendation type",
           envelope(recommendations=[{"type": "more_testing"}]), False)
    expect("N12: rca_supporting_link 0 (links are 1-based)",
           envelope(rca_supporting_link=0), False)
    expect("N13: responsible_layer outside the four layers",
           envelope(responsible_layer="ui"), False)
    expect("N14: negative unevidenced_links_count",
           envelope(unevidenced_links_count=-1), False)
    expect("N15: linked_escape.layer_failure outside the layers",
           {"run_id": "r", "commit_sha": "c", "maturity_tier": "mid",
            "verdict": {"linked_escape": {"defect_id": "B-1", "layer_failure": "qa"}}}, False)
    stray = copy.deepcopy(example)
    stray["escape_analysis"]["pattern_detected"] = "yes"
    expect("N16: pattern_detected as a string", stray, False)

    # ---- P: skill <-> schema parity --------------------------------------
    try:
        skill = open(SKILL_PATH, encoding="utf-8").read()
    except OSError as e:
        bad("P1: cannot read " + SKILL_PATH, str(e))
        skill = ""
    sec = re.search(r"^## Signals emitted\s*$(.*?)^## ", skill, re.M | re.S)
    para = None
    if sec:
        para = re.search(r"The `escape_analysis` object carries:(.*?)(?:\n\s*\n)", sec.group(1), re.S)
    if not para:
        bad("P1: skill has no \"The `escape_analysis` object carries:\" list under ## Signals emitted")
    else:
        body = re.sub(r"\([^)]*\)", "", para.group(1))  # drop enum values / notes
        named = {t.rstrip("[]") for t in re.findall(r"`([a-z_]+(?:\[\])?)`", body)}
        declared = set(ea.get("properties", {}))
        if named == declared:
            ok("P1: skill's signal field list matches the schema (%d fields)" % len(declared))
        else:
            bad("P1: skill and schema disagree on escape_analysis fields",
                "only in skill: %s | only in schema: %s"
                % (sorted(named - declared), sorted(declared - named)))
    if '"escape.analysis"' in skill or "`escape.analysis`" in skill:
        ok("P2: skill names the escape.analysis signal_type")
    else:
        bad("P2: skill no longer names the escape.analysis signal_type")

    # ---- T: taxonomy (pack checkout only) ---------------------------------
    if os.path.isdir("scripts"):
        if os.path.exists(ACTIVE_TAXONOMY_PATH):
            bad("T1: %s is shipped — the RCA taxonomy is per-team and must not be "
                "active by default" % ACTIVE_TAXONOMY_PATH)
        else:
            ok("T1: no RCA taxonomy is active in the pack (template only)")
        try:
            tmpl = open(TEMPLATE_PATH, encoding="utf-8").read()
            names = re.findall(r'^\s*-\s*name:\s*"([^"]+)"', tmpl, re.M)
            term = re.search(r'^terminal_category:\s*"([^"]*)"', tmpl, re.M)
            if names and term and term.group(1) in names:
                ok("T2: template's terminal_category is one of its %d categories" % len(names))
            else:
                bad("T2: template terminal_category does not name a category",
                    "categories=%s terminal=%s" % (names, term.group(1) if term else None))
        except OSError as e:
            bad("T2: cannot read " + TEMPLATE_PATH, str(e))
    else:
        print("⏭️  T1-T2 skipped: installed workspace (a team may have enabled its own taxonomy)")

    print("")
    print("Results: %d PASS, %d FAIL" % (PASSED, FAILED))
    return 0 if FAILED == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
