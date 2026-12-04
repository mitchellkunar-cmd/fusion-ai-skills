# AIAS Workflow JSON Export Schema

Confirmed from real exports: `WMS_INVENTORY_EXPIRY_ASSISTANT_TEMPLATE` (LLM, SWITCH, CONDITION, BO_FUNCTION, RETURN), `AP_THREE_WAY_MATCH_AGENT` (adds CODE, EMAIL, HUMAN), and `LOOP_REAL_EXPORT.json` (LOOP container). Read this before hand-writing or editing any node JSON.

## Top-Level Structure

```json
{
  "Specification": {
    "dataPipeline": {
      "pipelineNodes": [ ...nodes... ],
      "rootNode": "start",
      "variables": [
        { "id": "1773670341385", "name": "MatchStatus", "type": "string" },
        { "id": "1773670357970", "name": "TolerancePercent", "type": "number" }
      ],
      "errorHandlers": [
        { "type": "EMAIL", "inputs": [
          { "name": "toList", "type": "string", "value": "" },
          { "name": "ccList", "type": "string", "value": "" },
          { "name": "subject", "type": "string", "value": "" },
          { "name": "body", "type": "string", "value": "" }
        ] }
      ]
    },
    "jsonSchemaName": "Workflow.spec",
    "jsonSchemaVersion": "1",
    "inputs": [],
    "outputSpecification": " ",
    "agentsValueMappings": [],
    "humanApprovalFlag": true,        // true iff any HUMAN node exists
    "triggers": [ { "type": "REST", "inputs": [] } ],
    "chatExpTPFileUploadEnabledFlag": false,
    "chatExpThirdPartyDetails": [],
    "policyIds": []
  },
  "dependencies": {
    "boFunctionNodes": [ ...BO defs... ],
    "agentNodes": [], "workflowNodes": [], "documentProcessorNodes": [],
    "ragDocumentToolNodes": [], "toolNodes": [], "externalRestNodes": []
  },
  "WorkflowCode": "AP_THREE_WAY_MATCH_AGENT_",   // must be UNIQUE — collisions silently fail save
  "Name": "MKUN AP Three Way Match Agent",
  "Description": "...",
  "Family": "FIN",
  "Product": "PAYABLES",
  "HiddenFlag": false,
  "UseCaseId": "NA",
  "SourceWorkflowId": null,
  "AccessModifier": "public",
  "StartQuestionOne": null, "StartQuestionTwo": null, "StartQuestionThree": null,
  "FollowUpPromptEnabledFlag": false,
  "FollowUpPrompt": "...",
  "Architecture": "data_pipeline",
  "MaximumInteractions": null,
  "StartAgentId": null,
  "agents": [], "agentMappings": [],
  "partnerMetadata": { "Description": "...", "Name": "Mitch Kunar" }
}
```

## Node Base Shape

Every node has:
```json
{
  "metadata": { "name": "...", ... },
  "outcomes": { ... },
  "code": "UPPER_SNAKE_CASE",          // "Extract Email Attachment" → EXTRACT_EMAIL_ATTACHMENT
  "id": "1773670421698",               // 13-digit timestamp-like number
  "inputs": [ ... ],
  "type": "LLM"                        // node type enum
}
```
Optional: `convergenceTargetId` (on SWITCH, CONDITION, RETURN — usually `"end"`), `outputSpecification`.

> **Node code generation:** current AIAS (26A) uses UPPER_SNAKE_CASE (spaces/special chars → `_`). AIAS may auto-add leading/trailing underscores (`EXTRACT_CHECK_MEASURE_NAME_`) — always read the EXACT `code` field before referencing it in an expression; a wrong code silently resolves to undefined.

## Node Types

### START
```json
{ "metadata": { "description": "Start of data pipeline", "name": "Start" },
  "outcomes": { "success": "<firstNodeId>" }, "code": "START", "id": "start", "inputs": [], "type": "START" }
```

