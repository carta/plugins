// Depends on core.js (carta-home.app.js): trackHome(), escHtml(), showPane(), writeClipboard(),
// prefersReducedMotion(), riseIn().

// ── Peer gallery: workflows other fund teams run with Carta, and a starter prompt for each ──
// Adds a tab between Home and Skill directory.

// The deck's four groups, each with the tag its ideas show.
const PG_TOPIC_TAG = {
  "Portco valuations and exits": { label: "Portfolio", tone: "portfolio" },
  "ManCo and fund finance": { label: "Fund finance", tone: "finance" },
  "Investor relations": { label: "Investor relations", tone: "reporting" },
  "Portco ownership": { label: "Ownership", tone: "accounting" },
};
const PG_TOPICS = Object.keys(PG_TOPIC_TAG);
const PG_ALL = "All";

// Each idea's `refine` steps follow its starter prompt one at a time, then `further` is offered.
// `refineLabels` names the Refine prompts in From idea to outcome.
// `build` is How it works: each step's words, and the part of the preview it points at.
const PG_IDEAS = [
  {
    id: "val",
    topic: "Portco valuations and exits",
    title: "Automatic valuation updates",
    blurb: "Valuation changes by quarter, largest first, with a short note on each big move.",
    format: "Report",
    cadence: "daily",
    prompt: "Build an artifact of valuation changes by quarter from Carta, sorted from largest markup to largest markdown, with a short note on each major move. Draw the reason for each move from my Slack and email. Start with [Fund III].",
    refine: ["Run it once by hand for [Q3 2026] and show me each note and the source it came from before we expand and schedule this task.", "Only write notes for moves over [$ amount], and append them to any notes already there. Never overwrite."],
    refineLabels: ["Check before scheduling", "Only the big moves"],
    further: "Incorporate the feedback from this session, then run it daily and add notes for any new big moves.",
    build: [["Sorts this quarter's marks, largest move first", "Largest moves"], ["Writes a short note on each big move from Slack and email", "Notes on big moves"], ["Runs daily and adds notes for new moves", "meta"]],
  },
  {
    id: "markrec",
    topic: "Portco valuations and exits",
    title: "Salesforce marks reconciled to Carta",
    blurb: "Prove every Salesforce mark-up landed in Carta at the same price, and every Carta move traces back.",
    format: "Report",
    prompt: "Reconcile this year's completed mark-ups to Carta price movements for all seven funds. Confirm each mark-up shows the same price per share in Carta, and list exceptions with potential reasons. Don't write to either system.",
    refine: ["List every Carta price movement with no Salesforce mark, with a stated reason for each, in an exceptions register.", "Save a run log with the queries and exception counts in my Dropbox folder so an auditor can follow this process."],
    refineLabels: ["Moves with no mark", "Save a run log"],
    further: "Use Carta's valuations tool to transfer any missing updates from Salesforce into Carta. Ask me before changing anything in Carta.",
    build: [["Checks every Salesforce mark-up against Carta, across all funds", "Salesforce to Carta"], ["Lists Carta price moves with no mark, with a reason", "Carta to Salesforce"], ["Keeps a run log an auditor can re-perform", "Run log"]],
  },
  {
    id: "carryal",
    topic: "Portco valuations and exits",
    title: "Carry allocation, refreshed monthly",
    blurb: "Each partner's carry by investment, kept current as new investments land.",
    format: "Dashboard",
    cadence: "monthly",
    prompt: "Using the attached [Excel file] as a template to track each partner's carry by investment. Build me an artifact based on live Carta fund data. Use this [tab in excel file] to pull carry percentages. Ask me any clarifying questions.",
    refine: ["Add a test row to the source file, refresh, and tell me whether it came from Carta only or from the file too.", "Build me a skill that updates the data in this artifact, both from Carta and the source Excel file I linked earlier. Run it here and I'll check the data."],
    refineLabels: ["Test the source", "Make it a skill"],
    further: "Schedule a monthly task to update the source sheet and artifact based on recent investment activity from my email and Slack.",
    build: [["Rebuilds your carry file on live Carta data", "Each partner"], ["Pulls carry percentages from your source file", "Where each number"], ["Refreshes monthly, or by hand when a deal lands", "Refresh log"]],
  },
  {
    id: "exits",
    topic: "Portco valuations and exits",
    title: "Exit scenarios across the whole portfolio",
    blurb: "See the fund IRR impact of several exit values at once, not one company at a time.",
    format: "Excel",
    prompt: "Run exit scenarios at [2x, 3x and 5x] current fair value across the [Fund III] portfolio companies, using the Carta cap tables. Show the impact on fund IRR and GP economics. First check each company's post-money in Carta against our internal fair value and list any that differ.",
    refine: ["List every company where Carta's post-money and our fair value differ, with both numbers.", "Export the results to Excel with live formulas, one tab per scenario."],
    refineLabels: ["Where values differ", "Export to Excel"],
    further: "Incorporate the feedback from this session, then run the same scenarios for [a new deal at term sheet stage].",
    build: [["Checks each company's post-money against your fair value", ".xl-note"], ["Runs 2x, 3x and 5x for every company", ".xl-tabs"], ["Rolls the results up to fund IRR and GP carry", ".xl-tot"]],
  },
  {
    id: "cashd",
    topic: "ManCo and fund finance",
    title: "Daily and monthly cash tracking",
    blurb: "One view of cash across every fund, SPV and the ManCo, with the monthly spreadsheet kept current.",
    format: "Dashboard",
    cadence: "daily",
    prompt: "Build a cash and liquidity dashboard from Carta for [Fund III] and its SPVs: daily balances, month-end reconciliation and exception flags. Then update our monthly cash spreadsheet: roll forward last month's tab, fill it from wire emails and the bank statement, and flag missing items.",
    refine: ["Show every entity where the bank balance and the Carta ledger differ, with the difference.", "Show every wire confirmation you could not match to a line, and every line with no wire."],
    refineLabels: ["Bank vs ledger", "Unmatched wires"],
    further: "Check each ending balance against the bank statement, then run this on Monday mornings and the first of each month.",
    build: [["Shows daily balances from the Carta ledger and bank feeds", "kpis"], ["Ties each bank balance to the ledger at month end", "Bank vs Carta"], ["Rolls the monthly spreadsheet forward and flags gaps", "Monthly cash"]],
  },
  {
    id: "inv",
    topic: "ManCo and fund finance",
    title: "Draft the allocation of an invoice",
    blurb: "Split a vendor invoice across entities using your usual method, ready to approve.",
    format: "Document",
    prompt: "Find the [vendor] invoice in [email or Drive] and draft an allocation across [entities] using our usual method from past Carta allocations. Build a payment draft with the split, and your view on anything unusual.",
    refine: ["Show me the past allocations you used to infer the method.", "Stop if the allocations do not sum to the invoice total, and show the difference."],
    refineLabels: ["Show the method", "Check the total"],
    further: "Incorporate the feedback from this session, then run the same for [other vendors].",
    build: [["Reads the invoice and what it covers", "Fenwick"], ["Splits it across entities by your usual method", "Allocation"], ["Flags anything worth a look before approval", "Worth a look"]],
  },
  {
    id: "review",
    topic: "ManCo and fund finance",
    title: "Quarterly financial review with an audit trail",
    blurb: "Check Carta's financial package against your own files, with sign-offs kept.",
    format: "Report",
    cadence: "quarterly",
    prompt: "Build an artifact, split by entity, that checks Carta's financial package against our valuation and expense files. List every discrepancy and your view on what drove each. Start with [Q3 2026] for [Fund III], referencing our internal data and Carta's final financials for [Q2 2026]",
    refine: ["Add fuzzy matching for names that differ between our files and Carta, first referencing the known-exceptions list skill.", "For each flagged item, identify whether this is a Carta data issue or a mapping issue in our checks."],
    refineLabels: ["Match names that differ", "Carta or our checks"],
    further: "Incorporate the feedback we've worked through in this session, then run the same checks for [Funds I and II].",
    build: [["Compares Carta's package with your own files, entity by entity", "By entity"], ["Pre-fills each discrepancy with a likely cause", "Discrepancies"], ["Keeps sign-off dates and notes as the audit trail", "Audit trail"]],
  },
  {
    id: "soi",
    topic: "ManCo and fund finance",
    title: "Quarterly SOI change review",
    blurb: "What changed in each fund's Schedule of Investments since last quarter, in one workbook.",
    format: "Excel",
    cadence: "quarterly",
    prompt: "Run the quarterly SOI review for [Q3 2026]. Pull this quarter and last quarter from Carta for every fund, match positions by GL asset ID, and flag new investments, exits, and changes in shares, fair value and asset name. Build one Excel workbook in our firm branding with the reconciliation tab first.",
    refine: ["Add a comments column to each reconciliation tab for the team to annotate.", "For every flagged item, show prior and current cost, fair value, the change, and any supporting data from my email."],
    refineLabels: ["Add a comments column", "Show the detail"],
    further: "Save a version of this for each fund to my Box folder under the corresponding fund and quarter.",
    build: [["Pulls this quarter and last from Carta for every fund", ".xl-tabs"], ["Matches positions by GL asset ID and flags each change", ".xl-flag"], ["Sums every change on the reconciliation tab", ".xl-note"]],
  },
  {
    id: "letter",
    topic: "Investor relations",
    title: "A quarterly LP letter from past letters",
    blurb: "A consistent “four things that moved” letter in your firm's tone.",
    format: "Document",
    cadence: "quarterly",
    prompt: "Write the [Q3 2026] LP letter for [Fund II] using the attached Fund 1 and Fund 2 letters as templates. Take performance and rounds from Carta and events from Slack. Ask clarifying questions first.",
    refine: ["List every number in the draft with its source and as-of date.", "Compare this draft with last period's letter. Where do tone or structure differ?"],
    refineLabels: ["Show every source", "Compare with last time"],
    further: "Incorporate the feedback from this session, then run it for [another fund] and tell me what you had to assume.",
    build: [["Learns your voice from past letters", "Letter to our"], ["Pulls this quarter's results from Carta", "kpis"], ["Writes the letter around what moved", "Four things"]],
  },
  {
    id: "lpdash",
    topic: "Investor relations",
    title: "LP dashboard: Carta plus CRM",
    blurb: "Which LP relationships matter most, and when the team last spoke to each.",
    format: "Dashboard",
    prompt: "Build an interactive LP dashboard from Carta commitments (excluding our GP entities) and our CRM's Master LP List. Roll entities up to one relationship per LP, rank by capital and fund count, show days since last contact, and add tabs for Active, Dormant, Advisor and Potential LPs.",
    refine: ["Generate draft check-in emails in my style based on my outreach history to each particular LP.", "Tag each LP by LP type (foundation, angel, FoF, etc) and each fund as flagship or co-invest based on fund name."],
    refineLabels: ["Draft check-ins", "Tag LPs and funds"],
    further: "Add tab for largest prospect LPs for [Fund V], with potential first-time LPs ranked highest for outreach priority.",
    build: [["Rolls Carta commitments up to one CRM relationship per LP", "kpis"], ["Ranks LPs by committed capital and funds backed", "Ranked by"], ["Flags stale contacts so you can reach out from the page", "Stale contact"]],
  },
  {
    id: "agm",
    topic: "Investor relations",
    title: "AGM deck slide library",
    blurb: "Design options for each AGM page, drawn from live fund data, picked page by page.",
    format: "Deck",
    prompt: "Build a presentation working doc, one tab per AGM deck slide for [Fund V]. Pull data directly from Carta as of end of [Q3 2026] using LP-facing metrics only. Use last year's AGM deck as the starting template: keep its layout and branding. Mark anything that needs deal-team input as a placeholder.",
    refine: ["Validate valuation data from Carta against our source of truth valuation spreadsheet.", "Show me 4 different visualization options for top contributors to fund performance."],
    refineLabels: ["Check the valuations", "More design options"],
    further: "Change [page] to a different design option, then export the pages to Google Slides to present.",
    build: [["Starts from last year's AGM deck, one tab per slide", ".agm-tabs"], ["Draws every page live from Carta at quarter end", "Slide 3"], ["Exports to Slides or HTML when you're ready", ".agm-export"]],
  },
  {
    id: "slides",
    topic: "Investor relations",
    title: "Slide ideas from your Carta data",
    blurb: "Six ready-to-present slide options for your firm, a fund or one company.",
    format: "Deck",
    prompt: "Build slide ideas for [our firm, a fund or a company] from Carta as of [Q3 2026], in our brand: use the Carta brand extraction skill to take our colors, fonts and logo from [our website] first. Before you build, ask me who this is for (for example [our LPs, our board or a fundraise]) and what they care about most, and tailor the six options to them. Give me about six slide options, each with a short card saying what it's best for, and a Present button. Never estimate a missing number; mark it \"Not in Carta\".",
    refine: ["Check the math before I pick: totals add up across slides (funds to the firm total, companies to the portfolio total, checks to cost), MOIC equals value over cost, and every gross figure has its net figure beside it.", "Build the same set of slide ideas for [another fund or company]."],
    refineLabels: ["Check the math", "Another one"],
    further: "Incorporate the feedback from this session, then build [the three I picked] into a deck I can present.",
    build: [["Reads the level from what you ask: firm, fund or one company", ".si-levels"], ["Checks the numbers add up before drawing a slide", ".si-check"], ["Lets you pick slides and present them full screen", ".si-present"]],
  },
  {
    id: "lpu",
    topic: "Investor relations",
    title: "A personalized LP update, drafted per LP",
    blurb: "Same company blurbs for all, personal numbers for each LP.",
    format: "Document",
    prompt: "Pull the latest valuation files for [Fund III] and write a short blurb for each company, using round-by-round values. Then build a branded one-page PDF for [two LPs] with their investments, values and rounds. Ask clarifying questions first.",
    refine: ["Check each LP's numbers against Carta before anything is drafted, and list every difference.", "Use only real LPs in the examples. Flag any LP, fund or figure you can't find in our data."],
    refineLabels: ["Check the numbers first", "Real LPs only"],
    further: "Incorporate the feedback from this session, then draft an email per LP with the PDF attached, for [the next 25 LPs].",
    build: [["Drafts a blurb for each company from the latest files", "This quarter"], ["Builds a branded PDF for each LP with their holdings", "Your investments"], ["Checks every figure against Carta before drafting", ".fa-foot"]],
  },
  {
    id: "names",
    topic: "Portco ownership",
    title: "Portco name management",
    blurb: "The right legal or DBA name in every chat, skill and artifact.",
    format: "Document",
    prompt: "Create a markdown file of our portco name mappings: legal name, doing-business-as name, and any renamed funds. Add it to my system prompt. Start with the portcos in [Fund III], and if you come across a new mapping, add to this list over time",
    refine: ["Read my naming file, then list every entity in Carta that has no entry. Don't guess: flag them.", "Add a rule for each audience, like legal names for auditors and DBA names for LPs, with an example."],
    refineLabels: ["Find the gaps", "A rule per audience"],
    further: "Incorporate the feedback from this session, then apply the rules to [another output, like a capital call notice].",
    build: [["Keeps one file of legal and doing-business-as names", ".nm-tag"], ["Sets which name each audience sees", "Audience rules"], ["Lists companies that still need an entry", "Needs an entry"]],
  },
  {
    id: "cap",
    topic: "Portco ownership",
    title: "Cap tables filed every quarter",
    blurb: "Every company's cap table saved to its audit folder, each quarter.",
    format: "Excel",
    cadence: "quarterly",
    prompt: "Build an artifact of every company's cap table from Carta, then package it as a skill that saves each to its matching investment folder in Dropbox. Start with the artifact first. Ask me clarifying questions.",
    refine: ["Run this for [one company] first and show me the file name and folder before you run the whole portfolio.", "Flag every company not on Carta and list them at the end, so we update those by hand."],
    refineLabels: ["Test on one company", "Flag what's missing"],
    further: "Incorporate the feedback from this session, then make it a routine that acts only in quarter-end months, every Jan 1, Apr 1, Jul 1 and Oct 1.",
    build: [["Exports each company's cap table from Carta", ".xl-c6"], ["Files it in the company's folder as a new version", ".cap-path"], ["Flags companies that need a manual update", ".xl-note"]],
  },
];
// Sample "Try this workflow" counts by idea id, [this week, last week], until the gallery reads its own WorkflowCopied events.
const PG_SAMPLE_TRIES = {
  val: [18, 9],
  exits: [5, 5],
  cashd: [14, 6],
  inv: [4, 1],
  names: [3, 2],
  lpu: [9, 4],
  lpdash: [7, 5],
  markrec: [6, 5],
};
// Trending: tried at least MIN_TRIES times this week and GROWTH times as often as last week,
// fastest growth first, up to MAX. With none trending, the FALLBACK most tried this week.
const PG_TRENDING = Object.freeze({ MIN_TRIES: 3, GROWTH: 1.5, MAX: 5, FALLBACK: 3 });

