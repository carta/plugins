# Archive skip reasons

`lib/carta_archive.py`'s `collect()` skips a file with one of six `reason` values. A
skill that lists a drop's `skipped[]` to the user turns each into one line, by this
mapping — the same words everywhere, so a user who hits one in two different skills
reads the same explanation:

| `reason` | Say |
|---|---|
| `missing` | "file not found" |
| `unreadable_file` | "couldn't be read or copied — it may be password-protected, damaged or unreadable" |
| `unreadable_archive` | "the zip couldn't be opened" |
| `archive_too_large` | "the zip is too large to open here" |
| `nested_archive` | "a zip inside a zip — unzip it and drop the files" |
| `unsafe_path` | "its folder path points outside the zip" |

A new `reason` `carta_archive.py` can return is added here first, then every skill
that reads this file picks it up without its own edit.
