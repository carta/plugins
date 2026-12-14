# Carta Cap Table

Claude Code plugin that gives Claude access to Carta cap table data.

## How it works

This plugin provides **skills** that teach Claude how to use the Carta MCP server effectively — querying cap tables, modeling rounds, detecting portfolio alerts, and more. The MCP server itself lives in the [carta-mcp](https://github.com/carta/carta-mcp) repo.

OAuth uses a two-leg redirect flow:
1. Claude opens a browser to the MCP server's `/authorize` endpoint
2. User logs in via Carta's login page
3. Carta redirects back with an auth code, which is exchanged for an access token
4. Claude sends the token as a bearer token on every MCP tool call

## Installation

Install from the marketplace via `/plugin`, or use the install script in [`cap-table-scaffold`](../cap-table-scaffold/scripts/install/).

After installing, restart Claude Code and run `/mcp` to complete OAuth authentication.

### Try it out

- "What Carta cap table data do I have access to?"
- "Show me the ownership breakdown for [company]"
- "Who are the stakeholders in [company]?"
- "What SAFEs are outstanding for [company]?"
- "When does the 409A expire for [company]?"

## Skills

| Skill | Description |
|-------|-------------|
| `carta-cap-table` | Answer rules for every cap table answer, and a single fact or a short answer — ownership, one stakeholder, largest grants, totals; company profile changes, previewed for approval |
| `carta-portfolio-alerts` | Detect red flags and time-sensitive issues |
| `carta-reporting` | Custom cap table reports and files — filtered, sorted tables, Excel and markdown exports |
| `carta-field-definitions` | Explain a column or field within a specific Carta report |
| `carta-valuation-history` | Valuation and FMV history (409A, EMI, CSOP, share price) |
| `carta-stock-comp-expense` | ASC 718 stock comp expense from the reports Carta already ran |
| `carta-hmrc-limits` | UK HMRC EMI/CSOP limit usage — company allowance and per-holder headroom |
| `carta-voting-rights-optimizer` | Legal tool — minimum stockholder coalition to pass a charter amendment or vote |
| `carta-round-history` | Financing round history |
| `carta-register-of-allotments` | UK register of allotments with SH01 filing status |
| `carta-grant-vesting` | Vesting schedule for a specific option grant |
| `carta-vesting` | Read the vesting of a security or holder, and change it with a preview first: schedules, acceleration, performance conditions |
| `carta-witness-signatures` | Status of witness and spousal-consent signature requests on awards |
| `carta-conversion-calculator` | Calculate SAFE/note conversion into equity |
| `carta-client-triggers` | Surface time-based BD triggers across the portfolio |
| `carta-market-benchmarks` | Cap structure patterns as market benchmarks |
| `carta-compensation-benchmarks` | Carta Total Comp market benchmarks (salary, equity, total cash) for a role |
| `carta-compensation-rolematcher` | Classify a job title into the CTC compensation taxonomy |
| `carta-issuance` | Issue certificates, option grants, profits interest units, convertible notes and SAFEs, RSAs, RSUs, SARs, CBUs and warrants; draft and issue them, or resume a draft set of any of these types |
| `carta-manage-securities` | Edit, cancel, partly cancel, reverse the cancellation of, transfer or buy back an issued security, record an option or warrant exercise, change post-termination exercise periods, approve or reject exercise requests, enter an RSA's payment details, enter a 409A done outside Carta or a board-set FMV, and cancel a pending exercise, with a preview first |
| `carta-boardroom` | Board consents and who signed, and board members, with a preview before each change |
| `carta-company-users` | Company users and their access levels: invite, change access or title, remove access, resend the invite |
| `carta-equity-plans` | Equity plans: show plans and drafts, create, approve a draft, increase or decrease the pool, amend, add a sub-pool, change pour-overs and terminate, with a preview first |
| `carta-share-classes` | Share classes: show classes and authorized shares left, create a class, change its settings or authorized shares, and check if it can be deleted, with a preview first |
| `carta-start` | Get started: shows your company, what your role can do and three prompts to try, then sets up Carta Home |
| `carta-captable-home-build` | Build or redeploy the `Carta Home - <company>` live artifact — ownership, fully diluted summary, option pool, stakeholders, drafts, and a skill directory for one company |

## MCP Server

The Carta MCP server source code lives in [carta/carta-mcp](https://github.com/carta/carta-mcp). This plugin only contains the skills and hooks needed to use it from Claude.

## Testing

Run the verdict test suite with `/cap-table-scaffold:test`. Requires the `carta-local` MCP server running and authenticated — run `/mcp` first if needed.

```
/cap-table-scaffold:test                    # all suites in parallel
/cap-table-scaffold:test ai-authorization   # single suite
```

## Data & Privacy

This plugin collects telemetry to improve reliability and performance. Data collected includes session context, model configuration, and plugin activity. See [Carta's Privacy Policy](https://carta.com/legal/privacy/privacy-policy/) for details.

## Contributing

See [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) for the playbook on adding new skills, MCP commands, write actions, and when to move logic to Python.