// Sample outputs by idea id: an HTML string drawn in the idea's preview area, a 960px page
// scaled to fit. An idea without one shows a placeholder.

function pgPage(html, kind) {
  return `<div class="fa${kind ? ` ${kind}` : ""}">${html}</div>`;
}

function pgHead(title, crumb, meta) {
  return `<div class="fa-top"><span class="fa-logo">GB</span><b>Great Basin Ventures</b><span class="fa-crumb">${crumb}</span><span class="fa-meta">${meta}</span></div><h1 class="fa-h1">${title}</h1>`;
}

// Tiles of [label, figure, tone, note].
function pgKpis(tiles) {
  return `<div class="fa-kpis">${tiles.map(k => `<div><span>${k[0]}</span><b class="${k[2] || ""}">${k[1]}</b><em>${k[3] || ""}</em></div>`).join("")}</div>`;
}

function pgTable(cols, rows) {
  return `<table class="fa-t"><thead><tr>${cols.map(c => `<th>${c}</th>`).join("")}</tr></thead><tbody>${rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}

// A strip of tabs, the one at index `on` selected.
function pgTabs(labels, on, cls = "") {
  return `<div class="fa-tabs${cls ? ` ${cls}` : ""}">${labels.map((t, i) => `<span${i === on ? ' class="on"' : ""}>${t}</span>`).join("")}</div>`;
}

function pgStatus(text, tone) {
  return `<span class="fs ${tone}">${text}</span>`;
}

const PG_PREVIEWS = {
  // Draft the allocation of an invoice
  inv: pgPage(`<div class="pdf-bar"><span>Payment-draft_Fenwick-2231.pdf</span><span>Page 1 of 1 · Draft for approval</span></div><div class="pdf-page">
<div class="fa-top"><span class="fa-logo">GB</span><b>Great Basin Ventures</b><span class="fa-meta">November 4, 2026</span></div>
<p class="fa-k">Payment draft · Fenwick &amp; West invoice 2231</p><h1 class="fa-h1">Fenwick &amp; West, invoice 2231</h1>
<p>Legal fees for Q3 2026, split across entities the way past Fenwick invoices were allocated: by each entity's share of committed capital.</p>
${pgKpis([["Invoice total","$48,200","","Due Nov 15"],["Entities","4","","Funds II–IV and ManCo"],["Split check","Adds up","pos","$0 difference"]])}
<h2 class="fa-h2">Allocation</h2>${pgTable(["Entity","Basis","Share","Amount"],[["Fund II","Committed capital","22%","$10,604"],["Fund III","Committed capital","41%","$19,762"],["Fund IV","Committed capital","29%","$13,978"],["Management company","Fixed share","8%","$3,856"],["<b>Total</b>","","<b>100%</b>","<b>$48,200</b>"]])}
<h2 class="fa-h2">Worth a look</h2><p>Fund IV's share is up 4 points from the last Fenwick invoice because of its new close in September.</p>
<h2 class="fa-h2">Approval</h2>${pgTable(["Step","Who","Status"],[["Review split","Controller","Waiting"],["Approve payment","CFO","Waiting"]])}</div>`, "pdf"),
  // Automatic valuation updates
  val: pgPage(`${pgHead("Valuation changes, Q3 2026","Fund III · Valuations","As of Sep 30, 2026 · Refreshed daily")}
<p class="fa-lede">Every mark that moved this quarter, largest markup to largest markdown, with a short note on why.</p>
${pgKpis([["Net change","+$18.4M","pos","vs Q2 2026"],["Marks moved","14","","of 31 companies"],["Markups","6","pos","+$31.2M"],["Markdowns","4","neg","−$12.8M"],["Notes drafted","9","","5 need review"]])}
<h2 class="fa-h2">Largest moves</h2><div class="fa-div">${[["Northwind Labs",42],["Lumen Health",18],["Harbor Bio",14],["Cobalt Robotics",9],["Pine & Oar",6],["Fieldnote",4],["Atlas Freight",-12],["Meridian Pay",-15],["Tessellate",-22],["Quill AI",-35]].map(([n,v])=>`<div class="dv"><span>${n}</span><div class="dv-l">${v<0?`<i class="neg" style="width:${-v*2.4}%"></i>`:""}</div><div class="dv-r">${v>0?`<i style="width:${v*2.4}%"></i>`:""}</div><b class="${v>0?"pos":"neg"}">${v>0?"+":""}${v}%</b></div>`).join("")}</div>
<h2 class="fa-h2">Notes on big moves</h2>${pgTable(["Company","Change","Why it moved","Source"],[["Northwind Labs",`<b class="pos">+42%</b>`,"Series C led by a new investor at 1.8x the last round price.","Board deck · Sep 12"],["Lumen Health",`<b class="pos">+18%</b>`,"Revenue 22% ahead of plan for two quarters running.","CFO email · Sep 4"],["Quill AI",`<b class="neg">−35%</b>`,"Missed the raise; runway now under 9 months.","Slack #portfolio · Sep 21"],["Tessellate",`<b class="neg">−22%</b>`,"Comparable public multiples fell 30% since June.","Valuation memo · Sep 28"]])}`),
  // A personalized LP update, drafted per LP
  lpu: pgPage(`<div class="pdf-bar"><span>Q3-2026-update_Harbor-Family-Office.pdf</span><span>Page 1 of 1 · Draft 1 of 2 LPs</span></div><div class="pdf-page lpu">
<div class="lpu-band"><span class="fa-logo">GB</span><b>GREAT BASIN VENTURES</b><span>Quarterly LP update</span></div>
<div class="lpu-cover"><p class="fa-k">Q3 2026 · Prepared for</p><h1 class="fa-h1">Harbor Family Office</h1><p class="sub">Fund III and co-investments · Values as of Sep 30, 2026</p></div>
<div class="lpu-body">${pgKpis([["Committed","$5.0M","","Fund III"],["Paid in","$3.8M","","76% of commitment"],["Current value","$6.9M","","All holdings"],["TVPI","1.8x","","Net"]])}
<h2 class="fa-h2">Your investments</h2>${pgTable(["Holding","Paid in","Value","Rounds this year"],[["Fund III","$3.0M","$5.4M","—"],["SPV 7 · Northwind Labs","$0.5M","$1.1M","Series C, Sep 2026 · 1.8x prior price"],["SPV 3 · Lumen Health","$0.3M","$0.4M","Series B, Jun 2026"],["<b>Total</b>","<b>$3.8M</b>","<b>$6.9M</b>",""]])}
<h2 class="fa-h2">This quarter</h2><div class="fa-blurbs"><p><b>Northwind Labs</b> closed a Series C at 1.8x the last price, led by a new investor.</p><p><b>Lumen Health</b> is 22% ahead of its revenue plan for the second quarter running.</p></div>
<p class="fa-foot"> Every figure checked against Carta on Oct 14, 2026.</p></div>
<div class="lpu-chrome"><span>Confidential · Prepared for Harbor Family Office</span><span>greatbasin.vc · Page 1 of 1</span></div></div>`, "pdf"),
  // Exit scenarios across the whole portfolio
  exits: pgPage(`<div class="pdf-bar"><span>Fund-III_exit-scenarios.xlsx</span><span>Tab: Summary · Built Oct 31, 2026</span></div><div class="xl">
<div class="gbv-band"><span class="fa-logo">GB</span><b>Great Basin Ventures · Fund III exit scenarios</b><span>6 companies · cap tables as of Oct 31, 2026</span></div>
<div class="xl-r xl-hd"><span></span><span>A · Check</span><span>B · Company</span><span>C · To fund today</span><span>D · At 2x</span><span>E · At 3x</span><span>F · At 5x</span></div>
${[["Matches","Northwind Labs","$79.4M","$158.7M","$238.1M","$396.8M"],["Differs","Lumen Health","$42.6M","$85.2M","$127.8M","$213.0M"],["Matches","Harbor Bio","$31.5M","$63.0M","$94.5M","$157.5M"],["Differs","Cobalt Robotics","$24.0M","$48.0M","$72.0M","$120.0M"],["Matches","Pine & Oar","$12.6M","$25.2M","$37.8M","$63.0M"],["Differs","Quill AI","$5.9M","$11.8M","$17.7M","$29.5M"]].map((r,i)=>`<div class="xl-r${r[0]==="Differs"?" xl-flag":""}"><span>${i+2}</span>${r.map(c=>`<span>${c}</span>`).join("")}</div>`).join("")}
<div class="xl-r xl-tot"><span>8</span><span></span><span>Fund III total</span><span>$196.0M</span><span>$392.0M</span><span>$588.0M</span><span>$980.0M</span></div>
<div class="xl-r xl-tot"><span>9</span><span></span><span>Net fund IRR</span><span>18.2%</span><span>27.4%</span><span>33.9%</span><span>42.6%</span></div>
<div class="xl-r xl-tot"><span>10</span><span></span><span>GP carry</span><span>$0</span><span>$24.4M</span><span>$63.6M</span><span>$142.0M</span></div>
<div class="xl-note"><b>Post-money check</b>${pgTable(["Company","Carta post-money","Your fair value","Gap"],[["Lumen Health","$310M","$290M","$20M"],["Cobalt Robotics","$180M","$165M","$15M"],["Quill AI","$58M","$41M","$17M"]])}</div>
<div class="xl-tabs"><span class="on">Summary</span><span>2x</span><span>3x</span><span>5x</span><span>Post-money check</span></div></div>`, "pdf"),
  // A quarterly LP letter from past letters
  letter: pgPage(`<div class="pdf-bar"><span>Fund-II_Q3-2026_LP-letter.pdf</span><span>Page 1 of 2 · Draft</span></div><div class="pdf-page">
<div class="fa-top"><span class="fa-logo">GB</span><b>Great Basin Ventures</b><span class="fa-meta">October 20, 2026</span></div>
<p class="fa-k">Fund II · Q3 2026</p><h1 class="fa-h1">Letter to our limited partners</h1>
<p>Dear partners,</p><p>Fund II had a steady quarter. Net value rose 6% to $212M, and two companies raised new rounds. Here are the four things that moved.</p>
${pgKpis([["Net IRR","21.4%","pos","+1.2 pts"],["TVPI","2.1x","","Net"],["DPI","0.6x","","+0.1x"],["Value","$212M","","+$12M"]])}
<h2 class="fa-h2">Four things that moved</h2><div class="fa-blurbs"><p><b>1. Atlas Freight paid its escrow.</b> The final $1.25M from last year's sale arrived in October, bringing DPI to 0.6x.</p><p><b>2. Pine & Oar raised a Series B</b> at 1.4x our last mark, led by an existing investor.</p><p><b>3. Quill AI is reworking its plan.</b> We marked it down 35% and are helping the team extend runway.</p><p><b>4. Two new board seats.</b> Our team joined the boards of Pine & Oar and Harbor Bio.</p></div>
<p>As always, we are glad to talk through any of this. Thank you for your continued support.</p><p>The Great Basin Ventures team</p></div>`, "pdf"),
  // Cap tables filed every quarter
  cap: pgPage(`<div class="pdf-bar cap-path"><span>Dropbox / Investments / Northwind Labs / Cap tables / Northwind-Labs_cap-table_2026-10-01.xlsx</span><span>v8 · Saved Oct 1, 2026</span></div><div class="xl">
<div class="xl-r xl-c6 xl-hd"><span></span><span>A · Holder</span><span>B · Class</span><span>C · Shares</span><span>D · Fully diluted</span><span>E · Price paid</span><span>F · Invested</span></div>
${[["Founders (3)","Common","9,000,000","36.0%","—","—"],["Great Basin Fund III","Series A","2,400,000","9.6%","$2.50","$6,000,000"],["Great Basin Fund III","Series B","500,000","2.0%","$8.00","$4,000,000"],["Great Basin Fund III","Series C","200,000","0.8%","$40.00","$8,000,000"],["Other Series A investors","Series A","3,600,000","14.4%","$2.50","$9,000,000"],["Other Series B investors","Series B","2,500,000","10.0%","$8.00","$20,000,000"],["Other Series C investors","Series C","1,800,000","7.2%","$40.00","$72,000,000"],["Option pool, granted","Options","3,000,000","12.0%","—","—"],["Option pool, available","Options","2,000,000","8.0%","—","—"]].map((r,i)=>`<div class="xl-r xl-c6"><span>${i+2}</span>${r.map(c=>`<span>${c}</span>`).join("")}</div>`).join("")}
<div class="xl-r xl-c6 xl-tot"><span>11</span><span>Total</span><span></span><span>25,000,000</span><span>100%</span><span></span><span>$119,000,000</span></div>
<div class="xl-note"><b>Filing log, Oct 1, 2026 run</b>${pgTable(["Company","Folder","Version","Status"],[["Northwind Labs","/Investments/Northwind Labs","v8",pgStatus("Saved","ok")],["Lumen Health","/Investments/Lumen Health","v7",pgStatus("Saved","ok")],["Harbor Bio","/Investments/Harbor Bio","v5",pgStatus("Saved","ok")],["Cobalt Robotics","/Investments/Cobalt Robotics","v6",pgStatus("Saved","ok")],["Quill AI","No matching folder","—",pgStatus("Needs a folder","bad")]])}</div>
<div class="xl-tabs"><span class="on">Cap table</span><span>By class</span><span>Source</span></div></div>`, "pdf"),
  // Quarterly financial review with an audit trail
  review: pgPage(`${pgHead("Q3 2026 financial review","Fund III · Financial reporting","Carta package dated Oct 18, 2026")}
<p class="fa-lede">Carta's Q3 financial package checked against our valuation and expense files, starting from Carta's final Q2 financials.</p>
${pgKpis([["Lines checked","412","","3 entities"],["Matched","405","pos"],["Discrepancies","7","neg","$1.14M total"],["Signed off","1 of 3","","entities"]])}
<h2 class="fa-h2">By entity</h2>${pgTable(["Entity","Lines","Discrepancies","Net difference","Sign-off"],[["Fund III","288","4","$1,090,000",pgStatus("Waiting","warn")],["SPV 7 (Northwind)","74","2","$48,000",pgStatus("Waiting","warn")],["SPV 3 (Lumen)","50","1","$2,000",pgStatus("Signed, Oct 24","ok")]])}
<h2 class="fa-h2">Discrepancies</h2>${pgTable(["Entity","Line","Carta","Our file","Difference","Likely driver"],[["Fund III","Investment value, Lumen Health","$42.0M","$41.0M","$1,000,000","Our file uses the June mark; Carta has the Sep update"],["Fund III","Legal expense","$69,200","$21,000","$48,200","Fenwick 2198 booked in Q3 in Carta, Q4 in ours"],["Fund III","Audit fees","$72,000","$36,000","$36,000","Interim audit accrued twice, needs a fix"],["Fund III","Bank fees","$7,150","$1,350","$5,800","Guess: wire fees coded to bank fees"],["SPV 7","Investment value","$4.60M","$4.56M","$40,000","Rounding of share count"],["SPV 7","Organization costs","$12,000","$4,000","$8,000","Q2 amortization rolled forward"],["SPV 3","Bank fees","$2,300","$300","$2,000","One wire fee"]])}
<h2 class="fa-h2">Audit trail</h2>${pgTable(["When","Who","What"],[["Oct 24, 2:10 pm","Controller","Signed off SPV 3"],["Oct 23, 4:45 pm","Fund accountant","Marked audit fees for correction"],["Oct 22, 9:00 am","Carta","Ran the check, 7 discrepancies"]])}`),
  // Salesforce marks reconciled to Carta
  markrec: pgPage(`${pgHead("Mark-ups reconciled, Salesforce to Carta","All funds · Valuations","Year to date · Run Nov 20, 2026 · Read-only")}
<p class="fa-lede">Every mark-up completed in Salesforce this year, checked against Carta's price per share in both directions. Nothing was written to either system.</p>
${pgKpis([["Mark-ups in Salesforce","46","","7 funds, year to date"],["Matched in Carta","41","pos","Same price per share"],["Price differs","2","neg"],["Missing in Carta","3","neg"],["Carta moves, no mark","2","neg"]])}
<h2 class="fa-h2">Salesforce to Carta</h2>${pgTable(["Company","Fund","Salesforce mark","Carta price","Status","Potential reason"],[["Pine & Oar","Fund IV","$3.40","$2.43 (Q2)",pgStatus("Missing in Carta","bad"),"Marked Sep 30; no valuation update entered yet"],["Fieldnote","Fund II","$1.85","$1.60 (Q2)",pgStatus("Missing in Carta","bad"),"Mark-up approved Oct 14, after the Q3 close"],["Harbor Bio","Fund III","$11.25","$9.00 (Q2)",pgStatus("Missing in Carta","bad"),"Follow-on priced in Salesforce, round not closed in Carta"],["Lumen Health","Fund III","$9.60","$9.20",pgStatus("Price differs","warn"),"Salesforce uses the pre-split price"],["Cobalt Robotics","Fund IV","$6.10","$6.00",pgStatus("Price differs","warn"),"Rounded in Salesforce; Carta has 4 decimals"]])}
<h2 class="fa-h2">Carta to Salesforce</h2>${pgTable(["Company","Fund","Carta move","Date","Stated reason"],[["Atlas Freight","Fund II","$4.10 → $3.60","Aug 2, 2026","Markdown entered in Carta only; Salesforce tracks mark-ups"],["Quill AI","Fund III","$2.00 → $1.30","Sep 30, 2026","Markdown after missed raise; no Salesforce record by design"]])}
<h2 class="fa-h2">Run log</h2>${pgTable(["Step","Source","Rows","Result"],[["Pull completed mark-ups","Salesforce report: Valuation marks YTD","46","Read-only"],["Pull price movements","Carta valuations, 7 funds","45","Read-only"],["Match by company and date","Within 5 business days","41 matched","5 exceptions, 2 unmatched moves"]])}
<p class="fa-foot">Run log and exceptions register saved for review. No changes made in Salesforce, Carta or the data warehouse.</p>`),
  // Carry allocation, refreshed monthly
  carryal: pgPage(`${pgHead("Carry by partner and investment","Fund III · Carry","Carta data live · carry-percentages.xlsx · Refreshed Nov 1, 2026")}
<p class="fa-lede">Each partner's share of carry on every Fund III investment, on live Carta values and the carry percentages in your file.</p>
${pgKpis([["Unrealized gain","$95.0M","","5 investments"],["Carry pool","$21.6M","","20% of positive gains"],["Partners","4","","From the Partners tab"],["New this month","1","","Harbor Bio follow-on, Oct 22"]])}
<h2 class="fa-h2">Each partner's carry by investment</h2>${pgTable(["Investment","Unrealized gain","Carry at 20%","Partner A · 35%","Partner B · 30%","Partner C · 20%","Partner D · 15%"],[["Northwind Labs","$61.4M","$12.28M","$4.30M","$3.68M","$2.46M","$1.84M"],["Lumen Health","$24.0M","$4.80M","$1.68M","$1.44M","$0.96M","$0.72M"],[`Harbor Bio ${pgStatus("New","ok")}`,"$16.5M","$3.30M","$1.16M","$0.99M","$0.66M","$0.50M"],["Cobalt Robotics","$6.0M","$1.20M","$0.42M","$0.36M","$0.24M","$0.18M"],["Quill AI",`<span class="neg">−$12.9M</span>`,"$0","$0","$0","$0","$0"],[`<b>Total</b>`,`<b>$95.0M</b>`,`<b>$21.58M</b>`,`<b>$7.56M</b>`,`<b>$6.47M</b>`,`<b>$4.32M</b>`,`<b>$3.24M</b>`]])}
<h2 class="fa-h2">Where each number came from</h2>${pgTable(["Field","Source","As of"],[["Cost and fair value","Carta fund data, live","Oct 31, 2026"],["Carry percentages","carry-percentages.xlsx, Partners tab","Edited Oct 2, 2026"],["Harbor Bio follow-on","Carta, investment recorded Oct 22","Oct 22, 2026"]])}
<h2 class="fa-h2">Refresh log</h2>${pgTable(["When","How","What changed"],[["Nov 1, 6:00 am","Monthly run",pgStatus("No new investments","ok")],["Oct 23, 10:15 am","By hand","Added Harbor Bio follow-on, $4.5M"],["Oct 1, 6:00 am","Monthly run","Updated fair values for 3 companies"]])}`),
  // Daily and monthly cash tracking
  cashd: pgPage(`${pgHead("Cash and liquidity","Fund III and SPVs · Treasury","Bank feeds as of 8:00 am, Nov 3, 2026")}
<p class="fa-lede">Daily cash across Fund III and its SPVs, tied to the Carta ledger, and the monthly cash spreadsheet rolled forward to October.</p>
${pgKpis([["Cash today","$51.8M","","4 entities"],["Change, 7 days","−$1.6M","neg","Fees and one wire"],["Calls due, 30 days","$6.0M","","Fund III call 7"],["Exceptions","3","neg","2 bank ≠ ledger, 1 missing wire"]])}
<h2 class="fa-h2">Cash, last 60 days and next 90</h2><svg class="fa-line" viewBox="0 0 600 120" preserveAspectRatio="none"><polyline fill="none" stroke="var(--carta-series-blue,#1E3CAF)" stroke-width="2" points="0,70 40,66 80,72 120,60 160,64 200,52 240,58"/><polyline fill="none" stroke="var(--carta-series-lilac,#7F8CDB)" stroke-width="2" stroke-dasharray="5 4" points="240,58 300,40 360,46 420,30 480,36 540,24 600,28"/><line x1="240" y1="0" x2="240" y2="120" stroke="#A7AAAA"/><text x="246" y="12" font-size="10" fill="#656B6B">Today</text><text x="418" y="22" font-size="10" fill="#656B6B">Call due</text></svg>
<h2 class="fa-h2">Bank vs Carta ledger</h2>${pgTable(["Entity","Bank","Ledger","Difference","Status"],[["Fund III","$43.6M","$43.6M","$0",pgStatus("Reconciled","ok")],["SPV 7 (Northwind)","$4.6M","$4.1M","$500,000",pgStatus("Exception","bad")],["SPV 9 (Harbor Bio)","$2.4M","$2.4M","$0",pgStatus("Reconciled","ok")],["SPV 3 (Lumen)","$1.20M","$1.18M","$20,000",pgStatus("Exception","bad")]])}
<h2 class="fa-h2">Monthly cash spreadsheet, Oct 2026 tab</h2><div style="border:1px solid #DEDFDF"><div class="pdf-bar"><span>Fund-III_cash-activity_2026.xlsx</span><span>Tab: Oct 2026 · Stays in Excel</span></div><div class="xl">
<div class="xl-r xl-hd"><span></span><span>A · Date</span><span>B · Description</span><span>C · Source</span><span>D · In</span><span>E · Out</span><span>F · Balance</span></div>
${[["Oct 1","Opening balance (Sep 30 close)","Sep tab","","","$41,200,000"],["Oct 3","Capital call 6 received, 18 LPs","Wire emails","$6,750,000","","$47,950,000"],["Oct 8","Investment, Cobalt Robotics Series B ext.","Wire email","","$4,000,000","$43,950,000"],["Oct 12","Management fee, Q4","Bank statement","","$1,500,000","$42,450,000"],["Oct 15","Legal, Fenwick invoice 2198","Bank statement","","$48,200","$42,401,800"],["Oct 21","Distribution in, Atlas Freight escrow","Wire email","$1,250,000","","$43,651,800"],["Oct 24","Audit fees, Q3 interim","Bank statement","","$36,000","$43,615,800"],["Oct 28","Bank fees","Bank statement","","$1,150","$43,614,650"],["Oct 30","Capital call 6, late LP","Not found","","","—"]].map((r,i)=>`<div class="xl-r${i===8?" xl-flag":""}"><span>${i+2}</span>${r.map(c=>`<span>${c}</span>`).join("")}</div>`).join("")}
<div class="xl-r xl-tot"><span>11</span><span></span><span>Closing balance per statement</span><span></span><span>$8,000,000</span><span>$5,585,350</span><span>$43,614,650</span></div>
<div class="xl-note"><b>Flagged for follow-up</b><ul class="md-ul"><li>${pgStatus("Missing","bad")} Capital call 6: one LP ($250,000) has no wire email and nothing on the statement.</li><li>${pgStatus("Check","warn")} SPV 7 holds $500,000 more at the bank than in the ledger: an unbooked wire on Oct 29.</li></ul></div>
<div class="xl-tabs"><span>Aug 2026</span><span>Sep 2026</span><span class="on">Oct 2026</span><span>Summary</span></div></div></div>`),
  // Quarterly SOI change review
  soi: pgPage(`<div class="pdf-bar"><span>Great-Basin_SOI-review_Q3-2026.xlsx</span><span>Tab: Reconciliation · Built Oct 21, 2026</span></div><div class="xl">
<div class="gbv-band"><span class="fa-logo">GB</span><b>Great Basin Ventures · SOI review, Q3 2026 vs Q2 2026</b><span>7 funds · 58 positions</span></div>
<div class="xl-r xl-hd"><span></span><span>A · GL ID</span><span>B · Asset</span><span>C · Fund</span><span>D · Q2 fair value</span><span>E · Q3 fair value</span><span>F · Flag</span></div>
${[["GL-3104","Northwind Labs, Series C","Fund III","—","$8,000,000","New investment"],["GL-3011","Lumen Health, Series B","Fund III","$40,800,000","$42,000,000","Fair value +2.9%"],["GL-2207","Atlas Freight, common","Fund II","$1,250,000","—","Exited"],["GL-4120","Cobalt Robotics, Series B","Fund IV","$18,000,000","$22,000,000","Shares +500,000"],["GL-3058","Quill AI, Series A","Fund III","$10,000,000","$6,500,000","Fair value −35%"],["GL-4133","Pine & Oar, Series A","Fund IV","$9,600,000","$13,400,000","Fair value +40%"],["GL-2219","Fieldnote, Inc. (was Fieldnote Labs)","Fund II","$3,100,000","$3,100,000","Name changed"],["GL-5002","Harbor Bio, Series B ext.","Fund V","—","$4,500,000","New investment"]].map((r,i)=>`<div class="xl-r${/Exited|−/.test(r[5])?" xl-flag":""}"><span>${i+2}</span>${r.map(c=>`<span>${c}</span>`).join("")}</div>`).join("")}
<div class="xl-r xl-tot"><span>10</span><span></span><span>Positions unchanged</span><span>50 of 58</span><span></span><span></span><span>No flag</span></div>
<div class="xl-note"><b>This quarter, across seven funds</b>${pgTable(["Change","Count","Fair value effect"],[["New investments","2","+$12.5M"],["Exits","1","−$1.25M"],["Share count changes","1","+$4.0M"],["Fair value changes","3","+$1.5M"],["Name changes","1","$0"]])}</div>
<div class="xl-tabs"><span class="on">Reconciliation</span><span>Fund I</span><span>Fund II</span><span>Fund III</span><span>Fund IV</span><span>Fund V</span><span>Growth Fund II</span><span>Opportunity Fund I</span></div></div>`, "pdf"),
  // LP dashboard: Carta plus CRM
  lpdash: pgPage(`${pgHead("LP relationships","Investor relations · All funds","Carta commitments + Master LP List · Synced today")}
<p class="fa-lede">131 investing entities in Carta, rolled up to 78 relationships in the CRM and ranked by what they've committed and how many funds they back. GP entities left out.</p>
${pgTabs([["Active",42],["Dormant",11],["Advisor",6],["Potential",19]].map(([t,n])=>`${t} · ${n}`),0)}
${pgKpis([["Relationships","78","","From 131 entities"],["Committed","$1.12B","","Active LPs"],["Backed 3+ funds","14"],["No contact, 90+ days","9","neg","Active LPs"]])}
<h2 class="fa-h2">Ranked by capital and funds backed</h2>${pgTable(["Rank","LP","Entities","Committed","Funds","Score","Last contact"],[["1","Sierra State Pension","1","$80.0M","2","94","41 days"],["2","Harbor Family Office","3","$64.0M","5","92","12 days"],["3","Tahoe Endowment","2","$45.0M","4","86",`<span class="neg">104 days</span>`],["4","Granite Peak Fund of Funds","1","$40.0M","3","81","18 days"],["5","Copperline Foundation","2","$22.0M","4","74",`<span class="neg">133 days</span>`],["6","Basin Ridge Partners","4","$18.5M","3","69","27 days"]])}
<p class="fa-foot">Score: 70% committed capital, 30% number of funds backed, each ranked across active LPs.</p>
<h2 class="fa-h2">Stale contact</h2>${pgTable(["LP","Last contact","With","Next step"],[["Copperline Foundation",`<span class="neg">133 days</span>`,"Jul 13 · Q2 call",`<span class="fa-btn">Draft check-in</span>`],["Tahoe Endowment",`<span class="neg">104 days</span>`,"Aug 11 · AGM follow-up",`<span class="fa-btn">Draft check-in</span>`],["Juniper Trust",`<span class="neg">96 days</span>`,"Aug 19 · Email",`<span class="fa-btn">Draft check-in</span>`]])}`),
  // AGM deck slide library
  agm: pgPage((() => {const sl=(b,body)=>`<div style="border:1px solid #DEDFDF;border-radius:6px;overflow:hidden"><div class="agm-sl"><span>Great Basin Ventures · Fund V</span>${body}</div><div style="padding:8px 12px;font-size:12px;display:flex;justify-content:space-between"><span>${b}</span></div></div>`;return`${pgHead("Fund V AGM 2026, slide library","Fund V · Annual meeting","Carta data as of Sep 30, 2026 · LP-facing metrics only")}
<p class="fa-lede">One tab per slide in last year's AGM deck, with design options filled from live Fund V data. Pick an option per page, then export.</p>
${pgTabs(["1 Title","2 Fund at a glance","3 Performance","4 Top contributors","5 Portfolio","6 Capital activity","7 Outlook"],2,"agm-tabs")}
${pgKpis([["Net IRR","16.8%","pos","Since 2023"],["Net TVPI","1.60x","","$268M on $168M"],["DPI","0.18x","","$30M distributed"],["NAV","$238M","","Sep 30, 2026"]])}
<h2 class="fa-h2">Slide 3 · Performance</h2><div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">${sl(`${pgStatus("Chosen","ok")} Option A · Metric tiles`,`<b style="font-size:18px;font-weight:400">Fund V performance</b><div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:auto">${[["16.8%","Net IRR"],["1.60x","TVPI"],["0.18x","DPI"],["$238M","NAV"]].map(([v,l])=>`<div style="background:#F5F6F6;padding:8px"><b style="display:block;font-size:18px;font-weight:600">${v}</b><span style="font-size:10px;color:#656B6B">${l}</span></div>`).join("")}</div>`)}${sl("Option B · TVPI by quarter",`<b style="font-size:18px;font-weight:400">TVPI, last six quarters</b><div style="display:flex;align-items:flex-end;gap:10px;height:70px;margin-top:auto">${[1.08,1.15,1.22,1.31,1.47,1.60].map(v=>`<i style="flex:1;background:var(--carta-series-blue,#1E3CAF);height:${(v-0.9)*90}px"></i>`).join("")}</div>`)}</div>
<h2 class="fa-h2">Slide 4 · Top contributors</h2><div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">${sl(`${pgStatus("Chosen","ok")} Option A · Ranked bars`,`<b style="font-size:18px;font-weight:400">What drove value</b>${[["Harbor Bio",42],["Pine & Oar",28],["Cobalt Robotics",19]].map(([n,v])=>`<div style="display:flex;align-items:center;gap:8px;font-size:11px"><span style="width:90px">${n}</span><i style="height:8px;background:var(--carta-series-blue,#1E3CAF);width:${v*2}%"></i><span>+$${(v*0.5).toFixed(1)}M</span></div>`).join("")}<span style="font-size:10px;color:#656B6B;margin-top:auto;border:1px dashed #A7AAAA;padding:2px 6px;align-self:flex-start">[Placeholder: deal-team commentary]</span>`)}${sl("Option B · Table",`<b style="font-size:18px;font-weight:400">Top contributors</b><div style="font-size:11px;line-height:1.7">Harbor Bio · +$21.0M<br>Pine & Oar · +$14.0M<br>Cobalt Robotics · +$9.5M</div>`)}</div>
<h2 class="fa-h2">Numbers checked</h2>${pgTable(["Metric","Carta","Our valuation file","Status"],[["NAV","$238.0M","$238.0M",pgStatus("Matches","ok")],["Harbor Bio fair value","$34.5M","$34.5M",pgStatus("Matches","ok")],["Pine & Oar fair value","$13.4M","$13.0M",pgStatus("Differs","warn")]])}
<p class="fa-foot agm-export">Export when ready: Google Slides · HTML. 2 placeholders left for the deal team.</p>`})()),
  // Slide ideas from your Carta data
  slides: pgPage((() => {
    const LEVELS = [["firm", "Firm"], ["fund", "Fund"], ["company", "Company"]], START = "fund", PICKED = [0, 1, 4];
    const PERFORMANCE = /TVPI|IRR|MOIC|DPI|\d\.\d\dx/;
    const mute = "#656B6B", blue = "var(--carta-series-blue,#1E3CAF)";
    const line = (k, v) => `<div style="display:flex;justify-content:space-between;gap:12px"><span style="color:${mute}">${k}</span><span style="text-align:right">${v}</span></div>`;
    const card = (s, i) => {
      return `<div style="border:1px solid #DEDFDF;border-radius:6px;padding:12px 14px;font-size:12px;display:flex;flex-direction:column;gap:6px">${[["Best for", s.best], ["Scope", s.scope], ["Build effort", s.effort], ["Carta data used", s.data]].map(([k, v]) => line(k, v)).join("")}
${s.check ? `<span style="margin-top:4px;padding-top:8px;border-top:1px solid #EDEDED;color:${mute}">${pgStatus(s.reported ? "From Carta" : s.check[1] ? "Adds up" : "Check figures", s.check[1] ? "ok" : "warn")} ${s.check[0]}</span>` : ""}
${PERFORMANCE.test(s.svg.replace(/<[^>]+>/g, " ")) ? `<span style="color:#8A5A00">Shows performance. Check with compliance before sharing.</span>` : ""}
<span style="padding-top:6px;border-top:1px solid #EDEDED">${PICKED.includes(i) ? "☑" : "☐"} Include in presentation</span></div>`;
    };
    const row = (s, i) => `<div style="display:grid;grid-template-columns:2fr 1fr;gap:16px;align-items:start;margin-bottom:16px"><div style="border:1px solid #DEDFDF;border-radius:6px;overflow:hidden;aspect-ratio:16/9">${s.svg.replace("<svg ", '<svg style="display:block;width:100%;height:100%" ')}</div>${card(s, i)}</div>`;
    const panel = ([level]) => `<div data-si-panel="${level}"${level === START ? "" : " hidden"}><p class="fa-lede" style="margin-bottom:12px">${PG_SLIDE_LEVELS[level].scope} · As of ${PG_SLIDE_LEVELS[level].asOf}</p>${PG_SLIDE_LEVELS[level].slides.map(row).join("")}</div>`;
    const allOk = PG_SLIDES_TIE.every(([holds]) => holds) && Object.values(PG_SLIDE_LEVELS).every(l => l.slides.every(s => !s.check || s.check[1]));
    return `${pgHead("Slide ideas", "Slide ideas", "Illustrative data")}
<div style="display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:14px">
<span class="si-levels" role="group" aria-label="Level of the slide ideas" style="display:flex;gap:6px">${LEVELS.map(([key, label]) => `<button type="button" data-si-level="${key}" aria-pressed="${key === START}">${label}</button>`).join("")}</span>
<span class="si-present" style="font-size:13px"><span style="color:${mute};margin-right:10px">${PICKED.length} of ${PG_SLIDE_LEVELS[START].slides.length} selected</span><b style="background:${blue};color:#fff;padding:7px 14px;border-radius:6px;font-weight:600">Present</b></span></div>
<p class="si-check" style="margin:0 0 14px;font-size:12px;color:${mute}">${pgStatus(allOk ? "Adds up" : "Check figures", allOk ? "ok" : "warn")} Checks cover Fund II totals and performance, plus Northwind Labs cost and value across levels.</p>
${LEVELS.map(panel).join("")}`;
  })()),
  // Portco name management
  names: pgPage(`${pgHead("What changes once names are saved","Portfolio · Name rules","Driven by portco-names.md · 18 companies")}
<p class="fa-lede">Every Carta output now reads one saved name file. Here's the same Q3 LP update paragraph before and after.</p>
<span class="nm-tag" style="display:inline-block;margin:4px 0 16px;padding:3px 8px;font-size:11px;border:1px solid #DEDFDF;border-radius:4px;color:#4A5050">Uses portco-names.md · 18 companies mapped</span>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:24px">
<div><p class="fa-k">Before</p><div style="border:1px solid #DEDFDF;padding:16px;background:#FAFAFA;font-size:14px;line-height:1.6">NWL Holdings, Inc. closed its Series C. LH Labs Corp. grew revenue 22%. Opportunity Fund I LP marked up Cobalt Automation, Inc. by 9%.</div></div>
<div><p class="fa-k">After</p><div style="border:1px solid #DEDFDF;padding:16px;background:#fff;font-size:14px;line-height:1.6"><b>Northwind Labs</b> closed its Series C. <b>Lumen Health</b> grew revenue 22%. <b>Fund II</b> (formerly Opportunity Fund) marked up <b>Cobalt Robotics</b> by 9%.</div></div></div>
<h2 class="fa-h2">Audience rules</h2>${pgTable(["Reader","Sees","Example"],[["LPs and board decks","Brand name","Northwind Labs"],["Auditors and legal","Legal name","NWL Holdings, Inc."],["Renamed funds","New name, old one on first mention","Fund II (formerly Opportunity Fund)"]])}
<h2 class="fa-h2">Needs an entry</h2>${pgTable(["Company","Why"],[["Quill AI","No legal name found in its SPA"],["Fieldnote","Two legal names in Carta"]])}`),
};

