# AuditTrack Directory Reorganization Log
**Date:** 2026-04-23

## What Was Done

### Before
Two directories with confusing overlap:
- `GTA_Track_bad-results/` — old tracker v1-v3 files + active framework project nested inside
- `GTA_Track/` — 8 duplicate loose files from a misdirected agent

### After
One canonical directory:
- `AuditTrack/` — clean, organized, 67 active files

### Actions Taken

| Action | Details |
|--------|---------|
| Created `AuditTrack/` | Canonical project root |
| Copied active project | From `GTA_Track_bad-results/GTA_Track/` → `AuditTrack/` |
| Archived old tracker files | `GTA_Track_bad-results/_archived_old_tracker_v1_v3/` (23 files) |
| Deleted duplicates | `GTA_Track/` directory removed (8 loose files) |
| Archived superseded LaTeX | 5 old versions → `latex/_superseded/` |
| Archived superseded writing | 3 old drafts → `writing/_superseded/` |
| Archived superseded method | 4 old tracker-specific files → `method/_superseded/` |

### Final Structure
```
AuditTrack/
├── Audit-Track_source-code/    # Implementation code
├── deployment/                  # Edge pipeline, benchmarks (2 files)
├── experiments/                 # Experiment pipeline, tables, figures (7 files)
├── latex/                       # AUDITTRACK_FULL_LATEX_v6.tex + sections/
│   ├── sections/related_work.tex
│   └── _superseded/            # Old v1-v5 archived
├── method/                      # Framework design, adapters, outputs (5 files)
│   ├── baseline/               # Tuning, fairness, configs (4 files)
│   ├── weighting/              # Policy, formulas, decision (3 files)
│   └── _superseded/            # Old tracker-specific files
├── plans/                       # Sprint plans (7 files)
├── reports/                     # All reports (17 files)
├── research/                    # 6 literature surveys
├── reviews/                     # 6 review rounds
├── supplementary/               # Appendix plan (1 file)
├── theory/                      # 4 theory files
├── writing/                     # Positioning, blueprint (2 active files)
│   └── _superseded/            # Old drafts
└── GTA_VERSION_STATE.md         # Version lock file
```

### File Count
- Active: 67
- Superseded (archived in-project): 12
- Old tracker v1-v3 (archived separately): 23
- Deleted duplicates: 8
