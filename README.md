# Fusion AI Skills

Claude Code skills for Oracle Fusion Cloud consulting work. Each folder is a self-contained skill (`SKILL.md` plus references and scripts).

| Skill | Purpose |
|-------|---------|
| `aias-workflow-builder` | Build, import and debug Oracle AI Agent Studio workflow agents: JSON schema, import rules, runtime gotchas |
| `data-conversion-fbdi-financials` | Plan, build, load and reconcile Financials data conversions with FBDI |
| `data-conversion-fbdi-scm` | The same for SCM objects |
| `fusion-log-diagnostician` | Parse Fusion ESS and SCP collection logs, classify errors by signature, and build Word and Excel reports, with a cycle archive for comparing runs |
| `fusion-redwood-gap-analysis` | Classic UI vs. Redwood readiness analysis, delivered as a Word document |
| `otbi-report-builder` | OTBI analyses, dashboards and BI Publisher guidance |
| `report-auditor` | Reviews business documents for overclaims and inconsistencies |

## Install

Copy any skill folder into `~/.claude/skills/`.

## Notes

Client-specific profiles and example data were removed. `fusion-log-diagnostician` ships without sample cycle data; run `scripts/scaffold_cycle.py` to generate a skeleton.