// Columns whose body cells are all figures align right.
const PG_FIGURE = /^[\s$€£+\-−–—.,%x0-9()QMBK]+$/;

function pgIsFigure(text) {
  const t = text.trim();
  return t === "" || t === "—" || (/\d/.test(t) && PG_FIGURE.test(t));
}

function pgAlignFigures(cols) {
  for (const col of cols) {
    const body = col.slice(1);
    if (body.some(c => /\d/.test(c.textContent)) && body.every(c => pgIsFigure(c.textContent))) {
      for (const c of col) c.classList.add("fa-num");
    }
  }
}

function pgNumberColumns(root) {
  for (const table of root.querySelectorAll(".fa table")) {
    const cols = [];
    for (const row of table.rows) [...row.cells].forEach((c, i) => (cols[i] ||= []).push(c));
    pgAlignFigures(cols.map(c => (c.length > 1 ? c.filter((e, i) => i === 0 || e.tagName === "TD") : [])));
  }
  for (const sheet of new Set([...root.querySelectorAll(".fa .xl-r")].map(r => r.parentElement))) {
    const cols = [];
    for (const row of sheet.children) {
      if (row.classList.contains("xl-r")) [...row.children].forEach((c, i) => (cols[i] ||= []).push(c));
    }
    pgAlignFigures(cols.slice(1));
  }
}

