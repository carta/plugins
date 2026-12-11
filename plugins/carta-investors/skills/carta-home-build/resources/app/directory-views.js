// ── Skill directory tab: expandable category cards and search ──
// Depends on core.js (carta-home.app.js): escHtml(), trackHome(), trackPrompt(), PROMPT_SOURCE,
// writeClipboard(), riseIn(), CAP_COPY_SVG, COPIED_TIP_MS, PROMPT_COPIED_TIP, APP_COPIED_TIP, APP_TAG,
// APP_TAG_LABEL, APP_TAG_TIP, APP_LAUNCH_NOTE, directoryCategories(), DIR_CATEGORIES, _directorySkills,
// _directorySource, _firmDisplayName, _enrichmentDone, _mcpLive, _userEntitlements; SD_ROLES and
// SD_EVERYONE from directory-roles.js.
// Nothing here runs at load: renderDirectory() is called when the tab opens or a list arrives.
// The picked role, open cards and the typed search live in memory only: the sandbox blocks localStorage.
// Matching lives in directory-search.js (dirSearch, dirQuery).

// A card shows this many skills, each with its first prompt, until it is expanded.
const DIR_CARD_PREVIEW_SKILLS = 2;

const _dirState = {
  role: SD_EVERYONE,      // the "Popular for" chip on screen: SD_EVERYONE or one of SD_ROLES
  expanded: new Set(),    // topic ids whose card shows every skill and prompt, kept across role changes
  query: "",              // what is typed in the search box
  animate: null,          // what rises in on the next draw: "all", or the topic whose View more opened
};
let _dirEntries = [];     // the entitled skills on screen
let _dirFirm = "";
let _dirViewKey = "";
let _dirSearchTimer = null;
let _dirSearchTracked = "";  // the settled search already sent, so the same one is not counted twice

