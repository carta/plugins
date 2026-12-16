# Open a Carta panel

Use only a `show_panel` offer from the current read that passes the skill's checks.
If the offer is absent or its tool is not `view_remote_panel`, use the skill's fallback.

1. Load `select:mcp__<server>__view_remote_panel` with ToolSearch. Use the same server
   that answered the read, even when other Carta servers are available.
2. Call `view_remote_panel` once with `show_panel.arguments` unchanged. Never add
   `_instrumentation_v2` or a branch override.
3. Only a displayed panel counts as success. If the tool is missing, blocked, refused,
   returns only text or fails (including "Unknown view", "not enabled for this user"
   or unavailable for this firm), use the calling skill's fallback without retrying.
   Use links only from the original read.