for (const id of Object.keys(PG_PREVIEWS)) {
  const t = document.createElement("template");
  t.innerHTML = PG_PREVIEWS[id];
  pgNumberColumns(t.content);
  PG_PREVIEWS[id] = t.innerHTML;
}

// Brackets in a starter prompt that become a dropdown: what they match, the choices, and the
// dropdown's name.
const PG_SMART = [
  { match: /^Fund [IVX]+$/, label: "Fund", options: ["Fund II", "Fund III", "Fund IV", "Fund V"] },
  { match: /^Q[1-4]( 20\d\d)?$/, label: "Quarter", options: ["Q1 2026", "Q2 2026", "Q3 2026", "Q4 2026"] },
];
const PG_BRACKET = /\[([^\]]+)\]/g;

// What an idea reads beyond Carta, found in its own prompts, so Try this workflow checks them first.
const PG_NEEDS = [
  [/slack/i, "Slack"], [/\bemails?\b|gmail|outlook/i, "email"], [/\bdrive\b/i, "Google Drive"],
  [/salesforce/i, "Salesforce"], [/dropbox/i, "Dropbox"], [/\bbox\b/i, "Box"], [/\bcrm\b/i, "your CRM"],
];

const PG_ARROW = '<span aria-hidden="true">→</span>';
const PG_TREND_ICON = '<svg width="12" height="12" viewBox="0 0 16 16" fill="none" aria-hidden="true" focusable="false"><path d="M1.5 12.5l4-4 3 3 6-6.5M10.5 5h4v4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const PG_PAUSE_ICON = '<svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true" focusable="false"><rect x="1.5" y="1" width="2.5" height="8" fill="currentColor"/><rect x="6" y="1" width="2.5" height="8" fill="currentColor"/></svg>';
const PG_PLAY_ICON = '<svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true" focusable="false"><path d="M2 1l7 4-7 4z" fill="currentColor"/></svg>';
const PG_FILE_ICON = '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false"><path d="M6 2.75h8l4.25 4.25v14.25H6z" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/><path d="M13.75 2.75V7.25h4.5M8.75 12h6.5M8.75 15h6.5M8.75 18h4" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>';