### END
```json
{ "metadata": { "description": "End of data pipeline", "name": "End" },
  "outcomes": {}, "code": "END", "id": "end", "inputs": [], "type": "END" }
```

### CODE
```json
{
  "metadata": {
    "name": "Extract Email Attachment",
    "returnType": "object",            // object | string | number | boolean | array
    "sourceCode": "let result = {}; result.source = \"EMAIL\"; return result;"
  },
  "outcomes": { "success": "<nextNodeId>" },
  "code": "EXTRACT_EMAIL_ATTACHMENT",
  "id": "1773670421698",
  "inputs": [],                        // CODE nodes have NO inputs
  "outputSpecification": "{ auto-generated result/timeout/error schema — always identical }",
  "type": "CODE"
}
```
`sourceCode` is single-line (semicolons). `outputSpecification` is the standard auto schema with `result`, `timeout`, `error`. See SKILL.md for the sandbox restrictions.

### LLM
```json
{
  "metadata": { "name": "Validate and Normalize Invoice" },
  "outcomes": { "success": "<nextNodeId>" },
  "code": "VALIDATE_AND_NORMALIZE_INVOICE",
  "id": "1773670629768",
  "inputs": [
    { "id": "<nodeId>_1", "name": "prompt", "type": "string",
      "value": "Prompt text with {{$context.$nodes.X.$output}} expressions" }
  ],
  "outputSpecification": "{ ...JSON schema string... }",   // omit or " " if no structured output
  "type": "LLM"
}
```

### BO_FUNCTION
```json
{
  "metadata": {
    "businessObjectCode": "ORA_PRC_PURCHASING_LOOKUPPOHEADERID",
    "functionName": "getall_purchaseOrders",     // NO hyphens — hyphens fail at runtime
    "name": "Lookup PO Header ID",
    "errorNodeId": "<errorHandlerNodeId>"         // optional
  },
  "outcomes": { "success": "<nextNodeId>" },
  "code": "LOOKUP_PO_HEADER_ID",
  "id": "1773688645328",
  "inputs": [
    { "id": "<nodeId>_1", "name": "q", "type": "string",
      "value": "{{$context.$nodes.BUILD_LIFECYCLE_LOOKUP.$output.result.queryString}}" }
  ],
  "outputSpecification": "{}",                     // ALWAYS "{}" for BO_FUNCTION
  "type": "BO_FUNCTION"
}
```
Because output spec is `{}`, downstream prompts must reference `NODE.$output` (not `.$output.subfield`).

### SWITCH
```json
{
  "metadata": { "name": "PO Found Check" },
  "outcomes": { "FOUND": "<nodeId>", "NOT_FOUND": "<nodeId>" },
  "code": "PO_FOUND_CHECK",
  "convergenceTargetId": "end",
  "id": "1773672939363",
  "inputs": [
    { "id": "<nodeId>_1", "name": "caseExpression", "type": "string",
      "value": "{{$context.$nodes.CHECK_PO_RESULT.$output.result}}" }
  ],
  "type": "SWITCH"
}
```
`caseExpression` DOES resolve node outputs (unlike CONDITION). Feed it from a Code node returning a string label. **Never put Return on both branches** (see import rules).

### CONDITION (If Condition)
```json
{
  "metadata": { "name": "PO Found" },
  "outcomes": { "true": "<trueNodeId>", "false": "<falseNodeId>" },
  "code": "POFOUND",
  "convergenceTargetId": "end",
  "id": "...",
  "inputs": [
    { "id": "<nodeId>_1", "name": "condition", "type": "string",
      "value": "{{$context.$nodes.FETCH.$output.items[0]}} != null" }
  ],
  "type": "CONDITION"
}
```
⚠️ CONDITION **cannot read** `$context.$nodes.X.$output` — it resolves to undefined and the condition silently returns false. Prefer Code→Switch for branching on a node's output.

