---
name: carta-crm-deal-flow-analytics
description: >
  Shows the organization's recent deal flow: deals added per month and breakdowns by stage,
  source, region, deal lead and each custom field worth reporting on, with a concentration
  callout. It shows the numbers in the chat where the in-chat view is on for the user; otherwise it
  publishes a live page that reads the numbers from Carta each time it opens, or builds a local
  deal-flow report file when live pages are not on for the user. Use this skill
  when the user says things like "deal flow analytics", "analyze our deal flow", "review deals
  added in the last 12 months", "who introduced most of our deals", "breakdown of deals by
  sector (a custom field)", "where is our deal flow coming from", or "/carta-crm-deal-flow-analytics". Covers the trailing 12 months. Returns counts per
  dimension, not a list of individual deals: use carta-crm-search-deals for that. Do NOT use for the live CRM
  home or a snapshot of the current pipeline: use home for that.
allowed-tools:
  # The only source for a connector's name
  - list_connectors
  # The organization the published title names. Its answer also confirms the connector answers.
  - mcp__carta__get_current_user
  - mcp__claude_ai_Carta__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-crm-deal-flow-analytics/scripts/build_live_page.py" *)
  - Artifact
  - ToolSearch
  # Plugin v2 features read, and the steps in references/v1.md when the feature is off
  - mcp__carta__crm_read_tool
  - mcp__claude_ai_Carta__crm_read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_read_tool
  - mcp__carta__crm_call_tool
  - mcp__claude_ai_Carta__crm_call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_call_tool
  # The in-chat view, which draws the numbers with no build step
  - mcp__carta__crm_view_tool
  - mcp__claude_ai_Carta__crm_view_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_view_tool
  - Read
  - Write(./deal-flow-analytics.html)
version: 2.0.0
model: inherit
---

<!-- carta:plugin-version -->
<carta-plugin>carta-crm:1.23.0</carta-plugin>

# Deal Flow Analytics

Requires the Carta connector.

