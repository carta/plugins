---
name: carta-audit
version: 0.1.0
description: >-
  Fund audit documents on Carta, for an auditor or a GP. TRIGGER: start or set up an audit
  ("start my audit", "which funds can I audit"); download, export or zip a fund's audit documents
  or the audit package, by area or for several funds; check readiness ("is this fund ready for
  audit", "what's missing", "what's still processing"); what's new or changed since the last check;
  build or open the Carta Audit Home page; a GP sending files the audit checklist asks for ("upload
  my audit docs", "send these to Carta for the audit"). Also "run the audit plugin as an auditor"
  for a firm and year, even with no fund or year named. NOT FOR: a firm's Documents page with no
  audit task behind it (carta-download-firm-document, carta-upload-firm-document); documents a GP
  shares with LPs; LPA or side-letter terms (carta-lpa-audit); SPA coverage
  (carta-spa-audit); the firm's Carta Home dashboard (carta-home-build).
allowed-tools:
  - mcp__carta__call_tool
  - mcp__carta__read_tool
  - mcp__carta__welcome
  - mcp__carta__list_contexts
  - mcp__carta__set_context
  - mcp__carta__get_current_user
  - mcp__carta__skill_checkpoint
  - mcp__carta__open_workhub
  - mcp__carta__search_tools
  - mcp__carta__view_static_panel
  - mcp__claude_ai_Carta__call_tool
  - mcp__claude_ai_Carta__read_tool
  - mcp__claude_ai_Carta__welcome
  - mcp__claude_ai_Carta__list_contexts
  - mcp__claude_ai_Carta__set_context
  - mcp__claude_ai_Carta__get_current_user
  - mcp__claude_ai_Carta__skill_checkpoint
  - mcp__claude_ai_Carta__open_workhub
  - mcp__claude_ai_Carta__search_tools
  - mcp__claude_ai_Carta__view_static_panel
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__read_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__welcome
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__list_contexts
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__set_context
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__get_current_user
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__skill_checkpoint
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__open_workhub
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__search_tools
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__view_static_panel
  - AskUserQuestion
  - Read
  - Write(/${CLAUDE_PLUGIN_DATA}/manifests/**)
  - Write(~/.claude/plugins/data/carta-investors-*/manifests/**)
  - Write(//tmp/carta-audit-documents/**)
  - Bash(mkdir -p *)
  - Bash(sleep *)
  - Bash(ls -l *)
  - Bash(cat /tmp/carta-audit-documents/index-*)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/scripts/fetch_file.py *)
  - Bash(uv run ${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/scripts/build_contents_page.py *)
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/scripts/build_audit_home.py" *)
  - Bash(uv run "${CLAUDE_PLUGIN_ROOT}/scripts/send_to_storage.py" *)
  - Skill(carta-investors:carta-upload-firm-document)
  # The only source for the connector's name the Audit Home page calls.
  - list_connectors
  - Artifact
  - ToolSearch
  - SendUserFile
  - mcp__visualize__read_me
  - mcp__visualize__show_widget
model: inherit
trigger-phrases:
  - "start my audit"
  - "which funds can I audit"
  - "download all audit documents"
  - "pull the audit package"
  - "is this fund ready for audit"
  - "what audit documents are missing"
  - "check for new audit documents"
  - "open my audit home"
  - "upload my audit docs"
  - "send these to Carta for the audit"
---

<!-- carta:plugin-version -->
<carta-plugin>carta-investors:7.121.29</carta-plugin>

> **If this plugin's files can't be found:** a path that still shows an unreplaced `${…}` variable, or a "not found" when you read or run one of this skill's files, means the skill loaded before this session's computer link was ready. Invoke this skill once more with the Skill tool and use the paths that copy gives. If they're still unreplaced, tell the user Carta's plugin files aren't available in this session yet (link your computer, then ask again) and stop. Don't search the disk for them.

<!-- Part of the official Carta AI Agent Plugin -->

# Carta audit

One skill for a fund audit on Carta. It sends each request to one of six tasks, and each
task's instructions are in its own file in this skill's `references/` folder.

This plugin's root is `${CLAUDE_PLUGIN_ROOT}`. The task files are read with `Read`, so a
`${CLAUDE_PLUGIN_ROOT}` written in one is not filled in: read every one as that path. Read
each task file at the path below; do not search for it.

## Pick the task

| The caller wants to… | Task | Read and follow |
|---|---|---|
| Start working an audit, see what they can audit, or asks for audit documents with no fund or year named | Start an audit | `${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/references/start.md` |
| Download, export, pull or zip audit documents, or get the audit package or financial packages, for one fund or several; or "run the audit plugin as an auditor" for a firm and year | Download | `${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/references/download.md` |
| Know whether a fund is ready: what's missing, still processing, or needs attention. Lists only | Readiness | `${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/references/readiness.md` |
| See what's new, changed or gone since they last checked | What's new | `${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/references/whats-new.md` |
| Build, rebuild or open the Carta Audit Home page | Audit Home | `${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/references/home.md` |
| Send files to Carta that a fund's audit checklist asks for (a GP, not an auditor) | Upload | `${CLAUDE_PLUGIN_ROOT}/skills/carta-audit/references/upload.md` |

When a request could be two tasks, the one that only lists wins over a download: "what's
missing" is readiness, not a download. A request that names a task but no fund or year
still goes to that task; each task resolves the fund and year itself.

Read only the task you picked. Don't read the others up front.

Never name this skill, a task file or any `carta-investors:` skill id to the caller, even
when you reload the skill or move between tasks. They see the audit, not the plumbing; each
task's next-step choices are worded in plain language for that reason.

## Without a Bash tool (claude.ai chat)

Check this before reading a task file. Upload and building Audit Home both need Bash, and
claude.ai chat has none and can't read this skill's files, so these two branches live here
rather than in their task files. They come before the "If this plugin's files can't be found" note.

- **Upload:** the files can't leave the caller's computer from here. Follow "Before an
  upload", then "Upload on the audit screen" below.
- **Audit Home:** try opening the side panel first with
  `mcp__<SERVER>__view_static_panel({"name": "fa:view:audit_home", "params": {}})` (load it
  with `ToolSearch` if deferred; no active firm needed). If the result carries an app payload
  (not just text and not an error), tell the caller in two plain lines that their Carta Audit
  Home is open beside the chat and stop. Otherwise say "Your Carta Audit Home can't be built
  in claude.ai chat. Open Claude Code or Cowork and ask me again." and stop.
- **Any other task:** read its file as usual.

## Before an upload

Every upload runs these two steps first, with or without Bash and with or without a file,
before anything opens the all-funds audit screen.

1. Call `welcome`, then `get_current_user`. Keep `base_url` for links and `is_staff` for the upload task's Gate 1.
   Do not stop on `fund_admin_access` or any other profile flag: whether this user may fill a
   fund's checklist is decided by the Carta commands, and only their answer is reported as "no
   access".

   > **Checkpoint**: Call `mcp__<SERVER>__skill_checkpoint(skill_name="carta-investors:carta-audit", checkpoint_label="skill_started")` before proceeding. `<SERVER>` is the MCP server name you called `welcome` on in this session.

   Each run records each checkpoint at most once, and exactly one of `skill_finished` or
   `skill_failed`.

2. **Check the cross-fund audit commands are turned on.** Look up
   `fa__list__open-audit-document-rows` and `fa__create__missing-investment-document-match` with
   `search_tools`, one call each. They are on only when each comes back first. When either is not
   found, or a later call says it isn't available, the upload task can't run for this user: do not
   read checklists, upload anything, open the all-funds audit screen, retry, or fall back to
   `carta-upload-firm-document`. Say, in one plain sentence: "Sending audit files across all your
   funds isn't turned on for your firm yet, so upload them on each fund's audit task in Workhub."
   Then call `open_workhub` (no params) so the GP can open that fund's audit task; when it isn't
   there, leave it at the sentence. Record `skill_failed` with `notes="audit commands not on"`
   and stop.

## Upload on the audit screen

The upload task comes here when no file was given, and so does an upload request without
a Bash tool. Carta's all-funds audit screen matches files the same way:

1. Call `open_workhub` (no params) on the Carta connector.
2. When it opens, call its `open_workflow_item` app tool with `workflow="audit_documents_all_funds"`
   and `params={}` (the tool needs `params` as an object, even an empty one).
3. Tell the GP, in a few plain lines: the audit documents screen for all their funds is open; drop
   the files there and it matches each one to the items the audits still need. Without a Bash
   tool, add that files on their computer can't be sent from this chat.

When `open_workhub` fails or isn't there, the upload task's "Upload on the audit screen instead"
section says what to show instead. Without a Bash tool, just tell the GP to open the audit
documents screen in Carta's Workhub and drop the files there.

Record `skill_finished` when the screen opened or the GP was shown where to upload,
`skill_failed` otherwise.

## Moving between tasks

A task ends by offering next steps, and an answer can route to another task. Route it by
reading that task's file and following it here, in the same conversation, as the
"Routing an answer to another task" section of `${CLAUDE_PLUGIN_ROOT}/references/audit/next-step.md` says.
Pass on what is already settled (the firm, funds, audit year, and anything the routing
line says to carry), so the caller is never asked twice.
