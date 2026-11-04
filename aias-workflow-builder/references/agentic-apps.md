# AIAS Agentic Applications Mode (26B+)

When a workflow agent must back a composable **agentic-app workspace** (Sourcing / Procurement Command Center, etc.) rather than run standalone, it has to conform to the Agentic Applications protocol. This is a *conditional* concern — only engage it when the user mentions agentic apps, Message Hints, `oraInsight`, Command Centers, or the surfaces below. Otherwise build a normal workflow agent.

**Authoritative source (read for exact text/token-for-token contracts):** `aias-agent-builder/src/lib/knowledge/agentic-apps/` — `overview.ts` (small, always-loaded), `contracts.ts` (~14K tokens, the full contracts), `checklist.ts` (pre-pub checklist + rubric + binding matrix), `pro-code-26c.ts` (26C roadmap: Policy Node, Memories, Connectors/MCP, Pro Code CLI, AIU pricing — read only if targeting 26C). The web app injects `contracts.ts` only when `detectsAgenticAppIntent()` matches trigger words ("agentic app", "Message Hint", "InitDisplay", "oraInsight", "FillParameters", "Sourcing/Procurement Command Center", …).

## Architecture

- **Four app surfaces**, each backed by its own workflow agent: **Information Display**, **Ask Oracle** (Advisor/Query), **Priority Actions**, **Communications**.
- **Only workflow (Switch-routed) agents can back a surface** — hierarchical/LLM-led agents cannot.
- **Publication gate:** `AiAppsCompatibleFlag: true` ("Expose to Agentic Apps") **and** the agent Published. Marketplace listing additionally needs Cost Savings + Time Savings values.
- **LLM Provider** is set at the Agent Team level (as always).

## The Route Message Hint Switch (mandatory top-level)

Every agentic-app agent starts with a Switch: `caseExpression = {{$context.$triggers.REST.$input.OraMessageHint}}`, one case per hint it handles.

**10 Message Hints:** `Summary`, `InitSubtitle`, `InitDisplay`, `InitActions`, `InitCommunications`, `Query`, `InvokeAction`, `AdditionalContent`, `FillParameters`, `SendCommunication`.

## Info-Display widgets (7)

`patternId` ∈ `chart`, `card`, `messageList`, `changeList`, `multiRecord`, `record`, `sankey`. The widget allowlist is **EMPTY by default** on each LLM node's "App Experience" tab — nothing renders until you allow the widget there.

## Actions — `<oraInsight>`

XML-wrapped JSON with: `title`, `shortDescription`, `actionText`, `followUpCommand`, `priority`. `followUpCommand` is exactly one of `ora.Invoke`, `ora.Agent`, `ora.App.*`.
- **Action payload convention:** `<actionCode>-<entityId>`, delivered via `$context.$system.$inputMessage`, parsed with `.split("-")`.
- **InvokeAction is a 3-stage pipeline:** Catch (CODE parse) → Execute (BO_FUNCTION mutation) → Confirm (LLM card).
- **IF-DATA-NEEDED routing:** CODE "Verify App Action Code" → CONDITION splits BO-prefetch (init hints) vs direct InvokeAction.

## Communications

Two paths: agent-generated `<oraCommn>` (email/text only) and app-defined template-based (PDF/PPT/email/text). **5-stage lifecycle:** Suggest → Prefill → Fill → Review → Send. Recommended: a shared `<DOMAIN>_COMMS` agent as the Target Agent.

## Silent-failure traps (agentic-apps-specific)

- **FillParameters prompt MUST reference all three context expressions** — `{{$context.$variables.<PAYLOAD>}}`, `{{$context.$app.$OraUserContext}}`, `{{$context.$app.$OraCommParamsToFill}}` — or the Subject/Body render **blank with no error**. This is the single most common agentic-app silent failure.
- **Terminal-node rule:** every branch must END with an LLM / Agent / Workflow node — **never** a CODE or BO_FUNCTION node.
- **Every surface fails silently to a blank region.** Diagnose with the browser console `turnOnDebugging()` (see `checklist.ts` 8-binding-surface troubleshooting matrix).
- **Agent `description` is load-bearing** — Ask Oracle's Orchestrator routes on it; it must exhaustively list what the agent handles AND what it does NOT.
- **60-second per-hint timeout** on the whole workflow execution — pre-fetch shared BO data once, parallelize independent calls.
- **Marketplace rubric criterion #1:** every node needs an inline `metadata.description`.

## Prompt templates (3 specialized structures)

- **Information-Display:** DATA / TASK / RULES / RECORD MODEL
- **Communications:** QUALIFICATION / TONE / CONTENT / RULES / OUTPUT STRUCTURE
- **Query:** ROLE / TONE / DATA / TASK / QUERYABLE FIELDS / RULES