Shows the deal flow in the chat where the in-chat view is on for the user (see "The in-chat
view"). Otherwise, or when the user asks for a page, publishes the page as
**`Deal Flow Analytics - <Organization>`**, icon **📈**.

**On this file's path, this skill never reads deal data and never copies any.** The in-chat view, or the page when
someone opens it, fetches the analytics from Carta in one call. Do not call `aggregate_deals`, `get_deal_fields` or
`search_deals` here.

## Voice

On this file's path, never mention the template, the script, tool names, files, paths, steps, the
feature check or this skill. Progress lines
speak in the user's words: "Showing your deal flow", "Setting up your page", "Publishing the page".

## Budget

The in-chat view shows after **one** turn with tool calls (Step 0), and the skill ends there. A
live page that already exists opens after **one** turn with tool calls (Step 0). A first publish
takes **two**: Step 0, then Step 3 and Step 4 together in one message. Step 1 and Step 2 apply what
Step 0 read and make no call. When a tool is deferred, add the one turn Step 0 names. Add no other
call. When a step fails in a way this skill does not name, stop and tell the user in plain words what
failed and what to try next. Do not paste raw tool output. Do not retry with a variation.

## When a call fails

| Call | Symptom | Tell the user |
|---|---|---|
| `get_current_user` | No answer, or no organization | Nothing. Leave the organization out and go on. |
| `list_connectors` | No Carta entry | Nothing yet. Step 2 publishes with `Carta` and Step 5 says so. |
| `crm_read_tool` | Refused, or no such tool | Nothing. Follow `references/v1.md`. |
| `crm_view_tool` | Says the tool has no view, the tool is not found, or fails | Nothing. Go on to Step 1. |
| Step 3 command | Exits with an error | The publish sent with it fails too. Say "I could not set up your page." Stop. Do not retry. |
| Step 4 publish | Refused or fails | "I could not publish the page." Stop. Say what to try next. |

## The grant, and why it is this narrow

The page declares `crm_read_tool` and nothing else. **Every viewer of the URL inherits that
grant**, and a non-empty `capabilities` object replaces the stored one on every republish.
`crm_read_tool` cannot write. Do **not** add `crm_call_tool` to the page's `capabilities`: it reaches every write, and a
viewer of a URL must not have that.

## Step 0: Opening turn

In the turn that opens this skill, make these calls in parallel and nothing else:

```
Artifact({action: "list", scope: "mine", limit: 50})
```

- `get_current_user`, for its organization. If it fails or names no organization, leave the
  organization out and carry on.
- `list_connectors`, for Step 2.
- `Read` `${CLAUDE_PLUGIN_ROOT}/references/gate-has-artifact-tool.md` and
  `${CLAUDE_PLUGIN_ROOT}/references/gate-carta-connector-name.md` (the plugin's own
  `references/`, not this skill's). Do not search for them.
- `crm_read_tool({ "name": "crm:get_crm_plugin_features", "arguments": {} })`, for the plugin
  v2 feature. When it answers `pluginV2: true`, follow this file. When it answers
  `pluginV2: false`, the tool does not exist, or the call fails, read
  `${CLAUDE_PLUGIN_ROOT}/skills/carta-crm-deal-flow-analytics/references/v1.md` (this skill's own
  `references/`; do not search for it), follow its steps instead of this file's, and ignore the
  other answers of this turn. This plugin's root is `${CLAUDE_PLUGIN_ROOT}`: wherever
  `references/v1.md` writes `<plugin_root>`, write this path out in full. The tool is read-only, so `crm_read_tool` must accept it; a refusal counts as a failed call.
- `crm_view_tool({ "name": "crm:get_deal_flow_analytics", "arguments": {} })`, for the in-chat
  view, unless the user asked for a page: words like "page", "publish", "share", "link",
  "rebuild", "republish" or "redeploy". Make this call once and never retry it.

When `Artifact`, `get_current_user`, `crm_read_tool` or `crm_view_tool` is deferred, replace each
deferred call with one `ToolSearch` that loads all of them (`select:Artifact`, `get_current_user`,
`crm_read_tool` and `crm_view_tool`). In the next turn, make every call it replaced, in parallel.
That turn counts toward the Budget.

## The in-chat view

The view draws the deal flow in the user's chat from Carta, with no build step and no page. Read
its answer before any other step, unless Step 0 sent you to `references/v1.md`:

- **It returns normally:** the deal flow is in the chat. You never see the view, so a view that did
  not draw looks the same as one that did: never say it rendered. Reply in one line: "Your deal
  flow for the last 12 months is above. If nothing appeared, ask me to publish it as a page."
  Make no other call: no build and no publish. Stop here.
- **It says the tool has no view, the tool is not found, or the call fails:** the view is off for
  this user. Do not mention it. Go on to Step 1.
- **You did not make the call** because the user asked for a page: go on to Step 1.

## Step 1: Find the published page

Look for an artifact titled exactly **`Deal Flow Analytics - <Organization>`** (with no
organization, **`Deal Flow Analytics`**). An artifact for a different organization is not a
match. Keep its `url`.

**It is there, its label is `Live deal flow analytics`, and the user did not ask for a
rebuild:** the page is live, so it is already current. Go to Step 5 with that `url`. Make no
other call: no build and no publish. Do not apply the gates read in Step 0.

A rebuild is asked for with words like "rebuild", "republish", "redeploy" or "update the
template".

**A match with any other label, or a label the list does not show,** is a snapshot from before
the page was live, or cannot be told from one. Go on to Step 2 and redeploy it in place at the
kept `url`.

**No match:** go on to Step 2 and omit `url` on the first publish.

## Step 2: The gates and the connector's name

Apply the artifact gate and the connector gate read in Step 0. Make no call of your own. Take
the name from the Step 0 `list_connectors` answer, and ask the user when several connectors
match. The Step 0 `get_current_user` call is the confirmation call the connector gate asks for:
when it answered, the connector answers.

When there is no Carta connector, or `get_current_user` did not answer, do not stop and do not
ask: use `Carta`, publish the page anyway, and say so in Step 5. The page then tells each viewer
to add the Carta connector, and it works once they do.

## Step 3: Write the page

Send one message: first the line "Anyone you share this page with reads your organization's deal
flow through it.", then this command, then the Step 4 `Artifact` call. `Bash` runs first. The calls
run in order, so the file exists when `Artifact` reads it. Make no turn between them. Run the command on one line,
with the script path exactly as written and every argument quoted. Chain nothing before or after
it. Do not search for the script.

```
uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-crm-deal-flow-analytics/scripts/build_live_page.py" --connector "<connector display name>" --organization "<organization>" --out "<outputs-directory>/deal-flow-analytics-<slug>.html"
```

`<slug>` is the organization lowercased with non-alphanumerics collapsed to `-`, or `analytics`
with no organization. Leave `--organization` out when there is none.

## Step 4: Publish

Part of the same message as Step 3. `url` is the only difference between a first publish and a
redeploy.

```
Artifact({
  file_path: "<outputs-directory>/deal-flow-analytics-<slug>.html",
  url: "<url from Step 1 — omit entirely on a first publish>",
  description: "Your deal flow: deals added per month and breakdowns by stage, source, region, deal lead and custom fields.",
  favicon: "📈",
  label: "Live deal flow analytics",
  capabilities: {
    mcp: {
      servers: [
        {
          server: "<connector display name>",
          tools: ["crm_read_tool"]
        }
      ]
    }
  }
})
```

> **No `title` here.** The tool takes it from the file's `<title>` tag. **Omit `favicon` on a
> redeploy**, so the tab keeps its icon.

## Step 5: Reply

Give the user the URL and say what the page does:

- It reads **live**: opening it, or its Refresh button, shows the current numbers for the
  trailing 12 months.
- It **cannot write** to their CRM.
- When Step 2 found no connector: the page asks each viewer to add the Carta connector.
- To change the page, ask for a rebuild.
