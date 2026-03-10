# PROJECT NOTES

## Purpose
- Streamlit MEAL analytics tool for Child/Adult Excel data.
- Main goal: stable indicator calculations across varying file schemas via explicit column mapping.

## Core Rules (Mapping)
- Column selectors must use `pick_col_with_default(...)` for mapping fields.
- If default column is not found, selector must use `"(empty - choose column)"` (never silently pick first column).
- Empty mapping must show a clear warning and block only the affected sub-block (not the whole app).
- Do not add service options as physical dataframe columns (no data pollution).

## File-Switch Behavior
- Mapping state is cleared on file change using explicit mapping-key registry.
- Re-initialize critical defaults after file switch:
  - Child CP monthly date: `Attendance 2nd Date`
  - Child CP monthly gender: `Gender`
  - Adult CP: `Safe Families`, `Unstructured MHPSS Activities`, `Unstructured MHPSS Activities Youth Resilience` (fallback to `Youth Resilience`).

## Indicator Decisions
- Child CP indicator includes: `TEAM_UP`, `HEART`, `CYR`, `ISMF`, `SF + JSWP`, `Recreational Activity`, `Informal Education Activity`, `SEL`, `SOCR`, `EORE`, `GBV`, `LA`.
- Adult CP indicator uses 3 programs:
  - `Safe Families`
  - `Unstructured MHPSS Activities`
  - `Unstructured MHPSS Activities Youth Resilience` (or `Youth Resilience` fallback).

## Indicator Monthly Decisions
- Added separate `Indicator Monthly` tab.
- Table layout is transposed:
  - rows: `# of girls`, `# of boys`, `# of women`, `# of men`, `total`
  - columns: months + `Overall`.
- `total` includes unknown-gender counts from child and adult data, but unknown is not shown as a separate row.

## Activities Tab (Started 2026-03-03)
- Began implementing a separate `Activities` tab based on the `Attendance List` sheet.
- Added strict Child-ID counting rules for activity-level outputs.
- Added monthly activity view using `Date of attendance` with month columns and fixed gender row order.
- Added split monthly subtabs:
  - `Recreational activities (static)`
  - `Recreational activities (mobile)`
  - `R_static+R_mobile`
  - `Provision of Explosive Ordnance Risk Education (EORE)`

## P01 DoS (Added 2026-03-04)
- Added separate tab `P01 DoS` based on `Attendance List`.
- P01 logic is cascade-based:
  - Condition A (`EORE >= 1`) qualifies first.
  - Condition B (`>=2` visits in non-EORE CP programs) is applied only to IDs without EORE.
- P01 monthly table is disaggregated by:
  - `Female` and `Male` in separate subtabs
  - age groups (`0-59 months`, `5-9 years`, `10-14 years`, `15-17 years`, `18-29 years`, `30-59 years`, `60 years and older`)
  - month columns + row/column totals.
- Added P01 indicator banner in `Indicators` tab and duplicated P01 monthly view in `Indicator Monthly` as item `4)`.
- File-signature check now uses content hash only (`len + md5`) to prevent theme-switch false resets.

## Date Parsing
- `parse_mixed_date` uses deterministic parsing order:
  1. `YYYY-MM-DD`
  2. `YYYY/MM/DD`
  3. `MM/DD/YYYY`
  4. `MMDDYYYY`
  5. Excel serial numbers
  6. fallback parser for unresolved values only

## Performance
- Heavy repeated aggregations are memoized per rerun in `app.py`.
- Reuse cached wrappers for CP/Structured/Safe Families monthly computations across tabs.

## Quality Workflow
- Tests: `pytest`
- Lint: `ruff`
- Typecheck: `mypy`
- Dependency policy:
  - `requirements.txt` has upper bounds.
  - `requirements.lock` stores pinned environment snapshot.

## Naming / Version Notes
- App title: `MEAL Counter Tool v2`.
- Keep `CHANGELOG.md` updated under `Unreleased` for all user-visible changes.

## Latest Session Notes (2026-03-10)
- `Reference` is now the single справочный блок and is intentionally placed as the last tab.
- `Indicators List` + `Disaggregation type` content is merged there:
  - indicator catalog by project,
  - disaggregation catalog by project,
  - worked examples for `type_1 (Nansen)` and `type_2 (DoS)`.
- DoS monthly view is shown through `Indicator Monthly` with DoS disaggregation; standalone `P01 DoS` tab is no longer required.
- Fixed adult attendance month classification issue:
  - root cause: mapping to `Date attendence` (non-date values like `---`) created `Unknown`,
  - resolution: prioritize `Date` and auto-fallback to the first parseable date column.

## Latest Session Notes (2026-03-10, Addendum)
- Added `ECHO` project context and partner naming updates:
  - `Slavic Heart (ECHO)` for `ECHO`,
  - `Slavic Heart (Nansen)` for `Nansen 2026`.
- Added `activities_cfs_mobile_children` indicator and mapped it to ECHO defaults/override.
- Introduced `type_3` disaggregation for ECHO in `Indicator Monthly`:
  - fixed row hierarchy: `Female/Male` -> 4 age groups -> `Local/IDP/Returnee` x `Without/With disability`,
  - includes horizontal row totals and bottom vertical total.
- `type_3` now enriches disaggregation from profile sheets:
  - children from `Child Info`: `Age Current`, `Status IDP`, `Disability status`,
  - adults from `Adult Info`: `Age`, `Displacement status`,
  - adult disability falls back to `Without disability` when the field is missing in source.
- Safe Families monthly validation note:
  - `Indicator Monthly` uses threshold-event month (month of 5th unique visit), not first attendance month.
- `Reference` now includes explicit tables for:
  - project indicator defaults (`PROJECT_INDICATOR_PRESETS`),
  - partner-specific overrides (`PROJECT_PARTNER_INDICATOR_PRESETS`).
