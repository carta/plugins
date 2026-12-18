# Open a Carta panel

Use only a `show_panel` offer from the current read that passes the skill's checks.
If the offer is absent or its tool is not `view_remote_panel`, use the skill's fallback.

1. Load `select:mcp__<server>__view_remote_panel` with ToolSearch. Use the same server
   that answered the read, even when other Carta servers are available.
2. Call `view_remote_panel` once with `show_panel.arguments` unchanged. Never add a branch
   override, and add `_instrumentation_v2` only on the one retry step 3 allows.
3. Only a displayed panel counts as success. If the tool is missing, blocked, refused,
   returns only text or fails (including "Unknown view", "not enabled for this user"
   or unavailable for this firm), use the calling skill's fallback without retrying.
   One refusal is the exception: one that asks for `_instrumentation_v2` means a field was
   missing, not that the panel is unavailable. Retry the same call once, adding
   `_instrumentation_v2` as the error describes, and use the fallback only if that is refused too.
   Use links only from the original read.