const DIR_ASK_COPIED_TIP = "Copied. Paste into chat to ask Claude.";
const DIR_SEARCH_TRACK_DELAY_MS = 800;
// Where a copied prompt sat, named in its event.
const SD_PLACE = Object.freeze({ TOP_PICKS: "TopPicks", ALL_SKILLS: "AllSkills", SEARCH: "Search" });
const SD_ICON = path => `<svg viewBox="0 0 16 16" fill="none" aria-hidden="true" focusable="false"><path d="${path}" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const SD_CROSS = SD_ICON("M4.5 4.5l7 7M11.5 4.5l-7 7");
const SD_CHEVRON_DOWN = SD_ICON("M4 6l4 4 4-4");
const SD_CHEVRON_UP = SD_ICON("M4 10l4-4 4 4");
// A long search is cut in the empty state's title.
const DIR_EMPTY_TITLE_MAX_CHARS = 40;

// The typed search once it has something to search for; a single character or only symbols show the normal view.
function dirQuery() {
  const q = _dirState.query.trim();
  return dirQueryTokens(q).length ? q : "";
}

// ── Naming ──
// "agm-deck-builder" and "lp-reporting" give "AgmDeckBuilder" and "LpReporting": letters and
// digits only, so the word is safe inside a tracking id. dirSkillSlug drops the plugin
// prefix of a skill id first.
function dirPascal(text) {
  const out = String(text || "").split(/[^A-Za-z0-9]+/).filter(Boolean)
    .map(w => w.charAt(0).toUpperCase() + w.slice(1)).join("");
  return out || "Unknown";
}
const dirSkillSlug = skillId => dirPascal(String(skillId || "").split(":").pop());

// ── Key terms ──
// A prompt in skill-directory.json may wrap its key words in **double asterisks**. Copying
// and tracking use the plain text.
const dirPlain = p => String(p).replace(/\*\*/g, "");
const dirFillFirm = (text, firm) => text.replace(/\{\{FIRM\}\}/g, () => firm);

// The prompt as HTML, key terms in <strong>. The firm is filled in after the split, so a
// firm name cannot open or close a bold span, and every piece is escaped.
function dirPromptHtml(prompt, firm) {
  return String(prompt).split(/\*\*(.+?)\*\*/g).map((part, i) => {
    const text = escHtml(dirFillFirm(part, firm));
    return i % 2 ? `<strong class="dir-term">${text}</strong>` : text;
  }).join("");
}

// ── Tracking ──
const dirTrack = suffix => trackHome("click", "CartaHome.Directory." + suffix);
const sdTrack = suffix => trackHome("click", "CartaHome.SkillDirectory." + suffix);

// One render event per distinct set of counts, so a redraw (enrichment arriving, the
// published list replacing the baked one with the same counts) is not counted twice. The
// source is in the id that is sent; the list arriving is tracked as CartaHome.Directory.Published.
function dirTrackView() {
  const source = _directorySource === "published" ? "Published" : "Baked";
  const counts = `Skills${_dirEntries.length}.Categories${directoryCategories(_dirEntries).length}`;
  if (counts === _dirViewKey) return;
  _dirViewKey = counts;
  trackHome("render", `CartaHome.Directory.View.${source}.${counts}`);
}

// ── Copying ──
// The visual tip is inside the control that was used, styled like the prompt cards'. A
// role="button" row hides its children from screen readers, so the announcement goes to
// the one live region beside the list. Both start empty and get their text here, on copy.
function dirShowCopied(control) {
  const tip = control.querySelector && control.querySelector(".cap-copied-tip");
  if (tip) tip.textContent = control.dataset.tip || "";
  const status = document.getElementById("dir-copied-status");
  if (status) status.textContent = control.dataset.tip;
  control.classList.add("copied");
  clearTimeout(control._copiedTimer);
  control._copiedTimer = setTimeout(() => control.classList.remove("copied"), COPIED_TIP_MS);
}

// `row` carries the prompt filled for the firm (data-prompt) and as written, {{FIRM}}
// unfilled (data-template), so the tracked text names no firm. The event names where the row
// sat: Top picks, All skills or a search result.
function dirCopyPrompt(row) {
  const d = row.dataset;
  const place = row.closest("[data-sd-place]")?.dataset.sdPlace || SD_PLACE.ALL_SKILLS;
  trackPrompt(`CartaHome.SkillDirectory.Copy.${place}.${dirSkillSlug(d.skill)}`, d.template, PROMPT_SOURCE.STATIC,
    { skill: d.skill, rank: Number(d.rank) });
  writeClipboard(d.prompt, () => dirShowCopied(row.querySelector(".dir-copy")));
}

function dirRowKey(event, row) {
  if (event.key !== "Enter" && event.key !== " ") return;
  event.preventDefault();
  dirCopyPrompt(row);
}

// ── Markup ──
function dirAppTag(s, idSuffix) {
  if (s.tag !== APP_TAG) return "";
  const tipId = `dir-tip-${escHtml(dirSkillSlug(s.skill))}${idSuffix}`;
  return ` <span class="dir-skill-tag" tabindex="0" aria-describedby="${tipId}">${APP_TAG_LABEL}<span class="ink-tip dir-skill-tip" role="tooltip" id="${tipId}">${escHtml(APP_TAG_TIP)}</span></span>`;
}

// A whole row copies its prompt; the icon only draws the affordance.
function dirPromptRow(s, prompt, rank) {
  const template = dirPlain(prompt);
  const text = dirFillFirm(template, _dirFirm);
  const tip = s.tag === APP_TAG ? APP_COPIED_TIP : PROMPT_COPIED_TIP;
  return `<div class="dir-skill-prompt" role="button" tabindex="0" aria-label="Copy prompt: ${escHtml(text)}"
              data-skill="${escHtml(s.skill)}" data-rank="${rank}" data-prompt="${escHtml(text)}" data-template="${escHtml(template)}"
              onclick="dirCopyPrompt(this)" onkeydown="dirRowKey(event, this)">
              <span class="dir-skill-prompt-text">“${dirPromptHtml(prompt, _dirFirm)}”</span>
              <span class="dir-copy" data-tip="${escHtml(tip)}">${CAP_COPY_SVG}<span class="cap-copied-tip"></span></span>
            </div>`;
}

const dirAppNote = s => (s.tag === APP_TAG ? `<div class="dir-skill-note">${APP_LAUNCH_NOTE}</div>` : "");

// A card with more to show than its preview: a third skill, a second prompt or a microapp note.
const dirCardExpands = cat => cat.skills.length > DIR_CARD_PREVIEW_SKILLS
  || cat.skills.some(s => s.prompts.length > 1 || s.tag === APP_TAG);

// ── Top picks ──
function sdCardHtml(s, stagger) {
  const tag = dirAppTag(s, `-${SD_PLACE.TOP_PICKS}`);
  const motion = riseIn(_dirState.animate === "all", stagger);
  return `<div class="sd-card${motion.cls}"${motion.style}>
      <div class="sd-card-name${tag ? " sd-has-tag" : ""}">${escHtml(s.name)}${tag}</div>
      ${dirPromptRow(s, s.prompts[0], 0)}
    </div>`;
}

// The role's Top picks that the directory has, each with its first prompt. A pick the directory
// doesn't list is skipped, so a role can show fewer than three.
function sdPicksHtml(role, stagger) {
  const bySkill = new Map(_dirEntries.map(s => [s.skill, s]));
  const picks = role.picks.map(id => bySkill.get(id)).filter(Boolean);
  if (!picks.length) return "";
  return `<section class="sd-picks" data-sd-place="${SD_PLACE.TOP_PICKS}" aria-labelledby="sd-picks-title">
      <div class="sd-picks-hd">
        <h2 class="sd-heading" id="sd-picks-title">Top picks for ${escHtml(role.plural)}</h2>
        <button type="button" class="sd-link sd-show-everyone" onclick="sdPickRole('${SD_EVERYONE.id}')"><span class="sd-link-text">Show everyone</span>${SD_CROSS}</button>
      </div>
      <div class="sd-cards">${picks.map(s => sdCardHtml(s, stagger)).join("")}</div>
    </section>`;
}

// ── Topic cards ──
// A closed card shows its first skills with one prompt each; an open one, or a search result,
// every skill with every prompt and the microapp note.
function sdSkillHtml(s, open, best, stagger, rise) {
  const badge = best === s ? '<span class="dir-best">Best match</span>' : "";
  const motion = riseIn(rise, stagger);
  return `<div class="sd-skill${motion.cls}"${motion.style}>
      <div class="sd-skill-name">${escHtml(s.name)}${badge}${dirAppTag(s, "-tile")}</div>
      ${(open ? s.prompts : s.prompts.slice(0, 1)).map((p, rank) => dirPromptRow(s, p, rank)).join("")}
      ${open ? dirAppNote(s) : ""}
    </div>`;
}

// `index` is the card's place in topic order, which a one-column layout restores with CSS `order`.
// A search result card (`found`) holds only the skills the search found, an "N of M skills" count
// and no View more.
function sdTileHtml(cat, index, stagger, found) {
  const open = !!found || _dirState.expanded.has(cat.id);
  const n = cat.skills.length;
  const shown = open ? cat.skills : cat.skills.slice(0, DIR_CARD_PREVIEW_SKILLS);
  const motion = riseIn(_dirState.animate === "all", stagger, `order:${index}`);
  const skills = shown.map((s, i) => sdSkillHtml(s, open, found && found.best, stagger,
    _dirState.animate === cat.id && i >= DIR_CARD_PREVIEW_SKILLS)).join("");
  let count;
  if (found) {
    const total = found.total.get(cat.id);
    count = `<span class="sd-found">${n} of ${total} ${total === 1 ? "skill" : "skills"}</span>`;
  } else {
    count = `<span class="sd-count" aria-hidden="true">${n}</span><span class="visually-hidden">${n} ${n === 1 ? "skill" : "skills"}</span>`;
  }
  const label = open ? "View less" : "View more";
  const more = !found && dirCardExpands(cat)
    ? `<div class="sd-more-row"><button type="button" class="sd-link sd-more" data-dir-key="sd-more-${escHtml(cat.id)}"
        data-category="${escHtml(cat.id)}" aria-expanded="${open}" aria-label="${escHtml(`${label} ${cat.name} skills`)}"
        onclick="sdToggleTopic(this)"><span class="sd-link-text">${label}</span>${open ? SD_CHEVRON_UP : SD_CHEVRON_DOWN}</button></div>`
    : "";
  return `<section class="sd-topic${motion.cls}"${motion.style} aria-label="${escHtml(cat.name)}">
      <div class="sd-topic-hd"><h3 class="sd-topic-name">${escHtml(cat.name)}</h3>${count}</div>
      <p class="sd-topic-sub">${escHtml(cat.tagline)}</p>
      <div class="sd-skills">${skills}</div>
      ${more}
    </section>`;
}

// Drawn alternating between the columns; sdBalance then moves each card to the shorter one.
function sdTilesHtml(cats, stagger, found) {
  const cols = [[], []];
  cats.forEach((cat, i) => cols[i % 2].push(sdTileHtml(cat, i, stagger, found)));
  return `<div class="sd-tiles">${cols.map(col => `<div class="sd-col">${col.join("")}</div>`).join("")}</div>`;
}

// The topics when there is no search (`found`): every skill under "All skills" for Everyone, or the
// role's Top picks and its own skills. A search covers every skill, whichever role is picked.
function dirCardsHtml(cats, found) {
  const stagger = { n: 0 };
  if (found) return `<div data-sd-place="${SD_PLACE.SEARCH}">${sdTilesHtml(cats, stagger, found)}</div>`;
  const role = _dirState.role;
  let html;
  if (role === SD_EVERYONE) {
    html = `<h2 class="sd-heading">All skills</h2>${sdTilesHtml(cats, stagger)}`;
  } else {
    const mine = new Set(role.skills);
    const roleCats = directoryCategories(_dirEntries.filter(s => mine.has(s.skill)));
    html = sdPicksHtml(role, stagger)
      + `<h2 class="sd-heading">All skills for ${escHtml(role.plural)}</h2>`
      + sdTilesHtml(roleCats, stagger);
  }
  _dirState.animate = null;
  return `<div data-sd-place="${SD_PLACE.ALL_SKILLS}">${html}</div>`;
}

// Each topic card, in reading order, goes into the shorter column, so the columns end level.
// A hidden tab or a one-column layout has nothing to measure and keeps the drawn order.
// Moving a card drops focus from the control inside it, so the focused control gets it back.
function sdBalance() {
  const focused = document.activeElement;
  for (const box of document.querySelectorAll("#dir-grid .sd-tiles")) {
    const cols = [...box.querySelectorAll(":scope > .sd-col")];
    if (!cols.every(c => c.offsetWidth) || cols[0].offsetLeft === cols[1].offsetLeft) continue;
    const tiles = [...box.querySelectorAll(".sd-topic")].sort((a, b) => a.style.order - b.style.order);
    cols.forEach(c => c.replaceChildren());
    tiles.forEach(t => cols.reduce((a, b) => (b.offsetHeight < a.offsetHeight ? b : a)).appendChild(t));
  }
  if (focused && focused.isConnected && document.activeElement !== focused) focused.focus();
}

// ── Role chips ──
// Drawn once into the row the template holds; a redraw would drop the focus of a chip just pressed.
function sdDrawChips() {
  const row = document.getElementById("sd-role-chips");
  if (!row || row.dataset.drawn) return;
  row.dataset.drawn = "1";
  row.innerHTML = [SD_EVERYONE, ...SD_ROLES].map(r => `<button type="button" class="sd-chip" data-role="${r.id}"
      aria-pressed="${r === _dirState.role}" onclick="sdPickRole('${r.id}')">${r.icon}${escHtml(r.label)}</button>`).join("");
}

function sdSyncChips() {
  for (const chip of document.querySelectorAll("#sd-role-chips .sd-chip")) {
    chip.setAttribute("aria-pressed", String(chip.dataset.role === _dirState.role.id));
  }
}

// ── Search results ──
const DIR_EMPTY_ICON = '<svg class="dir-empty-ic" width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/><path d="M8 10.5h5"/></svg>';

// Nothing matched. Both cases share one layout. A misspelling that a corrected search explains offers
// that search in place of the message, and has no other action. Otherwise the button copies a message
// Claude can act on; the page cannot send it, so the tip says to paste it into the chat.
function dirEmptyHtml(query, didYouMean) {
  const shown = query.length > DIR_EMPTY_TITLE_MAX_CHARS ? query.slice(0, DIR_EMPTY_TITLE_MAX_CHARS).trim() + "…" : query;
  if (didYouMean) {
    return `<div class="dir-empty-state">${DIR_EMPTY_ICON}
      <h3>Did you mean <button type="button" class="dir-link dir-dym" data-fix="${escHtml(didYouMean)}" onclick="dirApplyDidYouMean(this)">${escHtml(didYouMean)}</button>?</h3>
      <p>No skill matches “${escHtml(shown)}”.</p>
    </div>`;
  }
  return `<div class="dir-empty-state">${DIR_EMPTY_ICON}
      <h3>No skill matches “${escHtml(shown)}”</h3>
      <p>This search isn’t covered by a skill in the directory.</p>
      <button type="button" class="dir-ask" data-tip="${escHtml(DIR_ASK_COPIED_TIP)}" onclick="dirAskClaude(this)">Ask Claude about this<span class="cap-copied-tip"></span></button>
    </div>`;
}

// Matching skills grouped under their own category cards, in category order, under a line that says
// what was found.
function dirResultsHtml(query) {
  const found = dirSearch(_dirEntries, query);
  if (!found.skills.length) return { html: dirEmptyHtml(query, found.didYouMean), found };
  const total = new Map(directoryCategories(_dirEntries).map(c => [c.id, c.skills.length]));
  const cats = directoryCategories(found.skills);
  const n = found.skills.length;
  const note = found.related
    ? "No exact skill. These can help:"
    : `${n} ${n === 1 ? "skill" : "skills"} match “${escHtml(query)}”`;
  return {
    html: `<p class="dir-res-note" aria-live="polite">${note}</p>` + dirCardsHtml(cats, { total, best: found.best }),
    found,
  };
}

// ── Drawing ──
// Redraws the cards (or the search results) and gives focus back to the control the user just
// pressed, which a redraw would otherwise drop. The search box is outside the grid, so typing keeps focus.
function dirUpdate(focusKey) {
  const grid = document.getElementById("dir-grid");
  if (!grid) return;
  const query = dirQuery();
  grid.innerHTML = query ? dirResultsHtml(query).html : dirCardsHtml(directoryCategories(_dirEntries));
  sdBalance();
  const clear = document.getElementById("dir-search-clear");
  if (clear) clear.hidden = !_dirState.query;
  if (focusKey) {
    const target = Array.from(grid.querySelectorAll("[data-dir-key]")).find(el => el.dataset.dirKey === focusKey);
    if (target) target.focus();
  }
}

// The role chips and the search box are in the page template, hidden until the personalized list is ready.
function dirShowSearchBox(show) {
  for (const id of ["sd-roles", "dir-search"]) {
    const box = document.getElementById(id);
    if (box) box.hidden = !show;
  }
}

// The directory's skills this firm can use. Gates categories and skills alike: drop either only
// on an explicit false, so an unknown flag still shows it. A category left with no skills drops out too.
function dirEntitledSkills() {
  const entitled = x => !x.requires || _userEntitlements[x.requires] !== false;
  const openCategories = new Set(DIR_CATEGORIES.filter(entitled).map(c => c.id));
  return _directorySkills.filter(s => entitled(s) && openCategories.has(s.category));
}

function renderDirectory() {
  const grid = document.getElementById("dir-grid");
  if (!grid) return;
  // First-render guard: while get_current_user is still in flight, show a brief
  // personalizing state instead of the unfiltered full list — markEnrichmentDone()
  // re-renders this with the entitlement filter applied. (Skipped with no MCP, e.g. local
  // preview, where enrichment can't run and we just show everything.)
  if (!_enrichmentDone && _mcpLive !== false) {
    grid.innerHTML = '<div style="padding:24px 0;color:var(--ink-color-global-text-subtle);font-size:13px;">Personalizing your directory…</div>';
    dirShowSearchBox(false);
    return;
  }
  dirShowSearchBox(true);
  sdDrawChips();
  sdWatchWidth();
  _dirEntries = dirEntitledSkills();
  _dirFirm = _firmDisplayName;
  dirUpdate();
  dirTrackView();
}

// ── Actions (inline handlers) ──
// Picking the role on screen again goes back to Everyone. A control in the directory that the
// redraw removes, such as Show everyone, hands focus to the chip for the role now on screen.
function sdPickRole(id) {
  const picked = SD_ROLES.find(r => r.id === id);
  const next = !picked || picked === _dirState.role ? SD_EVERYONE : picked;
  if (next === _dirState.role) return;
  const fromGrid = !!document.getElementById("dir-grid")?.contains(document.activeElement);
  _dirState.role = next;
  sdTrack(`Role.${dirPascal(next.id)}`);
  sdSyncChips();
  if (!dirQuery()) _dirState.animate = "all";
  dirUpdate();
  if (fromGrid) document.querySelector(`#sd-role-chips .sd-chip[data-role="${next.id}"]`)?.focus();
}

