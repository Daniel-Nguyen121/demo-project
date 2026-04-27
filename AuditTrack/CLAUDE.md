# CLAUDE.md — AuditTrack Project

This file specializes the parent workspace policy for the AuditTrack project.

## Project identity
AuditTrack is a tracker-agnostic audit framework validated primarily on SORT-family trackers.

## Core contribution
- audit abstraction layer
- tracker adapters
- cost decomposition
- decision trace logging
- failure attribution
- optional deployment-aware observability

## Non-claims
- not a new benchmark
- not a new top-tier tracking algorithm
- not a universal framework for all trackers without adapters
- not a replacement for CSP or GMOT_Bench

## Mandatory workflow
- plan before action
- file-first outputs
- report after every agent
- tests before broad experiments
- docs must track real code
- LaTeX must be updated after real implementation and experiments

## Scope
Primary:
- SORT-family trackers

Optional extension:
- non-SORT-family trackers only through future adapters

## Dataset policy
- use only legally accessible datasets
- do not bypass login or terms
- if acquisition requires manual step, generate a clear setup guide
