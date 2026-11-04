# Dashboards, Prompts, Variables, Catalog, Agents, Infolets

## 1. Dashboards

**Create:** **New > Dashboard** → Name, Description, **Location**:
- `/My Folders` — private.
- `/Shared Folders/<subfolder>/Dashboards/` — appears in the Dashboards navigation menu.
- Other `/Shared Folders/...` — shared but not in the menu.

Opens the **Dashboard builder** with one blank page.

**Pages:** **Add Dashboard Page** (becomes a tab) → Save. Rename/hide/reorder/permission/delete in bulk via **Tools > Dashboard Properties > Dashboard Pages**.

**Add content:** two left panes — **Dashboard Objects** (structure/controls) and **Catalog** (saved analyses, prompts, BIP reports). Drag into the **Page Layout** area.

**Dashboard Objects:** Column (aligns horizontally) · Section (holds content, lives inside a column) · Text · Folder · Action Link · Embedded Content · **Alert Section** (agent alerts) · Column Selector · View Selector · Image.

**Layout:** content must sit inside a **Section** inside a **Column**. Dropping onto an empty area auto-creates both. Toggle a section's **Horizontal/Vertical Layout**. Cosmetic formatting via section/object **Properties**.

**Dashboard Properties (Tools menu):** Style; hidden named prompts (defaults); Report Links (Analyze, Edit, Refresh, Print, Export...); page management; accounts allowed to save shared customizations. Other Tools entries: Page Settings & PDF Output, Saved Customizations, Publish Page to Dashboard.

## 2. Prompts

### Inline vs Dashboard prompts (pick correctly)
| | **Inline prompt** | **Dashboard prompt** |
|---|---|---|
| Created at | Analysis (Prompts tab) | Dashboard level |
| Stored as catalog object | No | **Yes — reusable** |
| Reusable across analyses | No | Yes (drives many) |
| Display | Initial only; disappears after selection | Interactive, always visible |
| Use when | Local filtering of one non-reused analysis | Shared filter across analyses/pages |

Both support all prompt types. Dashboard-prompt **Scope** (set in its Properties): **Dashboard** (all pages with it) or **Page**.

### Prompt types
- **Column prompt** (most common): New > Column Prompt → pick column → set **Label**, **Description**, **Operator** (is equal to/in, is between, is like), **User Input**, **Options**, **Default selection** (None / All / Specific / SQL Results).
- **Variable prompt**: for values not tied to a column (what-if %). Choose variable type + name; User Input = Choice List/Check Boxes/Radio/List Box (no Slider).
- **Currency prompt**: switch currency in currency columns. Needs admin `userpref_currencies.xml`. Only Label/Description. **Cannot be constrained/cascaded.**
- **Image (image map) prompt**: clickable image regions mapped to column values.

### User Input types
Choice List (search dropdown) · Check Boxes (multi, small sets) · Radio Buttons (single) · List Box (large sets) · Slider (numeric only; **not** for variable prompts) · Text Field (exact match, case-sensitive, no commas).

### Options
- **List Values:** All / Specific / SQL Results.
- **Default selection:** None / All / Specific / SQL Results.
- **Required:** force a value before results return.
- **Constrained / cascading prompts:** use **"Limit values by"** so one prompt's choices filter by another's selection (e.g., City limited by Region); chain to cascade. Variable & currency prompts can't participate.

### The "is prompted" bridge (how prompts drive analyses)
1. In the analysis **Filters** pane, add a filter on the column → set **Operator = is prompted** (no fixed value).
2. A dashboard/inline prompt on the **same subject-area column** supplies the value at runtime to every analysis on the page with an "is prompted" filter on that column.

This is what lets one dashboard prompt drive many analyses. If a prompt "isn't filtering," the cause is almost always a missing/ mismatched "is prompted" filter.

### Hidden prompts & precedence
Hidden prompt: **Tools > Dashboard Properties > Filters and Variables** (dashboard) or per page → **Embed New Hidden Dashboard Prompt**.
Default-value precedence (later overrides earlier): hidden page → hidden dashboard → visible page → visible dashboard → inline/named analysis prompt.

## 3. Variables (five types)

| Type | Defined in / by | Reference syntax | Typical use |
|---|---|---|---|
| **Repository** (static/dynamic) | Semantic model / admin | `VALUEOF("varName")`; views `@{biServer.variables.varName}` | Formula, filter constants |
| **Session** (system/nonsystem) | Semantic model / admin (init at sign-in) | `VALUEOF(NQ_SESSION.USER)`, `VALUEOF(NQ_SESSION."varName")` | Data-security filters, titles |
| **Presentation** | Prompts / content author | `@{varName}{default}`, `@{scope.variables['varName']}` | Title, filter (name only), formula, narrative, cond. format |
| **Request** | Column prompt / content author | column prompt; advanced `SET VARIABLE name='@{pv}{def}';` | Override a session var for one request |
| **Global** | Analyses / admin | `@{global.variables.varName}` | Reusable formula constant |

System session vars include `USER, GROUP, ROLES, DISPLAYNAME, USERGUID, DATA_TZ, DATA_DISPLAY_TZ`.