// ── Rules ──
// Indexes into `ideas` of the ideas the spotlight shows, by PG_TRENDING.
function pgTrending(ideas, tries) {
  const counts = ideas.map((idea, i) => {
    const [now, before] = tries[idea.id] || [0, 0];
    return { i, now, growth: now / Math.max(1, before) };
  });
  const hot = counts.filter(c => c.now >= PG_TRENDING.MIN_TRIES && c.growth >= PG_TRENDING.GROWTH)
    .sort((a, b) => b.growth - a.growth).slice(0, PG_TRENDING.MAX);
  const shown = hot.length ? hot : counts.sort((a, b) => b.now - a.now).slice(0, PG_TRENDING.FALLBACK);
  return shown.map(c => c.i);
}

function pgSmart(word) {
  return PG_SMART.find(s => s.match.test(word)) || null;
}

// A prompt as it is sent: each dropdown's pick in `picks` (in prompt order), and each free-text
// blank as typed, or as its bracket when left alone, so the new session asks for it.
function pgFill(prompt, key, picks = []) {
  let n = 0;
  return pgParts(prompt, key).map(p => p.smart ? picks[n++] ?? p.word : p.blank ? pgBlankValue(key, p) : p.text).join("");
}

// A prompt split into plain text, dropdown words (`smart`) and free-text blanks (`blank`); the one
// source for shown and sent text.
function pgParts(prompt, key) {
  const parts = [];
  let last = 0, blanks = 0;
  for (const m of prompt.matchAll(PG_BRACKET)) {
    parts.push({ text: prompt.slice(last, m.index) });
    last = m.index + m[0].length;
    const smart = key === "s" && pgSmart(m[1]);
    parts.push(smart ? { smart, word: m[1] } : { blank: true, word: m[1], n: blanks++ });
  }
  parts.push({ text: prompt.slice(last) });
  return parts;
}

