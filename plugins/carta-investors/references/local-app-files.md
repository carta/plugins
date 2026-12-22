# Files saved by the old local Fund Modeling app

Before Fund Modeling moved into Carta, some users ran it as a local app on their own computer. It saved each firm's work only in files on that computer, one folder per firm, and Carta can't see them. A skill that offers to copy that work into Carta finds the firm's folders this way, then reads its own file in each (the skill's reference names it).

## When to run it

Only in Claude Code (the terminal or the desktop app's Code tab), where you can read the user's files, and only once per conversation, right after the skill's Preflight access check succeeds. Anywhere else, skip the step without mentioning it. If the user says no, don't offer again in this conversation.

## Find the firm's folders

1. Glob `~/.cache/fund-modeling/dashboards/*/snapshot.json`. No match: skip the step silently.
2. Read each `snapshot.json` and keep the folders whose `source.firmUuid` equals the firm's uuid from Preflight 1. Other firms' folders are not this conversation's: leave them alone. No folder for this firm: skip silently.

A file that won't read or parse: skip that file, say in one line that one saved file couldn't be read, and carry on with the rest.