**Presentation variable rules:**
- Optional default in second braces: `@{var}{default}`.
- Optional format mask: `(@{myNumVar}[#,##0]{1000})`.
- `@` not followed by `{` is a literal `@`.
- Server does **not** auto-quote — wrap strings yourself: `'@{myVar}{def}'`.
- Multi-value: `@{pv}['@']{'1. Breakfast', '2. Coffee'}`.
- Scope precedence when omitted: analyses → dashboard pages → dashboards.
- In a **filter** you give only the variable type+name; in **title/formula/narrative** use the full `@{...}{...}` form.

## 4. The Catalog

Root has **My Folders** and **Shared Folders**.

- **My Folders** — personal. Contains **Temp** and **Draft** subfolders that **auto-purge every 24 hours** — never store content there.
- **Shared Folders**:
  - **Seeded product folders** (`/shared/Financials`, `/shared/Supply Chain Management`, `/shared/Human Capital Management`, `/shared/Common Content`) — Oracle-managed, refreshed by patches, each secured by a duty role. Don't edit directly.
  - **`/Shared Folders/Custom`** — the customer/author area. **Always save custom analyses/reports here** so they survive updates. Don't rename or delete it.

**Create folder:** Catalog > Folders pane > navigate > **New > Folder**. Avoid special chars `~ ! # $ % ^ & * + \` | : " \ < > ? , /`.

**Properties:** select object > Tasks pane > **Properties** (Hidden/System/Read-Only) and **Set ownership**.

**Permissions (ACL):** select object > Tasks pane > **Permissions** > add users/roles, set level, Set Ownership.

**Archive / Unarchive (`.catalog`)** — the standard way to move content between environments:
- **Archive:** select object > **More > Archive** > set **Keep Permissions** / **Keep Timestamps** > save `.catalog`.
- **Unarchive:** select destination > Tasks pane > **Unarchive** > browse to `.catalog`. ⚠️ Same-name folders are **overwritten without warning**.
- In Fusion SaaS there's no OS-level Catalog Manager — archive/unarchive through the Catalog UI; keep `/Shared Folders/Custom` as the archive unit.

**Customize seeded reports:** via BI Publisher's `/xmlpserver` URL > **Customize** copies the report into `/Shared Folders/Custom` and links it (opening the original runs the copy; patches don't overwrite the copy). The **data model is NOT copied** — Customize is for layout. Don't rename a customized report (breaks the mapping).

## 5. Agents (scheduling & delivery) — and Fusion limits

An **Agent** (successor to "BI Delivers") runs a saved analysis on a schedule, optionally tests a condition, and delivers content / raises alerts.

**Start:** Catalog > the saved analysis > **More > Schedule** (most common), or **New > Agent**.

**Editor tabs:** General · Schedule · Condition · Delivery Content · Recipients · Destinations · **Actions** (*reserved for future use in Fusion*).

**Key steps:**
- **Schedule:** Daily/Weekly/Monthly, start/end, Enabled. **Min frequency = 15 minutes.**
- **Condition:** "(Do not use a condition)" = always; or deliver only if the analysis **returns rows**.
- **Delivery Content:** Subject; content; **Format** (Excel/CSV/PDF/HTML); Deliver directly / as attachment / link (link needs a privilege that's **denied by default**).
- **Recipients:** Add users/roles, typed emails, or **Get Recipients from the Analysis Used in the Agent Condition** > **Column Containing Recipients** (e.g. Manager User Name); optionally **Publish Agent for Subscription** (must save in a **subfolder** under /Shared Folders).
- **Destinations:** Home Page & Dashboard alerts; Devices.
- Test with **Run Agent Now**.

**Fusion-specific limitations (state these to users):**
1. Agents **are** supported in Fusion OTBI (common misconception that they aren't).
2. **No event-based/per-row triggering** — fixed schedule only.
3. **25,000-row cap** for Excel/CSV agent delivery.
4. **Max 20 agents** run concurrently; **15-min** minimum frequency.
5. **Actions tab disabled** (reserved).
6. **No enterprise bursting** — agents schedule *analyses*, not bursted documents. For pixel-perfect, high-volume, bursted delivery → **BI Publisher** (see `bi-publisher.md`).

## 6. Infolets & embedding

- **Infolet** = small KPI tile on a Fusion home/infolet page; surfaces an **analysis** (built as a **Performance Tile** view, saved under Shared Folders).
- **Create:** activate a **sandbox** with Page Composer > open an infolet page > **Settings and Actions > Edit Pages** > **Infolet Repository > Create Infolet** > set front/back/expanded views > **Add Content** > pick the performance tile > **Publish the sandbox**.
- **Embed an analysis in a Fusion page:** Sandbox with Page Integration/Structure/Page Composer > **Tools > Page Integration > New page** (insert the analysis URL) > **Tools > Structure** (assign to a Group/menu) > Publish.
- **Application Composer route:** Configuration > Application Composer > Visualization Configuration > **Source Type = OTBI Analysis**.
- **Add analyses to a dashboard:** Browse Catalog > New/open Dashboard > drag analyses from the Catalog pane onto sections > Save.
