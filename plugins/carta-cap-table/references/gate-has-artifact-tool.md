# Gate — is the `Artifact` tool available?

Run this once, before any real work, in every skill that publishes an artifact.

`Artifact` is Claude's tool for publishing a page (claude.ai chat, Claude Desktop, Cowork and
Claude Code); the mode is picked with `action`, which defaults to `"publish"`.

**PASS:** `Artifact` is in this session. Publish with it, and say nothing about having checked.

**Not loaded yet:** a session can list `Artifact` as a deferred tool, named but not callable
until its schema is loaded. If `Artifact` isn't loaded and `ToolSearch` is available, load
it with `ToolSearch` `select:Artifact`, once, and check again. Only then decide it is absent.

**FAIL:** `Artifact` is still absent. Don't stop, and don't ask the user to switch clients:
this session may be running in a client other than Claude, which has its own way to show a page.
When the page holds its data, written into it when the skill builds it, build it exactly as
the skill's steps say, then hand back the finished HTML instead of publishing it, so the client
can persist or render it however it sees fit:

- When the skill's steps wrote the page to a file, give its path and say it is a
  self-contained HTML page to open or save.
- Otherwise include the complete HTML in the answer, in one fenced `html` block.

A page that loads its data from Carta when it opens (through `claude.use("mcp")`) shows nothing
outside Claude's Artifact viewer, so never hand one back. Don't build it: say in one sentence
that this page opens only in Claude with Artifacts turned on, and never say it shows data it
does not hold. A skill whose own steps define a text answer for a missing `Artifact` tool follows
those steps instead.

If the user is in Claude and expected a published page, one line may add that an organization
Owner turns Artifacts on under **Organization settings → Artifacts**.

## Don't narrate this check

Pass silently — no "gate", no "preflight", no announcement. That vocabulary is ours, not the
user's.
