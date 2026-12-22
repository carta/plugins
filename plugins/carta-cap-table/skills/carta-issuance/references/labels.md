# Customer-facing labels

The exceptions to [SKILL.md hard rule 8](../SKILL.md#hard-rules)'s humanization rule (`_` → space,
Title Case): the fields where that rule gives the wrong word. For any other field, apply the rule.

| Payload key (snake / camel) | Customer-facing label |
|---|---|
| `issue_date_relationship` | Relationship |
| `stakeholder_kind` | Stakeholder type |
| `stakeholder_id` | *(omit — refer to the person by name)* |
| `legend_id` | Build legend (cert) / Exercise legend (grant) |
| `document_set_id` | Documents |
| `prefix_number` | Certificate number |
| `so_type` | Option type |
| `vesting_template` | Vesting schedule |
| `acceleration_template` | Acceleration terms |
| `grant_expiration_date` | Grant expiration |
| `rule_144_date` | Rule 144 date |
| `needs_board_approval` | Board approval |
| `law_firm_price` | Price per share |
| `prefix` | Share class — **but "Unit class" on a PIU** (the one per-type label here) |
| `prefix_number` (PIU) | Security number |
| `board_approval_date` | Board approval |
| `option_plan` | Equity plan |
| `threshold_value` | Threshold value — or the issuer's own noun, e.g. "Hurdle value" |
| `threshold_value_type` | Threshold value type |
| `corresponding_interest` | Corresponding interest |
| `cash_paid` (PIU) | Consideration price |

Document sets, vesting schedules, option plans, legends, unit classes, draft sets, and
stakeholders are always referred to **by name**, also a PIU's `option_plan`.
