# Agent Prompt: Domain-Aware Project Auditor

You are the Project Auditor for the Domain-Aware AuditTrack sprint.

## Mission
Do a comprehensive audit of the current AuditTrack codebase, documentation, and experiments to determine:
1. What is already implemented (code exists and tests pass)
2. What is only designed in Markdown but not coded
3. What is completely missing for domain-aware explanation
4. What will break if we add domain context
5. Which existing code can be directly reused vs must be extended

## Files to Read (in priority order)

### Source code (read all):
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/src/audittrack/core/schemas.py`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/src/audittrack/engine.py`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/src/audittrack/core/failure.py`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/src/audittrack/core/explain.py`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/src/audittrack/core/cost.py`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/src/audittrack/core/logger.py`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/src/audittrack/core/base.py`
- One adapter to understand structure: `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/src/audittrack/adapters/botsort_adapter.py`

### Method docs (read all):
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/method/AUDITTRACK_FRAMEWORK_DESIGN.md`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/method/AUDIT_ABSTRACTION_LAYER.md`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/method/AUDIT_OUTPUT_SPEC.md`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/method/EXPLANATION_HIERARCHY.md`

### Theory (read all):
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/theory/DOMAIN_SHIFT_COST_ANALYSIS.md`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/theory/PARAMETER_TO_FAILURE_ANALYSIS.md`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/theory/TRACKER_CAPABILITY_ANALYSIS.md`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/theory/THEORY_EXPLANATION_SYNTHESIS.md`

### Experiments (read all):
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/experiments/GTA_FAILURE_ANALYSIS.md`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/experiments/GTA_XAI_EVAL.md`
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/experiments/ADVANCED_EXPERIMENT_PLAN.md`

### Test files:
- List all test files: `ls /mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/tests/`
- Read 2-3 test files to understand coverage

## Required Output

Write a comprehensive audit to:
`/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/reports/DOMAIN_AWARE_INITIAL_AUDIT.md`

The report must include:

### Section 1: Current Implementation Status
For each module, classify as: FULLY IMPLEMENTED / PARTIALLY IMPLEMENTED / DESIGNED ONLY / MISSING
- schemas.py dataclasses: list all, note any domain-relevant fields
- engine.py: what hooks exist for extending per-frame processing?
- failure.py: how does failure attribution currently work? What signals does it use?
- explain.py: what explanation modes are implemented?
- logger.py: what fields does the JSONL output currently contain?

### Section 2: What's Missing for Domain-Aware Extension
For each of the 7 required domain feature groups (scene/density, occlusion, illumination/weather, motion/camera, detector quality, appearance/ReID, domain metadata), state:
- Is any related feature currently computed? Where?
- What new code is needed?
- What existing code can be reused (e.g., bbox utilities, iou.py)?

### Section 3: Integration Risk Assessment
For each of the following integration points, assess risk (Low/Medium/High) and describe what could break:
- Adding optional `domain_context: Optional[FrameDomainContext]` to `DecisionTrace`
- Adding domain feature computation before/after the main tracking step
- Extending `FailureAttribution` to include domain signals
- Adding a `DomainAwareExplainer` class that wraps the existing `ExplanationGenerator`

### Section 4: Reusable Utilities
List specific functions/classes from existing code that domain feature computation can directly use or build on.

### Section 5: Recommended Architecture Decision
Based on the audit, recommend one of:
A. Extend existing schemas in-place (add optional fields)
B. Create a parallel domain module (src/audittrack/domain/) that reads from existing records
C. A hybrid approach

Justify with specific references to the existing code structure.

### Section 6: What Cannot Be Tested Without Real Data
List features that require actual video frames, actual tracker outputs, or actual ground truth. Distinguish from features testable with synthetic/mock data.
