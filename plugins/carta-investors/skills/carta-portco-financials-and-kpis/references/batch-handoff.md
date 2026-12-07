# A batch handoff — one company from carta-portco-batch-router

`carta-portco-batch-router` sorts a drop of files for many portfolio companies, has the user
confirm the whole batch in one table, then invokes this skill once per company:

```
batch org-id=<ORG_PK> environment=<ENVIRONMENT> corporation-id=<company id> email=<yes|no> batch-file=<path to JSON>
```

`environment=` is absent when the router's Step 0 read none.

`batch-file` is a JSON file the router wrote for this company:
`{"files": ["<full path>", ...], "decks": ["<file name>", ...]}`. Read it with `Read`. The
paths come from a file rather than the arguments so a comma or space in a name arrives
unchanged.

The user has already answered, in that one table, every question this run would otherwise
ask. So a batch run is `references/upload.md` with the changes below and nothing else.

| Step in `references/upload.md` | In a batch run |
|---|---|
| Step 1, resume or start new | Skipped: the batch is "Start new extraction". Show no session queue. |
| Step 2a, collect the documents | The paths are the batch file's `files`. Still check each with `test -f`. A file of an unlisted type never reaches this list: the router leaves it out. |
| Step 2c, the company | `ENTITY_ID` is `corporation-id` and `ENTITY_TYPE` is the `type` of that same entry in this run's Gate 0c `portfolio_companies[]`. The router's table was the confirmation; ask nothing. Step 2b's deck question is answered by the batch file's `decks`: a named file is `DECK`, any other possible deck is `FIN` (the router asked about every one). |
| Step 3b, push | Always the manifest fallback (`3b (fallback) — supply grants inline`), never the transcript lookup. An earlier company in the same conversation can have a file of the same name, and the lookup takes the newest grant for that name, which may be the other company's. |
| § When S3 is blocked | Runs as written, for this company's files only; it is the only question a batch run asks the user (Claude's own prompt to allow a copied script's run, in Cowork, is not one of this skill's questions). A file whose path is under `<CWD>/portco-batch/files/` came out of a zip, so the user has no copy of it: hand it over exactly as item 1 of § When S3 is blocked hands over a built PDF (`cp "<path>" ~/mnt/outputs/`), and tell the user to pick it **from the outputs folder**, not from their own computer. The router gives every extracted file a name no other file in the drop has (`Q3-2.pdf`), so neither the copy nor the picker's name-only reply can confuse two files. With no outputs folder, leave such a file out with item 1's "cannot be uploaded from here" line; if that leaves this company nothing to pick, end the run with that line as its reason instead of the `Unknown view` message. Step 5 takes the picker ids, Step 6 prints its one line, and the run ends. |
| Step 4, email | `email=yes` is `email_initiated_user: true`; `email=no` is `false`. `WAIT_FOR_EXTRACTION` is always `false` — the router waits for every company together. |
| Gate 5, preflight | Same six checks. In a batch run the accepted sources are: `ENTITY_ID`/`ENTITY_TYPE` from the Step 2c row above, `email_initiated_user` from `email`, the deck types from `decks`, and the Step 1 decision "Start new extraction". |
| Step 6, done | One line, then end: "Extraction started for `<company name>` (`<n>` documents)." No details block, no reference, no waiting. The router reads the session from the Step 5 response and owns what comes next. |

**The company must still be in this run's `portfolio_companies[]`.** If `corporation-id` is
not there, end the run with one line — "You don't have access to upload financials for
this company in this firm: `<file names>`." — and create nothing. Never swap in another
company.

**A failure ends this company's run, not the batch.** The one exception is a push whose
`failed[]` rows are `cause: "network_blocked"`, which goes to § When S3 is blocked above.
Every other failure — any other `failed[]` row included — is reported in one line in the
words `references/upload.md` uses for it, then the run ends: no retry question, no fresh
grant and re-push after a `403`, no other choice for the user. Do not start the next company
yourself: the router does that.

**`batch` is only for the router.** A user who types `batch` themselves, or a run missing
`org-id`, `corporation-id`, `email` or a readable `batch-file`, gets the ordinary upload
flow from Step 0 with nothing taken as answered.