### RETURN
```json
{
  "metadata": { "name": "Return PO" },
  "outcomes": {},
  "code": "RETURN_PO",
  "convergenceTargetId": "end",
  "id": "1773673073743",
  "inputs": [
    { "id": "<nodeId>_1", "name": "returnValue", "type": "string", "value": "NO_PO_FOUND" }
  ],
  "type": "RETURN"
}
```

### EMAIL (Send Email)
```json
{
  "metadata": { "name": "Notify Auto Approve", "type": "GENERIC" },
  "outcomes": { "success": "<nextNodeId or 'end'>" },
  "code": "NOTIFY_AUTO_APPROVE",
  "id": "1773676716243",
  "inputs": [
    { "id": "<id>_1", "name": "toList", "type": "string", "value": "user@example.com" },
    { "id": "<id>_2", "name": "ccList", "type": "string" },
    { "id": "<id>_3", "name": "subject", "type": "string", "value": "Subject line" },
    { "id": "<id>_4", "name": "body", "type": "string", "value": "Email body" },
    { "id": "<id>_5", "name": "attachments", "type": "object" }
  ],
  "type": "EMAIL"
}
```
Inputs always in this order: toList, ccList, subject, body, attachments. `ccList`/`body`/`attachments` may omit `value`.

### HUMAN (Human Approval)
```json
{
  "metadata": {
    "channelType": "CHAT",              // CHAT | EMAIL
    "feedbackEnabledFlag": true,
    "maxIterations": 3,
    "name": "AP Manager Review"
  },
  "outcomes": { "success": "<nextNodeId>" },
  "code": "AP_MANAGER_REVIEW",
  "id": "1773682447646",
  "inputs": [
    { "value": {
        "messageTemplate": { "message": "Review the exception details and take action." },
        "maxIterationsExceededTemplate": { "message": "Max iterations reached. Escalating." },
        "requestChangeMessage": "Approve, reject, or request changes."
      },
      "name": "chatChannelInput", "type": "object" }
  ],
  "type": "HUMAN"
}
```
The single input is an object with **no `id` field**. After execution: `$context.$nodes.<CODE>.$actionPerformed` (APPROVE/REJECT/REQUEST_CHANGES), `.$feedbackReceived`, `.$iterationsPerformed`. Set top-level `humanApprovalFlag: true` when present.

### LOOP (container) — confirmed working
`type` must be `"LOOP"` (NOT `"FOR_LOOP"`). Body nodes nest in a sub-pipeline with their own inner START/END.
```json
{
  "metadata": {
    "dataPipeline": {
      "pipelineNodes": [
        { "id": "start_<loopId>", "code": "START_<loopId>", "type": "START",
          "outcomes": { "success": "<firstBodyNodeId>" }, "inputs": [], "metadata": {} },
        { "id": "end_<loopId>", "code": "END_<loopId>", "type": "END",
          "outcomes": {}, "inputs": [], "metadata": {} }
        // ...body nodes; last body node wires success → "end_<loopId>"
      ],
      "rootNode": "start_<loopId>"
    },
    "loopType": "SEQUENTIAL",           // SEQUENTIAL for accumulation (not PARALLEL)
    "name": "Loop Name"
  },
  "outcomes": { "success": "<nodeAfterLoop>" },   // ONLY success — no "loop" outcome
  "code": "MY_LOOP",
  "id": "<loopId>",
  "inputs": [
    { "name": "collection", "type": "string", "value": "{{array expression}}" }  // name MUST be "collection"
  ],
  "type": "LOOP"
}
```
Inside the loop: current item = `{{$context.$nodes.<LOOP_CODE>.$currentItem}}`; an inner node's output = `{{$context.$nodes.<LOOP_CODE>.<INNER_CODE>.$output.result}}`.

