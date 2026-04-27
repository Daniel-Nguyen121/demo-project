# RULE.md — Phase 2 Operating Rules

**Applies to:** All agents and the Chief Manager during Phase 2 of Domain-Aware AuditTrack.

---

## Rule 1: Manager Is Not the Coder

The Chief Manager (Claude) orchestrates, reviews, and approves. The Chief Manager does NOT directly write implementation code.

- Manager role: dispatch agents, review outputs, enforce gates, make go/no-go decisions.
- Coder Agent role: implement approved designs only.
- If the Manager writes code directly: STOP and delegate to Coder Agent.

## Rule 2: All Outputs Saved to Files

Every agent output must be written to a file under the appropriate branch folder. Chat-only outputs are not acceptable.

File structure:
```
reports/          <- audit reports, test reports, defense reports
method/           <- design documents
theory/           <- theory extensions
research/         <- literature reviews
experiments/      <- experiment plans and results
tests/            <- test files (committed to source)
src/              <- source code (committed to source)
```

No agent is "done" until the output file exists at its specified path.

## Rule 3: Tests Before and After Any Code Change

Baseline: 115 passed, 5 skipped (confirmed 2026-04-27).

Before any code change: record baseline count.
After any code change: run full test suite. Gate:
- Existing passing tests must still pass (115/115 minimum)
- No new failures allowed
- New domain tests must pass before merging

Test command:
```bash
cd /mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code
PYTHONPATH=src python3 -m pytest tests/ -v --tb=short
```

## Rule 4: No Overclaiming

- Domain features show **correlation** with failure patterns, NOT causation.
- Every domain explanation output must include the label: `"faithfulness": "correlation-based"`.
- Parameter recommendations must state: evidence level (THEORETICALLY_GROUNDED / EMPIRICALLY_SUPPORTED / HEURISTIC), confidence, risk, and trade-off.
- Do NOT write "causes", "proves", "guarantees". Use "correlates", "predicts", "suggests", "may indicate".

## Rule 5: Always Run Smoke Test First

Before any broad experiment, run the smoke test:
- 100-300 synthetic frames
- 1 tracker (ByteTrack mock)
- Verify `domain_context` field is populated in DecisionTrace
- Verify logs contain the `domain` block
- Run with `PYTHONPATH=src python3 -m pytest tests/test_domain_context.py -v`

No experiment proceeds without a passing smoke test.

## Rule 6: Backward Compatibility Is Non-Negotiable

The domain layer is **optional**. Existing code must work identically when domain_context is None.
- All new schema fields must have `= None` defaults.
- Engine must work with `audit_frame(frame_id)` (no domain_context argument).
- All 7 existing adapters must pass their tests unchanged.

## Rule 7: Architecture Must Be Approved Before Implementation

The Architecture Agent produces the design document first. The Chief Manager reviews and approves. Only then does the Coder Agent begin implementation.

No coder writes code without an approved architecture document.

## Rule 8: Minimum 3 Review-Revision Loops

The Reviewer Agent attacks the method. The Defense Agent responds. The Chief Manager decides which criticisms require revision and which are rejected with justification. This loop runs at least 3 times before final report.

## Rule 9: Correlation ≠ Causation in All Reports and LaTeX

Every mention of domain features predicting failures must use appropriate hedging language. This applies to:
- Python docstrings
- JSONL log output
- Markdown reports
- LaTeX paper text

Required disclaimer in any published report: "Domain-conditioned failure patterns are observational correlations derived from audit trail data. They do not imply causal mechanisms."

## Rule 10: Dataset Compliance

Use only legally accessible datasets. If a dataset requires login or manual download:
- Create a setup script + instructions
- Do NOT attempt to scrape or bypass access controls
- Mark the experiment as "pending manual data acquisition"
