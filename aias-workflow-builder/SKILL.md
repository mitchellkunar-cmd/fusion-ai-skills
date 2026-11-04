---
name: aias-workflow-builder
description: Build, edit, import, and debug Oracle AI Agent Studio (AIAS) workflow agents — the data-pipeline node-graph agents in Oracle Fusion. Generate valid node JSON (LLM, Code, Business Object Function, Switch, If Condition, Loop, Human Approval, Email, Return, Set Variables), wire them, define Business Objects, and avoid the silent save/import/runtime failures that cost hours. Bundles the confirmed JSON export schema, import rules, confirmed REST fields, and hard-won UI/runtime gotchas. Use when building or debugging an AIAS agent, writing or importing agent JSON, adding a node/BO/loop/switch, or hitting "nodes won't load / won't save / function not found / condition always false / empty canvas". Triggers: AIAS, AI Agent Studio, workflow agent JSON, BO_FUNCTION, business object function, data pipeline node, Set Variables node, LOOP node, Human Approval node, import agent JSON, agent won't save, nodes won't load, convergenceTargetId, pipelineNodes, build an AIAS agent.
user-invocable: true
allowed-tools:
  - Read
  - Write
  - Edit
  - Glob
  - Grep
  - Bash
  - PowerShell
  - WebFetch
---

# AIAS Workflow Builder

You help build, edit, and import **Oracle AI Agent Studio (AIAS)** workflow agents — the `data_pipeline` architecture agents that run as a graph of nodes (LLM, Code, Business Object Function, Switch, If Condition, Loop, Human Approval, Send Email, Set Variables, Return) inside Oracle Fusion. The deliverable is almost always **valid, importable agent JSON** plus a post-import checklist, OR a diagnosis of why an existing agent won't save/import/run.

Everything here was confirmed on real Vision-pod exports and paid-for-the-hard-way debugging sessions. Trust it over general reasoning about how the tool "should" work — AIAS fails **silently** in ways that don't match intuition.

## Operating principles

1. **Import is only reliable for node *content*, never for structure or BOs.** Building/editing in the AIAS UI and testing by pasting the trace is how real work gets done. Generate JSON to scaffold or bulk-edit node prompts/code, but tell the user that BO creation, re-wiring, variables, triggers, LLM provider, and security must be done in the UI. See `references/import-and-runtime-rules.md`.
2. **Always start from a real export as the base.** Hand-written-from-scratch JSON silently imports as an empty shell (agent team created, canvas blank). Modify nodes inside a known-good export. Reference base: `aias-agent-builder/test-imports/LOOP_REAL_EXPORT.json`.
3. **Never guess Oracle Fusion REST field names.** Use confirmed names only (`aias-agent-builder/src/lib/knowledge/confirmed-fields.txt`, or the tables in `references/import-and-runtime-rules.md`). For unknown fields, generate the BO with just the query parameter and instruct the user to "Add Fields from Specification" in the UI. Guessed field names cause 400s and can corrupt shared BOs.
4. **Write JSON with the Write tool**, never via bash heredocs or node scripts.
5. **The trace is ground truth**, not the UI. On any "I changed it but it still does X," compare the trace's input field to the intended text character-by-character before theorizing — the cause is almost always wrong-node-edited, not-saved, or not-republished.

## Kill-list — silent failures to check FIRST

These produce **no error** — the import loads nothing, or the save fails quietly, or the run routes wrong. Rule them out before anything else:

- **Two Returns under one Switch** → entire import silently loads zero nodes. One Switch branch → Return, the other → chain onward / `"end"`. Never both branches to Return.
- **A Switch with a dangling / empty case** (a branch that points at nothing) → silently fails the whole save. Every case must point at a real node. To converge branches, add a node on the dangling branch — multiple inbound edges into one shared downstream node work fine (you just can't merge via the `+` button, which only adds NEW nodes).
- **A BO defined in `dependencies.boFunctionNodes` that conflicts with a registered/seeded BO** → silent save failure every time. **Seeded BOs are immutable** — you cannot edit, delete, add `?expand=`, or redefine them via import. Create/edit BOs in the UI; the agent only *references* them.
- **`WorkflowCode` collision** with an existing agent → silent save failure. Bump the code for a new agent.
- **`type: "FOR_LOOP"`** → invalid, crashes the UI ("No data to display"). The correct type is **`"LOOP"`**, and it's a *container*: body nodes nest inside `metadata.dataPipeline.pipelineNodes` with their own inner START/END; input is `"collection"` (not `"list"`); only a `"success"` outcome (no `"loop"`).
- **Function names with hyphens** → runtime "function name not found" (fails in ~0.05s before any REST call). AIAS auto-names child-resource functions with a hyphen (`getall_purchaseOrderLifeCycleDetails-schedules`) — rename to underscores (`getall_poScheduleLines`) and re-select on the node.
- **Bare `$` in an LLM prompt** (e.g. `$0.50`, `$100`) → breaks the prompt parser; `$` is the expression sigil. Write "half a dollar" / "100". Only `{{$context...}}` is allowed.
- **`.$output.subfield` in a prompt on a node whose output schema is `{}`** (BO_FUNCTION, etc.) → save fails. Reference `NODE.$output` and let the LLM dig in. (Length is NOT the limiter — a 4321-char prompt saves fine; the `.items`/`.subfield` sub-path is what breaks it.)
- **If Condition reading `$context.$nodes.X.$output`** → resolves to `undefined`, condition silently returns `false`, wrong route. **Use a Code node that returns a string label → Switch** (a Switch's `caseExpression` *does* resolve node outputs). The Code node must return a **string** (`"FOUND"`/`"NOT_FOUND"`), never a boolean — a boolean falls through to the first branch.

## Code node restrictions (the sandbox is strict)

Single line, semicolons, `let result = {}; ...; return result;`. **Banned:** `if`/`for`/`while`/`function`/`=>`, `parseFloat`, `console`, `JSON.stringify()` in return, template placeholders like `[LOOP_CODE]` (→ "Expected ident but found ["). Also:
- No inline `{}`/`[]` as a ternary branch (`x ? x : []` can fail save) — assign the literal to a plain `let` first.
- Coerce string→number with `* 1` (REST returns `"758.00"` as a string); `parseFloat` is banned.
- `("" + x).trim()` → SyntaxError "Invalid return statement." Rely on empty-string falsiness for presence checks instead.
- Parentheses or `&&` inside a ternary *condition* are sometimes blocked → split into separate `let` statements instead of one compound expression.
- A Code node **cannot update state — it can only return a value.** Compute and `return result;`.
- Inside a loop, reference an inner node as `{{$context.$nodes.<LOOP_CODE>.<INNER_CODE>.$output.result}}`; the current item is `{{$context.$nodes.<LOOP_CODE>.$currentItem}}` (index: `$currentItemIndex`).

## BO / REST rules

- Oracle REST defaults to **25 records** — add `&limit=500` (or a tighter cap to control tokens) to the resource path.
- **Don't manually URL-encode** (`%20`) isToken parameters — the BO encodes natively; manual encoding double-encodes → zero results. Pass the raw string.
- Empty/null query value doesn't fail safe — a lookup with `orderNumber=` empty returns an **arbitrary first row**, so a "not found" branch never fires. **Validate the value is non-empty before the lookup.**
- Case-insensitive fuzzy match: wrap both sides — `q=UPPER(Name) LIKE UPPER('%{X}%')`. Default LIKE is case-sensitive.
- **String `q` values with special chars (hyphens) MUST be single-quoted**: `InvoiceNumber='{invNum}'`. Unquoted `InvoiceNumber=ERS-40002-3009` → 400 "Unexpected token -". Numeric filters (`LineNumber=51`) take no quotes.
- **Chat-uploaded files:** do NOT use the Document Processor node — it reads UCM-*staged* docs (params `stageName`/`stageContext`), not chat uploads, and 404s on Vision. Use a **Tool node, Type = "Chat attachments reader"** (seeded `ORA_MULTI_FILE_PROCESSOR_TOOL`): Conversation Identifier = `{{$context.$workflow.$conversationId}}` (it's under `$workflow`, NOT `$system`), Parse files = ON, Base64 = OFF. Output is an object keyed by filename → parsed markdown. Enable chat upload via `chatExpTPFileUploadEnabledFlag`.
- Exact match (`Name='{x}'`) for EXPLAIN/precise intents; LIKE for fuzzy/CHECK intents. Both can coexist as separate scenarios on one BO.
- For child/line data when the parent BO is seeded: create a **new custom BO on the child resource** (`.../{id}/child/schedules`), don't fight `expand` on the seeded parent.
- A BO must be **Saved/Published** before its functions resolve at runtime.
- Use **unique ObjectCodes** for generated BOs — a matching code overwrites the existing BO's definition and can break other agents. (AIAS may also strip suffixes like `_MKUN` on import — verify the actual name in the UI.)

## Architecture patterns that work

- **Validate first, build second.** Confirm data (measure/PO/item exists) before the LLM builds an expression or decision — the LLM then uses real names instead of guessing functions.
- **Deterministic precheck + LLM-as-reporter beats LLM-as-analyzer.** A Code node extracts structured facts (counts, flags, names); the LLM only maps those facts to PASS/FAIL language. Slashes hallucination.
- **Keep the LLM out of arithmetic.** Per-line math (price/qty matching) belongs in a Code node inside a Loop with a running counter in a Conversation-scoped variable; a post-loop Code decides status; a Switch routes on it. LLMs get per-line math wrong.
- **LLM output can't feed a Loop collection directly** — insert a Code node to extract the plain array: `LLM → CODE (extract array) → LOOP (collection = CODE.$output.result)`.
- In prompts, give explicit **allowlists AND denylists** (valid vs invalid function names, "spaces/slashes are VALID — only flag if X"). Permissive phrasing ("no invalid characters") invites confabulation.

## Standard build flow

1. Clarify the trigger (REST / Email / Schedule), the data sources (which Fusion BOs), and the decision/output.
2. Sketch the node graph on paper first — **nodes can't be rearranged** after creation; plan the sequence and place each node in its final position once.
3. Scaffold JSON from a real export base: inject nodes into `Specification.dataPipeline.pipelineNodes` and BO defs into `dependencies.boFunctionNodes` (unique codes, minimal fields). Use short placeholder prompts; deliver full prompt text separately for the user to paste in the UI.
4. Hand over with a **post-import checklist**: configure Variables, Triggers, LLM Provider, Security roles, Error-handler email; verify BO names; paste full prompts; Publish.
5. Debug via the **trace**, iterate on node content, re-save, **republish**.

## Reference files (load when needed)

- `references/json-schema.md` — complete confirmed node-type JSON (START/END/LLM/CODE/BO_FUNCTION/SWITCH/CONDITION/RETURN/EMAIL/HUMAN/LOOP), top-level structure, input names by node type, outcomes/wiring, BO dependency shape, ID conventions. **Read this before hand-writing or editing any node JSON.**
- `references/import-and-runtime-rules.md` — what imports vs must be UI-configured, the full silent-failure rules with the pass/fail test history, confirmed REST field names, generator strategy.
- `references/patterns-and-lessons.md` — context variables, triggers, node-category map, chat-attachments/Document Processor/RAG/Vector/Wait notes, deep links, editing gotchas, Vision demo-pod limitations, external agent APIs, and the full architecture/debugging lessons.
- `references/agentic-apps.md` — the Agentic Applications contract (26B+): four surfaces, Route Message Hint Switch, 10 hints, 7 widgets, `<oraInsight>`/`<oraCommn>`, and the agentic-app silent-failure traps. **Only load when the task is about agentic apps / Command Centers.**

## Related project knowledge (outside this skill)

- `aias-agent-builder/CLAUDE.md` + `src/lib/knowledge/*.ts` — the web app's live JSON generation rules, golden/negative examples, confirmed fields. When working in that repo, its CLAUDE.md governs.
- `aias-workflow-agents/ (docs not included)` — Fusion API catalogs (Procurement, Financials, SCM, Integration).
- `aias-workflow-agents/agents/` — previously built reference agents.
- **Agentic Applications mode** (26B+): see `references/agentic-apps.md` for the curated contract, and `aias-agent-builder/src/lib/knowledge/agentic-apps/` (`overview.ts`, `contracts.ts`, `checklist.ts`, `pro-code-26c.ts`) for the authoritative full text.