### RAG_DOCUMENT_TOOL
```json
{
  "metadata": { "name": "Answer From Docs", "toolCode": "<registered document tool code>" },
  "outcomes": { "success": "<nextNodeId>" },
  "code": "ANSWER_FROM_DOCS",
  "id": "...",
  "inputs": [ { "name": "question", "type": "string", "value": "{{...}}" } ],   // NO id field on the input
  "outputSpecification": "{ ...value + citations schema... }",
  "type": "RAG_DOCUMENT_TOOL"
}
```
Access output: `{{NODE.$output.value}}` (answer text), `{{NODE.$output.citations[0].citedText}}`.

### WHILE_LOOP (26B+)
```json
{
  "metadata": { "name": "Poll Until Done" },
  "outcomes": { "loop": "<firstBodyNodeId>", "success": "<nodeAfterLoop>" },
  "code": "POLL_UNTIL_DONE",
  "id": "...",
  "inputs": [ { "name": "condition", "type": "string", "value": "{{...}} == true" } ],
  "type": "WHILE_LOOP"
}
```
Condition truthy → run body (`loop`); falsy → exit (`success`). The last body node wires back to the WHILE_LOOP node itself.

### WAIT (26B+ — Vision pod may not run the scheduler)
```json
{
  "metadata": {
    "name": "Wait For Reply", "waitTime": 30,      // minutes, max 60
    "loopBackNode": "<nodeCodeToPollBackTo>", "maxIterations": 3,   // default 0 = no loop
    "message": "..."
  },
  "outcomes": {
    "ORA_USER_INPUT_REQUIRED": "<loopBackNodeId>",
    "WAIT_TIME_EXPIRED_AND_MAX_ITERATIONS_REACHED": "<doneNodeId>"
  },
  "code": "WAIT_FOR_REPLY", "id": "...", "inputs": [], "type": "WAIT"
}
```

### RUN_IN_PARALLEL
```json
{
  "metadata": { "name": "Fan Out" },
  "outcomes": { "success": "<convergenceNodeId>" },
  "code": "FAN_OUT",
  "convergenceTargetId": "<convergenceNodeId>",   // MUST equal the success target
  "id": "...", "inputs": [],                        // always []
  "type": "RUN_IN_PARALLEL"
}
```
Each branch's last node wires to the convergence node.

## Input names by node type
- **LLM** → `prompt`
- **SWITCH** → `caseExpression`
- **CONDITION** → `condition`
- **BO_FUNCTION** → parameter names from the BO definition (`q`, `{id}`, etc.)
- **RETURN** → `returnValue`
- **EMAIL** → `toList`, `ccList`, `subject`, `body`, `attachments`
- **HUMAN** → `chatChannelInput` (object, **no `id` field**)
- **RAG_DOCUMENT_TOOL** → `question` (**no `id` field**)
- **LOOP** → `collection`
- **WHILE_LOOP** → `condition`
- **WAIT / RUN_IN_PARALLEL / CODE** → *(none — inputs `[]`)*

> Input `id` field: standard nodes get `<nodeId>_<n>`. **HUMAN and RAG_DOCUMENT_TOOL are the exceptions — their single input has no `id`.**
> `outcomes` is always an object map (`{ "success": "...", ... }`) — never an array of `{id,label,targetId}` objects.
> **`convergenceTargetId` is required on SWITCH, CONDITION, and RETURN** (and RUN_IN_PARALLEL, where it must equal the success target) — usually `"end"`. Omitting it is an import error.

## Outcomes / wiring
- Linear (LLM, BO_FUNCTION, CODE, EMAIL, HUMAN, LOOP): `{ "success": "<nextNodeId>" }`
- SWITCH: `{ "CaseValue1": "<id>", "CaseValue2": "<id>" }`
- CONDITION: `{ "true": "<id>", "false": "<id>" }`
- RETURN / END: `{}`
- Last node before END points its outcome to `"end"`.

## Business Object dependency shape