function pgBlankText(part) {
  return `[${part.word}]`;
}

// What a person typed into a blank, kept per open idea; a blank cleared or left alone keeps its bracket.
function pgBlankId(key, part) {
  return `${key}:${part.n}`;
}

function pgBlankValue(key, part) {
  return _pg.fills.get(pgBlankId(key, part)) ?? pgBlankText(part);
}

// Once per open idea, the first time its starter prompt is changed (a typed blank or a dropdown).
// Tracked by idea title only, never what was typed.
function pgTrackEdit(idea) {
  if (_pg.edited) return;
  _pg.edited = true;
  trackHome("click", "CartaHome.Ideas.PromptEdited", { value: idea.title });
}

function pgOnBlankInput(e) {
  if (e.target.tagName === "SELECT") pgTrackEdit(PG_IDEAS[_pg.idea]);
  const blank = e.target.closest("[data-pg-blank]");
  if (!blank) return;
  pgTrackEdit(PG_IDEAS[_pg.idea]);
  const text = blank.textContent.replace(/\s+/g, " ").trim();
  if (text && text !== blank.dataset.pgBracket) _pg.fills.set(blank.dataset.pgBlank, text);
  else _pg.fills.delete(blank.dataset.pgBlank);
}

// A blank left alone is selected on focus, so typing replaces its bracket instead of adding to it.
function pgOnBlankFocus(e) {
  const blank = e.target.closest?.("[data-pg-blank]");
  if (!blank || _pg.fills.has(blank.dataset.pgBlank)) return;
  const range = document.createRange();
  range.selectNodeContents(blank);
  const selection = window.getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
}

// A blank is one line: Enter, with or without Shift, ends the edit, and an emptied blank shows its bracket again.
function pgOnBlankKey(e) {
  if (e.key === "Enter" && e.target.closest("[data-pg-blank]")) {
    e.preventDefault();
    e.target.blur();
  }
}

function pgOnBlankBlur(e) {
  const blank = e.target.closest?.("[data-pg-blank]");
  if (blank && !_pg.fills.has(blank.dataset.pgBlank)) blank.textContent = blank.dataset.pgBracket;
}

function pgList(words) {
  return words.length < 2 ? words.join("") : `${words.slice(0, -1).join(", ")} and ${words[words.length - 1]}`;
}

function pgNeeds(idea) {
  const text = [idea.prompt, ...idea.refine, idea.further].join(" ");
  return PG_NEEDS.filter(([re]) => re.test(text)).map(([, name]) => name);
}

// What Try this workflow copies: a connection check when the idea reads more than Carta, an ask for
// any [bracket] blank, the starter,
// its refine steps one at a time, then the offer to take it further.

const PG_ASK_BLANKS = "Some details are in [brackets]. Before you use one, ask me for it, one question at a time, and use my answer in its place.";

function pgGuidedPrompt(idea, picks) {
  const groups = pgFlowGroups(idea);
  const [, refine, [[, further]]] = groups;
  const needs = pgNeeds(idea);
  const check = needs.length
    ? `Before you start, check you can reach ${pgList(needs)}. If any isn't connected, tell me how to connect it in a few short steps, then continue with what you can reach.\n\n`
    : "";
  const steps = refine.map(([, key, p], i) => `${i + 1}. ${pgFill(p, key)}`).join("\n");
  const blanks = groups.flat().some(([, key, p]) => pgParts(p, key).some(part => part.blank && !_pg.fills.has(pgBlankId(key, part))))
    ? `${PG_ASK_BLANKS}\n\n`
    : "";
  return `${check}${blanks}${pgFill(idea.prompt, "s", picks)}\n\nWhen that's done, walk me through these refinements one at a time, and wait for me before each:\n${steps}\n\nAt the end, ask if I'd like to take it further: ${pgFill(idea.further, further)} Or suggest a few customizations that fit my firm.`;
}

// ── State ──
// idea: the open idea's index, or null on the gallery.
// spot: the place in the spotlight. rotating: whether it moves on by itself.
// flow: the From idea to outcome step shown, and the prompt picked within it.
const _pg = {
  topic: PG_ALL, idea: null, spotlight: [], spot: 0,
  rotating: !prefersReducedMotion(), rise: true, opened: false, fromPreview: false, edited: false, flow: { step: 0, sub: 0 }, fills: new Map(),
};

function pgRoot() {
  return document.getElementById("pg-root");
}

// ── Scale to fit ──
// Every sample page is drawn at 960px and scaled to its preview area's width, less the area's
// --pg-inset; in the preview window the area grows to the page's full height.
const _pgFit = new ResizeObserver(entries => entries.forEach(e => pgFit(e.target)));

function pgFit(shot) {
  const page = shot.querySelector(".fa");
  if (!page || !shot.clientWidth) return;
  const inset = parseFloat(getComputedStyle(shot).getPropertyValue("--pg-inset")) || 0;
  const scale = (shot.clientWidth - 2 * inset) / page.offsetWidth;
  shot.style.setProperty("--pg-s", String(scale));
  if (shot.closest(".pg-dlg")) shot.style.height = `${page.offsetHeight * scale}px`;
  shot.classList.add("pg-scaled");
}

function pgWatchShots() {
  _pgFit.disconnect();
  for (const shot of document.querySelectorAll("#tab-ideas .pg-shot")) _pgFit.observe(shot);
}

// ── Hover tour ──
// A How it works step's target names its part of the preview: "kpis", "meta", a ".class", or the
// start of a section heading, which lights the heading and everything up to the next one.
// Only a step, hovered or focused, scrolls the page to its part. Pointing inside the preview
// lights the innermost part under the pointer, and its step, in place.
const PG_HEADINGS = "h1, h2, .fa-h1, .fa-h2";

function pgPartFor(page, key) {
  if (key === "kpis") return [...page.querySelectorAll(".fa-kpis")];
  if (key === "meta") return [...page.querySelectorAll(".fa-meta")];
  if (key.startsWith(".")) return [...page.querySelectorAll(key)];
  const head = [...page.querySelectorAll(PG_HEADINGS)].find(h => h.textContent.trim().startsWith(key));
  if (!head) return [];
  const own = head.parentElement;
  if (own.classList.contains("pg-group") && own.firstElementChild === head) return [own];
  const group = document.createElement("div");
  group.className = "pg-group";
  head.before(group);
  const take = [];
  for (let n = head; n && (n === head || !n.matches(PG_HEADINGS)); n = n.nextElementSibling) take.push(n);
  group.append(...take);
  return [group];
}