// Opening a topic is tracked; closing it is not.
function sdToggleTopic(btn) {
  const id = btn.dataset.category;
  if (_dirState.expanded.has(id)) {
    _dirState.expanded.delete(id);
  } else {
    _dirState.expanded.add(id);
    _dirState.animate = id;
    sdTrack(`ViewMore.${dirPascal(id)}`);
  }
  dirUpdate("sd-more-" + id);
}

// A card that has risen in drops its animation, so moving it to the other column doesn't replay it.
function sdRisen(event) {
  event.target.classList.remove("sd-in");
}

// A wider or narrower panel changes the cards' heights, so the columns are balanced again. A
// height-only resize (the host growing the frame as the content grows) changes no card.
let _sdResizeFrame = 0;
let _sdWidth = null;    // the width the columns were balanced at; null until the tab is first drawn
function sdWatchWidth() {
  if (_sdWidth !== null) return;
  _sdWidth = window.innerWidth;
  window.addEventListener("resize", sdOnResize);
}
function sdOnResize() {
  if (window.innerWidth === _sdWidth) return;
  _sdWidth = window.innerWidth;
  cancelAnimationFrame(_sdResizeFrame);
  _sdResizeFrame = requestAnimationFrame(sdBalance);
}

// Typing redraws at once; the search is counted once typing pauses.
function dirOnSearch(value) {
  _dirState.query = value;
  dirUpdate();
  clearTimeout(_dirSearchTimer);
  _dirSearchTimer = setTimeout(dirTrackSearchNow, DIR_SEARCH_TRACK_DELAY_MS);
}