**Naming conventions:** `ObjectCode` = `ORA_{FAMILY}_{PRODUCT}_{FUNCTION}` (e.g. `ORA_PRC_PURCHASING_LOOKUPPOHEADERID`). Function name = `getall_{resource}` / `get_{resource}` / `create_{resource}` / `update_{resource}` (underscores only — no hyphens). `isToken: true` = a path/query parameter; `isToken: false` = a response field the agent can read (include only confirmed names). Query params seen: `q`, `&limit=500`, `&onlyData=true`.

Full BO definition lives in `dependencies.boFunctionNodes[]`:
```json
{
  "ObjectProperties": {
    "jsonSchemaName": "SupportedBusinessObject.objectProperties",
    "jsonSchemaVersion": 1,
    "tools": [{
      "bodyTemplate": "", "description": "...", "id": 0, "isNew": true,
      "name": "functionName", "operationType": "GET",
      "parameterDefinitions": [
        { "dataType": "string", "description": "...", "id": 12, "isToken": true,  "name": "q" }
        // Only include the query param (isToken:true). Do NOT invent response fields.
      ],
      "resourcePath": "/fscmRestApi/resources/11.13.18.05/purchaseOrders",  // no &fields= (add in UI)
      "resourceType": "ADF_BC_FIXED_QUERY",
      "sampleQueries": [ { "description": "...", "id": 11, "stringValue": "{...}", "query": {} } ],
      "type": "BUS_OBJECT", "useNativeAuthentication": true
    }]
  },
  "ObjectCode": "ORA_PRC_PURCHASING_LOOKUPPOHEADERID",   // UNIQUE — matching code overwrites existing BO
  "Family": "PRC", "Product": "PURCHASING",
  "ObjectSource": "ADF_BC",             // ADF_BC for Fusion; NonFusionOracleSource for external
  "Category": null,
  "RestResourcePath": "/fscmRestApi/resources/11.13.18.05/purchaseOrders",
  "RestResourceIdentifier": "identifier_not_known",
  "RestSupportedOperations": "{\"allowedOperations\": {\"GET\": true, \"POST\": true, \"PATCH\": true, \"DELETE\": true}}",
  "ParentSupptObjectId": null, "MandatoryFlag": false, "SeededFlag": false,
  "ObjectDisplayName": "Lookup PO HeaderID", "Name": "Lookup PO HeaderID",
  "Description": "...", "CreatedBy": "SCM_IMPL", "CreationDate": "2026-03-16T19:13:46.898+00:00"
}
```
> Reality check: import of `boFunctionNodes` is unreliable and **overwrites** an existing BO with a matching code (can break other agents). Prefer creating BOs in the UI. See import rules.

## ID conventions
- Node IDs: 13-digit timestamp-like numbers (`1773670421698`).
- Input IDs: `<nodeId>_<n>` (reusing the parent node's id is fine — tested).
- START is always `"start"`, END always `"end"`.
- `Date.now()` is not available in workflow scripts — if generating IDs programmatically, seed from a passed-in timestamp or use a fixed base + counter.

## Node type catalog (20 types, 5 categories)
- **AI**: LLM, Agent, Workflow, RAG Document Tool
- **Data**: Document Processor, Business Object Function, External REST, Tool, Vector DB Reader, Vector DB Writer
- **Logic**: Code, Set Variables
- **Workflow Control**: Human Approval, If Condition, Loop, While Loop, Switch, Run in Parallel, Wait, Return
- **Communication**: Send Email

JSON shapes documented above: START, END, LLM, CODE, BO_FUNCTION, SWITCH, CONDITION, RETURN, EMAIL, HUMAN, LOOP, RAG_DOCUMENT_TOOL, WHILE_LOOP, WAIT, RUN_IN_PARALLEL.
Still unconfirmed (build in UI, then export to learn the shape): SET_VARIABLES, AGENT, WORKFLOW, DOCUMENT_PROCESSOR, TOOL (incl. Chat attachments reader), VECTOR_DB_READER/WRITER, EXTERNAL_REST.

> **LLM Provider is set at the Agent Team level, not per node** — it's a team-wide config, not a node field.