function pgSetupTour() {
  const make = document.querySelector("#pg-root .pg-make .pg-shot");
  const page = make?.querySelector(".fa");
  if (!page) return;
  const parts = new Map();
  document.querySelectorAll("#pg-root .pg-steps li").forEach((li, i) => {
    const found = pgPartFor(page, PG_IDEAS[_pg.idea].build[i][1]);
    if (!found.length) return;
    parts.set(li, found);
    li.tabIndex = 0;
    for (const el of found) el.pgStep ??= li;
  });
  const show = (li, scroll = true) => {
    for (const step of parts.keys()) step.classList.toggle("pg-on", step === li);
    for (const el of page.querySelectorAll(".pg-lit")) el.classList.remove("pg-lit");
    const lit = li && parts.get(li);
    make.classList.add("pg-tour");
    make.classList.toggle("pg-dim", Boolean(lit));
    if (!lit) {
      if (scroll) make.style.setProperty("--pg-y", "0px");
      return;
    }
    for (const el of lit) el.classList.add("pg-lit");
    if (!scroll) return;
    const scale = parseFloat(make.style.getPropertyValue("--pg-s")) || 1;
    const top = lit[0].getBoundingClientRect().top - page.getBoundingClientRect().top;
    const y = Math.max(0, Math.min(top - 24 * scale, page.offsetHeight * scale - make.clientHeight));
    make.style.setProperty("--pg-y", `${y}px`);
  };
  const stepAt = n => {
    for (; n && n !== page; n = n.parentElement) if (n.pgStep) return n.pgStep;
    return null;
  };
  for (const li of parts.keys()) {
    li.addEventListener("mouseenter", () => show(li));
    li.addEventListener("focus", () => show(li));
    li.addEventListener("mouseleave", () => show(null));
    li.addEventListener("blur", () => show(null));
  }
  page.addEventListener("mouseover", e => show(stepAt(e.target), false));
  page.addEventListener("mouseleave", () => show(null, false));
}

// ── Drawing ──
// An idea's format and, when it repeats, how often it updates.
function pgMeta(idea) {
  return [idea.format, idea.cadence && `Updates ${idea.cadence}`].filter(Boolean);
}

function pgTagsHtml(idea, withMeta) {
  const tag = PG_TOPIC_TAG[idea.topic];
  const meta = pgMeta(idea).join(" · ");
  return `<span class="cap-tag cap-tag--${tag.tone}">${escHtml(tag.label)}</span>`
    + (withMeta ? `<span class="pg-meta">${escHtml(meta)}</span>` : "");
}

function pgShotInner(idea) {
  return PG_PREVIEWS[idea.id] || `<span class="pg-ph">${PG_FILE_ICON}<span class="pg-caps">${escHtml(idea.format)}</span><b>${escHtml(idea.title)}</b></span>`;
}

function pgSpotHtml() {
  const i = _pg.spotlight[_pg.spot];
  const idea = PG_IDEAS[i];
  const dots = _pg.spotlight.map((k, n) => `<button type="button" class="pg-dot" data-pg-dot="${n}"
      aria-pressed="${n === _pg.spot}" aria-label="Show ${escHtml(PG_IDEAS[k].title)}"></button>`).join("");
  const pause = _pg.rotating ? ["Pause", PG_PAUSE_ICON] : ["Play", PG_PLAY_ICON];
  return `<section class="pg-spot${_pg.rotating ? " pg-rotating" : ""}" id="pg-spot" aria-label="Trending ideas">
      <div class="pg-spot-copy">
        <div class="pg-tags"><span class="pg-trend">${PG_TREND_ICON}Trending</span>${pgTagsHtml(idea, false)}</div>
        <h3>${escHtml(idea.title)}</h3>
        <p>${escHtml(idea.blurb)}</p>
        <button type="button" class="pg-btn pg-secondary" data-pg-spot-open="${i}">How it works ${PG_ARROW}</button>
        <div class="pg-dots" role="group" aria-label="Trending ideas">${dots}<button type="button" class="pg-pause"
          data-pg-pause aria-label="${pause[0]} trending ideas" title="${pause[0]} trending ideas">${pause[1]}</button></div>
      </div>
      <div class="pg-shot" aria-hidden="true" inert>${pgShotInner(idea)}</div>
    </section>`;
}

function pgCardHtml(idea, n) {
  const i = PG_IDEAS.indexOf(idea);
  const motion = riseIn(_pg.rise, { n });
  return `<article class="pg-card${motion.cls}"${motion.style} data-pg-card="${i}">
      <div class="pg-shot" aria-hidden="true" inert>${pgShotInner(idea)}</div>
      <div class="pg-card-body">
        <div class="pg-tags">${pgTagsHtml(idea, false)}</div>
        <h4>${escHtml(idea.title)}</h4>
        <p>${escHtml(idea.blurb)}</p>
        <button type="button" class="pg-link" data-pg-open="${i}" aria-label="How it works: ${escHtml(idea.title)}">How it works ${PG_ARROW}</button>
      </div>
    </article>`;
}

function pgListHtml() {
  const ideas = PG_IDEAS.filter(x => _pg.topic === PG_ALL || x.topic === _pg.topic);
  return `<div class="pg-grid">${ideas.map(pgCardHtml).join("")}</div>`;
}

function pgGalleryHtml() {
  const chips = [PG_ALL, ...PG_TOPICS].map(t => `<button type="button" class="pg-chip" data-pg-topic="${escHtml(t)}"
      aria-pressed="${t === _pg.topic}">${escHtml(t === PG_ALL ? "All topics" : t)}</button>`).join("");
  return `<header class="pg-intro"><h2>What other firms are building</h2></header>
    ${pgSpotHtml()}
    <div class="pg-chips" role="group" aria-label="Filter by topic">${chips}</div>
    <div id="pg-list">${pgListHtml()}</div>`;
}

// Dropdowns only on the starter; every other bracket is a fill-in blank.
function pgPromptHtml(prompt, key) {
  return pgParts(prompt, key).map(p => {
    if (p.blank) return pgBlankSpan(p, key);
    if (!p.smart) return escHtml(p.text);
    const options = p.smart.options.includes(p.word) ? p.smart.options : [p.word, ...p.smart.options];
    return `<select aria-label="${escHtml(p.smart.label)}">${options.map(o => `<option${o === p.word ? " selected" : ""}>${escHtml(o)}</option>`).join("")}</select>`;
  }).join("");
}

function pgBlankSpan(part, key) {
  const id = pgBlankId(key, part);
  return `<span class="pg-blank" contenteditable="plaintext-only" role="textbox" aria-multiline="false" spellcheck="false" aria-label="${escHtml(part.word)}, optional" data-pg-blank="${escHtml(id)}" data-pg-bracket="${escHtml(pgBlankText(part))}">${escHtml(pgBlankValue(key, part))}</span>`;
}

// From idea to outcome's steps, each a list of [label, prompt key]; Start's prompt is the starter above.
const PG_FLOW_STEPS = ["Start", "Refine", "Extend"];
const PG_COPIED = "Copied. Start a new session and send.";
const PG_COPY_FAILED = "Couldn't copy. Copy the prompt below and send it in a new session.";

function pgFlowGroups(idea) {
  return [
    [[PG_FLOW_STEPS[0], "s", idea.prompt]],
    idea.refine.map((p, i) => [idea.refineLabels[i], `1.${i}`, p]),
    [[null, "2.0", idea.further]],
  ];
}

function pgFlowHtml(idea) {
  const groups = pgFlowGroups(idea);
  const total = groups.reduce((n, g) => n + g.length, 0);
  const tiles = groups.map((g, i) => `<button type="button" class="pg-flow-tile" data-pg-flow-tile="${i}" aria-pressed="${i === 0}">
      <b>${PG_FLOW_STEPS[i]}</b> <span class="pg-flow-count" aria-label="${g.length} prompt${g.length > 1 ? "s" : ""}">(${g.length})</span></button>`).join("");
  return `<section class="pg-flow" data-step="0" aria-labelledby="pg-flow-h">
      <div class="pg-flow-head"><h2 id="pg-flow-h">From idea to outcome</h2><span>${total} prompts</span></div>
      <div class="pg-flow-tiles" role="group" aria-label="Workflow steps">${tiles}</div>
      <div class="pg-flow-body">
        <div class="pg-flow-sub" role="group"></div>
        <div class="pg-prompt">
          <p class="pg-prompt-text" id="pg-prompt">${pgPromptHtml(idea.prompt, "s")}</p>
          <p class="pg-flow-alt" aria-live="polite"></p>
        </div>
      </div>
      <div class="pg-flow-go"><button type="button" class="pg-btn" data-pg-try>Try this workflow</button>
        <span>Carta will guide you through all ${total} steps. Choose <b>Always allow</b> when prompted to connect your tools.<br>Nothing in Carta changes without your approval.</span>
        <textarea class="pg-flow-manual" readonly hidden aria-label="Guided prompt"></textarea></div>
    </section>`;
}

// Shows the picked step's prompt in place, so the starter's dropdown picks stay as they were.
function pgShowFlow() {
  const flow = pgRoot().querySelector(".pg-flow");
  const { step, sub } = _pg.flow;
  const group = pgFlowGroups(PG_IDEAS[_pg.idea])[step];
  flow.dataset.step = step;
  flow.querySelectorAll("[data-pg-flow-tile]").forEach(t => t.setAttribute("aria-pressed", String(Number(t.dataset.pgFlowTile) === step)));
  const pills = flow.querySelector(".pg-flow-sub");
  pills.setAttribute("aria-label", `${PG_FLOW_STEPS[step]} prompts`);
  pills.innerHTML = group.length > 1
    ? group.map(([label], i) => `<button type="button" data-pg-flow-sub="${i}" aria-pressed="${i === sub}">${escHtml(label)}</button>`).join("")
    : "";
  const idea = PG_IDEAS[_pg.idea];
  const [, key, prompt] = group[sub];
  if (step) flow.querySelector(".pg-flow-alt").innerHTML = pgPromptHtml(prompt, key);
  const body = flow.querySelector(".pg-flow-body");
  body.classList.remove("pg-flow-swap");
  void body.offsetWidth;
  body.classList.add("pg-flow-swap");
}

function pgPickFlow(step, sub) {
  const newStep = step !== _pg.flow.step;
  _pg.flow = { step, sub };
  pgShowFlow();
  if (newStep) trackHome("click", "CartaHome.Ideas.FlowStepPicked", { value: PG_IDEAS[_pg.idea].title });
}

function pgDetailHtml(idea) {
  const steps = idea.build.map(([words]) => `<li>${escHtml(words)}</li>`).join("");
  return `<article class="pg-detail">
      <div class="pg-tags"><button type="button" class="pg-back" data-pg-back aria-label="Back to Peer gallery"
        title="Back to Peer gallery"><span aria-hidden="true">←</span></button>${pgTagsHtml(idea, true)}</div>
      <h1>${escHtml(idea.title)}</h1>
      <p class="pg-lead">${escHtml(idea.blurb)}</p>
      ${pgFlowHtml(idea)}
      <section class="pg-part pg-how"><h3>How it works</h3><ol class="pg-steps">${steps}</ol></section>
      <section class="pg-part pg-make">
        <div class="pg-part-head"><h3>What it produces</h3>
          <button type="button" class="pg-btn pg-secondary" data-pg-preview aria-label="Preview ${escHtml(idea.title)}, sample output">Preview ⤢</button></div>
        <div class="pg-shot" data-pg-preview>${pgShotInner(idea)}</div></section>
    </article>`;
}

function pgRender() {
  const root = pgRoot();
  if (!root) return;
  root.innerHTML = _pg.idea == null ? pgGalleryHtml() : pgDetailHtml(PG_IDEAS[_pg.idea]);
  _pg.rise = false;
  pgWatchShots();
  if (_pg.idea != null) pgSetupTour();
}

