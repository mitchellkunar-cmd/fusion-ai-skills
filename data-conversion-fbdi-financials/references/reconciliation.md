# Reconciliation, Mock Iterations & Sign-off

A conversion is not "done" when the load succeeds — it's done when it **reconciles** and the business signs off. Record counts alone are never sign-off.

## Three-point reconciliation (per object, every load)

Reconcile across three points and prove they agree:

```
SOURCE extract  →  INTERFACE table  →  BASE (application) tables
   control totals    loaded count       imported count + $ total
```

- **Count:** source rows = rows loaded = rows imported + rows rejected. Any gap is unexplained data loss — chase it.
- **Control totals:** the money must tie, not just the count. Examples:
  - **GL:** sum of debits and sum of credits by period and by balancing segment; debits = credits.
  - **AP:** invoice count + total invoice amount by source/supplier.
  - **AR:** transaction count + total by transaction type/customer.
  - **Fixed Assets:** total cost + total accumulated depreciation by category → tie to legacy asset register.
- **Spot-check** a sample of high-value / edge-case records field-by-field in the Fusion UI.

## Cross-object reconciliation (the trap)

If you convert **both** subledger opens and GL opening balances, decide and document whether the subledger opens are **included in** or **additive to** the GL opening trial balance. Double-counting here is the classic conversion reconciliation break. Reconcile:
- Converted open AP total → AP liability opening balance in GL.
- Converted open AR total → AR asset opening balance in GL.
- Converted asset NBV → asset/accum-depr opening balances in GL.

## Mock-iteration tracking

Conversions run Mock 1 → Mock 2 → Dress Rehearsal → Cutover. Track per object per mock:

| Object | Mock | Records in | Loaded | Rejected | Error % | Load time | $ reconciled? | Sign-off |
|---|---|---|---|---|---|---|---|---|

- **Error %** must trend toward zero across mocks; a flat or rising rate means a mapping/crosswalk problem, not bad luck.
- **Load time** informs the cutover runbook timing and whether batching is needed.
- The **Dress Rehearsal** should mirror cutover exactly (volumes, sequence, cutoff) — no shortcuts.

## Sign-off artifacts (offer to generate)

- **Reconciliation report** per object (source vs interface vs base, control totals, variance, explanation of any reject) — template in `templates/reconciliation-report-template.csv`.
- **Cutover runbook**: ordered object list, owner, start/finish, dependencies, go/no-go gates.
- **Exception log**: records intentionally excluded from conversion (with business reason) so reconciliation variances are explained, not mysterious.

Only generate these when the user asks (skill default) — reconcile and present in chat first.
