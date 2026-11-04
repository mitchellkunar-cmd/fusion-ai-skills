# AIAS Patterns, Context Variables & Build Lessons

Reference for wiring, triggers, node behaviors, and the architecture/debugging lessons that make agents actually work.

## Context variables

| Variable | Meaning |
|---|---|
| `$context.$system.$currentDate` / `$currentDateTime` | Current date / date-time |
| `$context.$system.$inputMessage` | User chat input |
| `$context.$system.$triggerType` | Trigger type |
| `$context.$workflow.$name` / `$traceId` | Workflow name / trace ID |
| `$context.$workflow.$conversationId` | Conversation ID (feed to the Chat attachments reader tool — note it's under `$workflow`, NOT `$system`) |
| `$context.$user.$name` | Logged-in username |
| `$context.$triggers.REST.$input.<InputName>` | Webhook variable |
| `$context.$triggers.EMAIL.$input.subject` | Email trigger subject |
| `$context.$triggers.EMAIL.$input.attachments[0].context` | Email attachment content |
| `$context.$triggers.EMAIL?.$input?.headers?.["return-path"]?.[0]` | Sender email (null-safe `?.` / `??` work) |
| `$context.$nodes.<code>.$status` | "success" / "failure" |
| `$context.$nodes.<code>.$output` | Node output (avoid `.subfield` on `{}`-schema nodes) |
| `$context.$nodes.<code>.$error.$info` / `.$error.$code` | Error message / code |
| `$context.$nodes.<code>.$currentItem` / `.$currentItemIndex` | Current item / index inside a Loop |
| `$context.$variables.<NAME>` | A workflow variable's value |
| `$context.$nodes.<rag>.$output.value` / `.$output.citations[0].citedText` | RAG answer text / citation |
| `$output.items[0].FieldName` | Array indexing in expressions |
| `$context.$nodes.<code>.$actionPerformed` | Human Approval: APPROVE/REJECT/REQUEST_CHANGES |
| `$context.$nodes.<code>.$feedbackReceived` / `.$iterationsPerformed` | Human Approval feedback / iterations |

## Triggers (agent must be published; multiple triggers allowed)

**Webhook (REST)** — variables (name+type) as REST params; access `$context.$triggers.REST.$input.<VAR>`. Webhook-enabled workflows do NOT appear in chat. Export: `{ "type": "REST", "inputs": [...] }`.

**Email (inbound)** — Credentials tab → Email Account (Account Name, Address, Folder, Polling Interval); auth via Tenant/Client Id/Secret. One workflow = one inbound account; folder must exist + mailbox rule routes to it. `$context.$triggers.EMAIL` is truthy when email-triggered. **Dual-trigger pattern:** check `$context.$triggers.EMAIL` first, fall back to REST.

**Schedule** — Interval (recurring by sec/min/hr/day + anchor) and/or Recurrence (calendar one-time or repeating). Requires `FAI Batch Job Manager Duty` (`ORA_DR_FAI_BATCH_JOB_MANAGER_DUTY`).

## Node behaviors & UI facts

- **Nodes can't be rearranged** after creation — plan the sequence, place each node in its final position once; re-wiring often forces delete/recreate.
- Deleting a regular node (LLM/Code/BO) does NOT cascade to nodes below. Only control nodes (Loop, If, Switch) cascade.
- **Set Variables** = Name (dropdown) + Value (expression) per row, ⊕ to add rows. Value is JUST the expression — never paste `varName = {{expr}}` (throws "Enter valid expression"). A value referencing another node validates only when that node is upstream/connected; if it balks, route the downstream Switch to read `$output.result` directly.
- **Variable scope**: dropdown shows "User Question" / "Conversation" (JSON calls it JOB). Use **Conversation** for values that persist across loop iterations. Reset accumulators (e.g. `failCount = 0`) in a Set Variables *after* they're read so the next run starts clean.
- **For Loop** = iterate a collection; **While Loop** = repeat-until-condition. Use **Sequential** (not Parallel) for accumulation.
- The Vision/AIAS UI is glitchy (panels re-expand, spec fields change). Save often; a stuck editor can look like a real error.

## Editing / paste gotchas (these masquerade as save errors)

- **A stuck editor state masquerades as a "save error."** When a prompt/field edit keeps failing to save with no real reason, **close the node and reopen it fresh** — the clean text then saves. Confirmed repeatedly (VALIDATE prompt edits blank-save-failed until close+reopen).
- **Long Code one-liners and long `{{ }}` tokens: paste from a FILE, not from chat.** Chat/editor soft-wrap inserts a **real newline** inside a `"…"` string literal → `SyntaxError: Missing close quote`; or inside a long `{{$context.$nodes.X.$output.result}}` token → the token won't resolve → blank value / dead link. Keep long expressions on ONE unbroken line; verify no newline sits inside the `{{ }}`.
- **Paste ONLY the expression** into a Value / Email-body / Return-value field, never surrounding prose — `{{$context.$nodes.GENERATE_REPORT.$output}}` alone. Wrapping text makes the whole thing render literally.
- **Adding an instruction sentence to a prompt can trigger the blank-save error, while adding the output-spec field alone works.** When you need the LLM to populate a new field (e.g. `POLineNumber`), add it to the node's output specification and let the LLM infer it from context — don't also add a prompt sentence if the save starts failing.

## Vision demo-pod known limitations (oraclepdemos.com)

The author works primarily on the Oracle Vision demo pod. Several AIAS features are **not functional there** (same family of "demo pod doesn't run this engine" failures) — design around them, don't debug them:

- **Async Human Approval is DEAD** — the timeout scheduler + mailbox-polling engine doesn't run; the node suspends `ORA_USER_INPUT_REQUIRED` and **never resumes and never times out**, even on a Published agent. **Stop building on the Human Approval node** for anything async. (Also: `LoopBackNodeId is required for feedback` on Reject when feedback is ON — set a LoopBackNodeId, or turn Feedback OFF to avoid needing one.)
- **Outbound email spoofs the From** — AIAS relays approval emails via Oracle UMS stamped `From: <your address>`, so recipient servers reject on SPF/DKIM (`550-5.7.26 unauthenticated`). Built-in **Send Email** notification nodes DO deliver (AIAS's own transport). Fix for authenticated send = a prod tenant, or add Oracle's relay to the domain's SPF/DKIM.
- **Create-record via BO POST is corrupted** — AIAS's payload templating mangles any dynamic **numeric** value on the way out (`25009 wrong data type` / `27521 unable to parse`), no matter how you shape it (quoted, unquoted, String/Number params, Code-built `{{body}}`, Basic vs native auth). An identical curl payload creates the record every time. Treat writes that need dynamic numbers as a documented limitation on this pod.
- **Document Processor 404s** (see above) — use the Chat attachments reader tool instead.

## Human Approval design note (when the async engine DOES work — prod)

Match Outcome[PARTIAL] → LLM summary → HUMAN (Email channel; feedback OFF avoids the LoopBackNode requirement; message template `to`/`from` + `{{summary.$output}}`; set a timeout template) → node suspends `ORA_USER_INPUT_REQUIRED` → `APPROVAL_DECISION` switch on `$actionPerformed` → notify/return branches. The **inbound-email intake account must be SEPARATE from the Approver account** (one account can't be both), and inbound email triggers require the agent to be **Published**.

## Document Processor / RAG / Vector DB / Wait

- **Document Processor**: cascading Family → Product → BO → Function. Invoice parsing: FIN → Financial Common → Doc IO Unstructured Document Recognition → `unstructuredRecognition` (structured template invoices → Doc IO Structured Document Recognition). Params `stageName`/`stageContext`. ⚠️ **It reads UCM-*staged* documents, NOT chat uploads** — and 404s on the Vision pod. Wrong tool for a file a user drops in chat.
- **Chat attachments (the correct tool for chat uploads)**: a **Tool node, Type = "Chat attachments reader"** (seeded `ORA_MULTI_FILE_PROCESSOR_TOOL` / Runtime File Processor). Config: **Conversation Identifier = `{{$context.$workflow.$conversationId}}`** (under `$workflow`, not `$system`), **Parse files = ON**, **Get raw Base64 = OFF**, no output-spec field. Output = an object keyed by filename → parsed **markdown**, plus `ORA_CHAT_ATTACHMENTS_RAW_FILECONTENT`. Downstream nodes read `{{$context.$nodes.<READER_CODE>.$output}}` (whole). Enable uploads in Chat Experience ▸ file upload (`chatExpTPFileUploadEnabledFlag`). Email-trigger attachments are a different path: `$context.$triggers.EMAIL.$input.attachments`.
- **Deep links (open a Fusion record from an email)**: build the link **inline in the email body** — the native AIAS "Deep Link" BO type does NOT work as a callable node (throws `Cannot invoke ...toString() because "replacement" is null` and breaks the whole run). AP invoice pattern: `https://<pod>/fscmUI/faces/deeplink?objType=AP_VIEWINVOICE&action=VIEW&objKey=InvoiceId={{$context.$nodes.EXTRACT_INVOICE_ID.$output.result}}` (use `AP_VIEWINVOICE`/`AP_EDITINVOICE`, NOT `AP_INVOICE` → white screen; key is `InvoiceId`, capital I).
- **RAG Document Tool**: grounded Q&A over a curated static corpus. Pattern: RAG → LLM extract (JSON) → action/HITL. Gate usage; fall back on no results / low confidence. Place RAG AFTER data validation, before the final builder LLM.
- **Vector DB**: reusable knowledge memory across runs. Write knowledge capsules with rich metadata + stable IDs (UPSERT); read with tight retrieval + metadata filters + score threshold + fallback. ~50KB/doc, default 15 results (10 semantic + 5 text).
- **Wait node** (26B, not 26A): max 60 min; Loop-Back node + Max Iterations for polling. Outputs `ORA_USER_INPUT_REQUIRED` (looping) / `WAIT_TIME_EXPIRED_AND_MAX_ITERATIONS_REACHED` (done).
- **Workflow Node** calls a *published* agent team as a reusable sub-workflow; **Agent Node** embeds a hierarchical agent within the current workflow. Embedded workflows (via Workflow Node) cannot include Human Approval or Wait nodes.

## Limits

- Chat upload: 5 files, 50 MB combined (PDF, TXT, DOCX, XLSX, PNG, JPEG).
- RAG ingestion: DOCX/PPTX/XLSX, PDF, PNG/JPEG, HTML/Markdown/TXT.

## External agent APIs

- **invokeAsync**: `POST /api/fusion-ai/orchestrator/agent/v1/<team_code>/invokeAsync` → jobId; poll `POST .../status/<jobId>` (RUNNING/WAITING/COMPLETE/ERROR). OAuth 2.0; modes ADMIN/END_USER; PUBLISHED/DRAFT.
- **A2A**: discovery `GET .../a2a/v1/{CODE}/.well-known/agent.json`; send `POST .../a2a/v1/{CODE}` (`method:"message/send"`); poll (`method:"tasks/get"` + jobId).
- **Data Source Applications** (26A): Credentials → Data Source Applications → OAuth to non-Fusion systems; BO resource type "Data Source Application" references it.

---

## Architecture lessons (make the agent correct, not just valid)

1. **Validate FIRST, build/decide SECOND.** Confirm the data (measure/PO/item exists) before the LLM builds an expression or makes a decision. The LLM then uses confirmed names instead of guessing functions (it will reach for `Lag`/`OFFSET`/`Max` from SQL/programming habit even when RAG retrieved the right docs).
2. **Deterministic precheck + LLM-as-reporter beats LLM-as-analyzer.** A Code node extracts structured facts (paren balance, arg counts, function names, similarity flags); the LLM only maps those facts to PASS/FAIL + one-sentence reasons. Slashes the hallucination surface — the LLM can't invent which problems exist, only describe the flagged ones.
3. **Keep the LLM out of arithmetic.** Per-line price/qty matching belongs in a Code node inside a Loop with a running counter (Conversation-scoped variable); a post-loop Code decides status; a Switch reads it. The LLM's per-line math is unreliable (it called a half-price line "PriceMatch PASS" repeatedly).
4. **LLM output can't feed a Loop collection directly** — the `$output` wraps JSON; a loop needs a plain array. Pattern: `LLM → CODE (extract array) → LOOP (collection = CODE.$output.result)`.
5. **Explicit allowlist AND denylist in prompts.** List valid AND invalid function names. When a precheck already validated something, tell the LLM to trust it and bound its job to the specific known failure modes — permissive phrasing ("no invalid characters") invites confabulation (the LLM decided "spaces are invalid, must quote" when all examples used bare names with spaces).
6. **RAG placement**: after the validation loop, before the final builder LLM — the builder then has both real system data and syntax docs. RAG semantic search doesn't always surface the right chunks; restructuring so validation precedes building fixes grounding better than tuning retrieval.
7. **Exact-match vs LIKE**: exact (`Name='{x}'&limit=10`) for EXPLAIN/precise intents — dropped tokens 78% and removed "Copy of..." noise vs LIKE returning seeded + user copies. Reserve LIKE (fuzzy) for CHECK intents where the user might mistype.
8. **LLM measure/entity extraction drops qualifiers** ("3 years ago"). Prompt must explicitly say "include time qualifiers like 1 year ago, 3 years ago."

## Debugging lessons

9. **The trace's input field is ground truth.** On "I changed it but it still does X": compare the trace's prompt input to the intended text character-by-character. Mismatch = wrong node edited, not saved, or not republished. Don't debate what's "in the UI."
10. **Suspect intermediate Code nodes when a BO returns wrong-but-plausible data** (e.g. 20 alphabetical results unrelated to the search term). A relic Code node silently passed an empty/wrong value into the BO parameter → LIKE with empty string → first N rows alphabetically. Bypass the Code node by pointing the BO param directly at `$currentItem`; if output changes dramatically, the Code node is the bug — delete it.
11. **Empty collection cascades**: empty loop collection → empty `$currentItem` → empty BO filter → unfiltered GET returning the entire catalog (253K+ tokens). Trace loop collection expressions carefully; a node-code typo (missing underscore, wrong prefix) silently resolves to empty.
12. **The `If Condition` trap** (repeat of the big one): If Condition CANNOT read `$context.$nodes.X.$output` — resolves undefined → silently false → wrong route. Use Code (returns a string label) → Switch. The Code node must return a **string**, not a boolean — a boolean matches no case and falls through to the first/true branch (a not-found invoice slipped to FOUND and 404'd).

## Reference locations

- JSON generation rules + golden/negative examples: `aias-agent-builder/CLAUDE.md` + `src/lib/knowledge/*.ts`
- Confirmed API fields: `aias-agent-builder/src/lib/knowledge/confirmed-fields.txt`
- Fusion API catalogs: `aias-workflow-agents/ (docs not included)` (Procurement, Financials 53+, SCM 516, Integration 400+)
- Built reference agents: `aias-workflow-agents/agents/`
- Real LOOP export base: `aias-agent-builder/test-imports/LOOP_REAL_EXPORT.json`

> Note on Fusion Procurement writes: POs and Purchase Agreements are read-only via REST — use Draft POs / Import Requests; Receipts are in the separate Receiving REST API.