function pgRenderList() {
  const list = document.getElementById("pg-list");
  if (list) list.innerHTML = pgListHtml();
  _pg.rise = false;
  pgWatchShots();
}

// The spotlight redrawn on its own; focus on one of its controls stays on the same control.
function pgRenderSpot() {
  const spot = document.getElementById("pg-spot");
  if (!spot) return;
  const focused = document.activeElement;
  const key = spot.contains(focused) ? (focused.dataset.pgDot != null ? `[data-pg-dot="${_pg.spot}"]` : "[data-pg-pause]") : null;
  spot.outerHTML = pgSpotHtml();
  pgWatchShots();
  if (key) document.querySelector(`#pg-spot ${key}`)?.focus();
}

// ── Actions ──
function pgOpenIdea(i) {
  _pg.idea = i;
  _pg.fills = new Map();
  _pg.edited = false;
  _pg.flow = { step: 0, sub: 0 };
  pgRender();
  const pane = document.getElementById("tab-ideas");
  if (pane.getBoundingClientRect().top < 0) pane.scrollIntoView();
  document.querySelector("#pg-root .pg-back")?.focus({ preventScroll: true });
}

// Leaves an open idea for the gallery, without counting it.
function pgShowGallery() {
  _pg.idea = null;
  _pg.rise = true;
  pgRender();
}

function pgBackToGallery() {
  const from = _pg.idea;
  pgShowGallery();
  trackHome("click", "CartaHome.Ideas.BackToGallery");
  document.querySelector(`#pg-root [data-pg-open="${from}"]`)?.focus({ preventScroll: true });
}

function pgPickTopic(topic) {
  if (topic === _pg.topic) return;
  _pg.topic = topic;
  _pg.rise = true;
  for (const chip of document.querySelectorAll("#pg-root .pg-chip")) {
    chip.setAttribute("aria-pressed", String(chip.dataset.pgTopic === topic));
  }
  pgRenderList();
  trackHome("click", "CartaHome.Ideas.TopicFiltered", { value: topic });
}

function pgShowSpot(n) {
  _pg.spot = n;
  pgRenderSpot();
}

// Copies the guided prompt for a new session, with a note just above the button; tracked only once copied.
function pgTryIt() {
  // not a prompt: tracked by idea title, since a typed blank can hold a firm's own figures.
  const idea = PG_IDEAS[_pg.idea];
  const picks = [...document.querySelectorAll("#pg-prompt select")].map(s => s.value);
  const fromPreview = _pg.fromPreview;
  _pg.fromPreview = false;
  const text = pgGuidedPrompt(idea, picks);
  const manual = document.querySelector("#tab-ideas .pg-flow-manual");
  const button = document.querySelector("#pg-root [data-pg-try]");
  // The preview window's button copies from here too, often with this button scrolled away.
  button?.scrollIntoView({ block: "nearest" });
  writeClipboard(text, () => {
    manual.hidden = true;
    pgNote(button, PG_COPIED);
    if (fromPreview) trackHome("click", "CartaHome.Ideas.WorkflowCopiedFromPreview", { value: idea.title });
    else trackHome("click", "CartaHome.Ideas.WorkflowCopied", { value: idea.title });
  }, () => {
    manual.hidden = false;
    manual.value = text;
    manual.select();
    pgNote(button, PG_COPY_FAILED);
    trackHome("click", "CartaHome.Ideas.CopyFailed", { value: idea.title });
  });
}

// The gallery's own note, placed just above the anchor's right edge (below it when there is no
// room above), so it never shares the page toast's timers.
const PG_NOTE_GAP_PX = 8;
const PG_NOTE_MS = 2800;
function pgNote(anchor, msg) {
  const note = document.getElementById("pg-note");
  if (!note || !anchor?.isConnected) return;
  const rect = anchor.getBoundingClientRect();
  note.classList.remove("show");
  note.textContent = msg;
  const left = Math.min(Math.max(PG_NOTE_GAP_PX, rect.right - note.offsetWidth), window.innerWidth - note.offsetWidth - PG_NOTE_GAP_PX);
  const above = rect.top - note.offsetHeight - PG_NOTE_GAP_PX;
  note.style.left = left + "px";
  note.style.top = (above >= PG_NOTE_GAP_PX ? above : rect.bottom + PG_NOTE_GAP_PX) + "px";
  void note.offsetWidth;
  note.classList.add("show");
  clearTimeout(note._hide);
  note._hide = setTimeout(() => note.classList.remove("show"), PG_NOTE_MS);
}

// The slide ideas sample's Firm / Fund / Company buttons show one level's slides at a time.
function pgSwitchLevel(button) {
  const page = button.closest(".fa");
  page.querySelectorAll("[data-si-level]").forEach(b => b.setAttribute("aria-pressed", String(b === button)));
  page.querySelectorAll("[data-si-panel]").forEach(p => { p.hidden = p.dataset.siPanel !== button.dataset.siLevel; });
  const shot = button.closest(".pg-shot");
  if (shot) pgFit(shot);
}

// ── Preview window ──
function pgOpenPreview(opener) {
  const idea = PG_IDEAS[_pg.idea];
  const meta = [PG_TOPIC_TAG[idea.topic].label, ...pgMeta(idea)].join(" · ");
  const dlg = document.createElement("dialog");
  dlg.className = "pg-dlg";
  dlg.setAttribute("aria-label", `Preview of ${idea.title}, sample output`);
  dlg.innerHTML = `<span class="pg-caps pg-dlg-tag">Sample output</span>
    <button type="button" class="pg-x" data-pg-close aria-label="Close preview" title="Close preview">✕</button>
    <div class="pg-dlg-stage"><div class="pg-shot">${pgShotInner(idea)}</div></div>
    <div class="pg-dlg-foot"><div><b>${escHtml(idea.title)}</b><span class="pg-caps">${escHtml(meta)}</span></div>
      <button type="button" class="pg-btn" data-pg-dlg-try>Try this workflow</button></div>`;
  dlg.addEventListener("click", e => {
    if (e.target === dlg || e.target.closest("[data-pg-close]")) dlg.close();
    else if (e.target.closest("[data-si-level]")) pgSwitchLevel(e.target.closest("[data-si-level]"));
    else if (e.target.closest("[data-pg-dlg-try]")) {
      dlg.close();
      _pg.fromPreview = true;
      document.querySelector("#pg-root [data-pg-try]")?.click();
    }
  });
  dlg.addEventListener("close", () => {
    dlg.remove();
    pgWatchShots();
    if (opener.isConnected) opener.focus({ preventScroll: true });
  });
  document.getElementById("tab-ideas").appendChild(dlg);
  dlg.showModal();
  pgWatchShots();
  trackHome("click", "CartaHome.Ideas.PreviewOpened", { value: idea.title });
}

// ── Events ──
function pgOnClick(e) {
  const t = e.target.closest("button, .pg-card, .pg-shot[data-pg-preview]");
  if (!t || !pgRoot().contains(t)) return;
  const d = t.dataset;
  if (d.pgTopic != null) pgPickTopic(d.pgTopic);
  else if (d.pgOpen != null || d.pgCard != null) {
    const i = Number(d.pgOpen ?? d.pgCard);
    trackHome("click", "CartaHome.Ideas.IdeaOpened", { value: PG_IDEAS[i].title });
    pgOpenIdea(i);
  } else if (d.pgSpotOpen != null) {
    const i = Number(d.pgSpotOpen);
    trackHome("click", "CartaHome.Ideas.SpotlightOpened", { value: PG_IDEAS[i].title });
    pgOpenIdea(i);
  } else if (d.pgDot != null) {
    _pg.rotating = false;
    pgShowSpot(Number(d.pgDot));
    trackHome("click", "CartaHome.Ideas.Spotlight.Picked", { value: PG_IDEAS[_pg.spotlight[_pg.spot]].title });
  } else if (d.pgPause != null) {
    _pg.rotating = !_pg.rotating;
    pgRenderSpot();
    if (_pg.rotating) trackHome("click", "CartaHome.Ideas.Spotlight.Played");
    else trackHome("click", "CartaHome.Ideas.Spotlight.Paused");
  } else if (d.pgBack != null) pgBackToGallery();
  else if (d.pgTry != null) pgTryIt();
  else if (d.pgFlowTile != null) pgPickFlow(Number(d.pgFlowTile), 0);
  else if (d.pgFlowSub != null) {
    pgPickFlow(_pg.flow.step, Number(d.pgFlowSub));
    pgRoot().querySelector(`[data-pg-flow-sub="${_pg.flow.sub}"]`)?.focus();
  }
  else if (d.siLevel != null) pgSwitchLevel(t);
  else if (d.pgPreview != null) pgOpenPreview(t);
}

// The current dot's timer ran out: the spotlight moves on.
function pgOnAnimationEnd(e) {
  if (e.animationName === "pg-timer" && _pg.rotating) {
    pgShowSpot((_pg.spot + 1) % _pg.spotlight.length);
  } else if (e.target.classList.contains("sd-in")) {
    // A card that has risen in drops its animation, so its hover lift isn't held back.
    e.target.classList.remove("sd-in");
  }
}

// The gallery's ideas are part of the page, so it draws at once with its spotlight picked.
function pgLoad() {
  _pg.spotlight = pgTrending(PG_IDEAS, PG_SAMPLE_TRIES);
  _pg.spot = 0;
  _pg.rise = true;
  pgRender();
}

// ── The tab ──
function pgOpenTab() {
  if (_pg.idea != null) pgShowGallery();
  trackHome("click", "CartaHome.Tab.PeerGallery");
  showPane("ideas");
  if (!_pg.opened) {
    _pg.opened = true;
    pgLoad();
    trackHome("click", "CartaHome.Ideas.Opened");
  }
}

// Home's panes know only Home and Skill directory: this one is shown with them, never beside them.
const _pgShowPane = showPane;
showPane = function (id) {
  _pgShowPane(id === "ideas" ? null : id);
  document.getElementById("tab-ideas")?.classList.toggle("active", id === "ideas");
  document.getElementById("tab-btn-ideas")?.classList.toggle("active", id === "ideas");
};

(function pgMount() {
  const btn = document.createElement("button");
  btn.className = "tab-btn";
  btn.id = "tab-btn-ideas";
  btn.type = "button";
  btn.textContent = "Peer gallery";
  btn.addEventListener("click", pgOpenTab);
  document.getElementById("tab-btn-recommended").after(btn);
  const pane = document.createElement("div");
  pane.id = "tab-ideas";
  pane.className = "tab-pane";
  pane.innerHTML = '<div id="pg-root"></div>';
  document.getElementById("tab-directory").before(pane);
  const note = document.createElement("div");
  note.id = "pg-note";
  note.setAttribute("role", "status");
  note.setAttribute("aria-live", "polite");
  document.body.appendChild(note);
  pgRoot().addEventListener("click", pgOnClick);
  pgRoot().addEventListener("input", pgOnBlankInput);
  pgRoot().addEventListener("keydown", pgOnBlankKey);
  pgRoot().addEventListener("focusin", pgOnBlankFocus);
  pgRoot().addEventListener("focusout", pgOnBlankBlur);
  pgRoot().addEventListener("animationend", pgOnAnimationEnd);
})();
