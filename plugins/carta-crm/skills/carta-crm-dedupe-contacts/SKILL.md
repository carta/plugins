---
name: carta-crm-dedupe-contacts
description: >
  Finds duplicate contacts in the Carta CRM and resolves them one group at a time,
  with the user's choice for each group. Use this skill when the user says things like
  "duplicate contacts", "dedupe contacts", "merge contacts", "merge duplicate contacts",
  "contact duplicate health", "how many duplicate contacts do we have", "clean up duplicate contacts",
  or "/carta-crm-dedupe-contacts". It measures duplicate health first, then walks the groups.
  Not for one contact's details: use carta-crm-search-contacts. Not for editing a contact: use carta-crm-update-contact.
allowed-tools:
  - mcp__carta__crm_call_tool
  - mcp__claude_ai_Carta__crm_call_tool
  - mcp__2827383e-1775-4df3-b6ff-04d5392f6d18__crm_call_tool
  - AskUserQuestion
version: 1.0.0
model: inherit
---

<!-- carta:plugin-version -->
<carta-plugin>carta-crm:1.23.0</carta-plugin>

## Overview

Resolve duplicate contacts with the user, one group at a time. The user decides every
action. Never merge, delete or skip a group on your own. Never pick the contact to keep
for the user, and never pick a conflicting value for the user.

The duplicate tools run only when the organization has the contact dedupe feature. If a
call answers that the tool is unknown or not available, say "Duplicate contact cleanup is
not on for your organization." and stop.

## Step 1: Health first

Always start here, also when the user asks only to merge:

```
crm_call_tool({ "name": "crm:get_contact_duplicate_health", "arguments": {} })
```

Show the totals in one short block:

- Contacts: `totalContacts`
- Contacts in a duplicate group: `contactsInAnyGroup` (`shareInAnyGroup` as a percentage, `X.XX%`)
- Groups by match: email `byType.email.groups`, LinkedIn `byType.linkedin.groups`, name `byType.name.groups`

If `contactsInAnyGroup` is 0, say "No duplicate contacts found." and stop.

If the user asked only for health, ask if they want to review the groups now. Stop if they say no.

## Step 2: Load the groups

```
crm_call_tool({ "name": "crm:find_contact_duplicates", "arguments": { "limit": 100 } })
```

Put the groups in one list, in this order: email, then LinkedIn, then name. A contact can
be in more than one group. M is the number of groups in the list. When a type has
`hasMore: true`, load the next page with `offset` before you count M.

## Step 3: Walk the groups one at a time

For each group, start with its position: **Group N of M**, then the match type and the
matched value. Keep the group's `comparison.groupId`: every `resolve_contact_duplicates`
call for the group passes it, and a delete without it is refused.

Show the contacts side by side in one table: name, email, LinkedIn, company. Use the
group's `comparison` fields when the group has them. Do not show contact ids. If the group
has `comparison.recommendedSurvivorId`, say which contact the CRM suggests to keep and why
in one line. It is a suggestion only.

Ask the user with `AskUserQuestion`:

1. Merge: combine the contacts into one
2. Delete: move some contacts to the trash
3. Skip: go to the next group
4. Stop: end the review

Do not mark an option as recommended. Wait for the answer. Never choose for the user.

- **Skip**: go to the next group.
- **Stop**: go to Step 6.
- **Merge**: go to Step 4.
- **Delete**: go to Step 5.

When a contact is gone because of an earlier merge or delete, leave it out of later
groups. Skip a group that has fewer than two contacts left, and say so.

## Step 4: Merge

1. Ask which contact to keep. List every contact of the group by name, email and company.
   The user picks one. That contact is `survivorId`.
2. Get the preview. It changes nothing:

   ```
   crm_call_tool({ "name": "crm:resolve_contact_duplicates", "arguments": {
     "contactIds": ["<every contact id of the group>"],
     "groupId": "<comparison.groupId>",
     "survivorId": "<survivorId>"
   } })
   ```

   If the answer has no `merge` option, say "Merge is not on for your organization." and
   offer Delete or Skip for this group.
3. Show `merge.preview.fields` field by field, in one table: field, value kept, from which
   contact, values not kept. Name contacts by name, not by id.
4. A field conflicts when `moved` holds a value from another contact that is different from
   `keptValue`. For each conflicting field, ask the user which value to keep, with one option
   per value. Do not choose for the user. Record each answer in `fieldChoices` as
   `{ "<field>": "<id of the contact whose value to keep>" }`.
5. If the user changed any value, get the preview again with `fieldChoices` and show the
   changed fields. Each preview has its own `previewToken`. Use the token of the preview the
   user saw last.
6. Ask the user to confirm the merge. Only after a yes:

   ```
   crm_call_tool({ "name": "crm:resolve_contact_duplicates", "arguments": {
     "action": "merge",
     "contactIds": ["<every contact id of the group>"],
     "groupId": "<comparison.groupId>",
     "survivorId": "<survivorId>",
     "fieldChoices": { },
     "previewToken": "<merge.previewToken>",
     "confirm": true
   } })
   ```

7. Say which contact was kept and how many were merged into it. Then go to the next group.

## Step 5: Delete

1. Ask which contacts to move to the trash. At least one contact of the group must stay.
2. Get the preview with those contacts in `deleteIds`. It changes nothing:

   ```
   crm_call_tool({ "name": "crm:resolve_contact_duplicates", "arguments": {
     "contactIds": ["<every contact id of the group>"],
     "groupId": "<comparison.groupId>",
     "deleteIds": ["<contacts to trash>"]
   } })
   ```

3. Show `delete.deleteIds` and `delete.keptIds` by name. Say that the user can restore
   trashed contacts.
4. Ask the user to confirm. Only after a yes:

   ```
   crm_call_tool({ "name": "crm:resolve_contact_duplicates", "arguments": {
     "action": "delete",
     "contactIds": ["<every contact id of the group>"],
     "groupId": "<comparison.groupId>",
     "deleteIds": ["<delete.deleteIds>"],
     "previewToken": "<delete.previewToken>",
     "confirm": true
   } })
   ```

5. Say how many contacts went to the trash. Then go to the next group.

## Errors

- A stale `previewToken`: a contact changed after the preview. Get the preview again, show it
  and ask again. Never retry the write with the old token.
- A delete of every contact in the group is refused. Ask the user to keep at least one.
- Any other error: show the message, and offer to skip the group or stop.

## Step 6: Summary

At the end, or when the user stops, show: groups merged, groups deleted, groups skipped,
groups not reviewed. Then offer next steps:

1. Check duplicate health again
2. Review the skipped groups
3. Done