function dirClearSearch() {
  dirTrack("Search.Clear");
  _dirState.query = "";
  _dirSearchTracked = "";
  const input = document.getElementById("dir-search-input");
  if (input) { input.value = ""; input.focus(); }
  dirUpdate();
}

// The settled search, once, as a fixed-label id: how many skills it found, or that it found none. The typed
// words are only the local key that keeps one search from being counted twice; they are never sent.
function dirTrackSearchNow() {
  clearTimeout(_dirSearchTimer);
  const q = dirQuery().toLowerCase().replace(/\s+/g, " ");
  if (!q) { _dirSearchTracked = ""; return; }
  if (q === _dirSearchTracked) return;
  _dirSearchTracked = q;
  const found = dirSearch(_dirEntries, q);
  const n = found.skills.length;
  const kind = n ? (found.related ? "Related" : "Results") + n : found.didYouMean ? "DidYouMean" : "ZeroResults";
  dirTrack(`Search.${kind}`);
  if (!n) sdTrack("Search.Empty");
}

// The corrected search the user clicked, run as if they had typed it.
function dirApplyDidYouMean(btn) {
  const fix = btn.dataset.fix || "";
  dirTrack("DidYouMean.Accept");
  const input = document.getElementById("dir-search-input");
  if (input) { input.value = fix; input.focus(); }
  dirOnSearch(fix);
}

// Copies a short message saying what was searched and that no skill matched, so a keyword or a
// badly worded search still reaches Claude with context.
function dirAskClaude(btn) {
  // not a prompt: a message about a search no skill matched, tracked as AskClaude without the typed words
  const message = `I searched the Carta Home skill directory for “${dirQuery()}” and found no matching skill. Can you help me with that using my Carta data?`;
  dirTrack("AskClaude");
  writeClipboard(message, () => dirShowCopied(btn));
}
