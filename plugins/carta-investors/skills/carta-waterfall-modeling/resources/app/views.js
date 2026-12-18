// ── Page state and pure renderers (state in, HTML string out) ──
const S = {
  nodes: [],                 // [{node_id, label, is_root}] root first; one entry for a core run
  nodeId: null,
  data: {},                  // nodeId -> {allocations, share_classes, proceeds, grand_totals, breakpoints}
  view: 'proceeds',          // 'proceeds' | 'share_classes' | 'breakpoints'; kept when the entity changes
  filters: {},               // {groupKey: true}; kept when the entity changes
  filterOpen: false,
  filterSearch: '',
  expanded: {},              // `${nodeId}|${groupIndex}` -> true
  bpExpanded: {},            // `${nodeId}|${breakpointIndex}` -> true
};

function currentKey() { return S.nodeId; }

// The baked entities arrive root first. Names fall back to "Entity N" by position.
function loadEntities(entities) {
  S.nodes = [];
  S.data = {};
  (Array.isArray(entities) ? entities : []).forEach(function (e, i) {
    const id = String(i);
    S.nodes.push({ node_id: id, is_root: !!e.is_root, label: e.display_name ? e.display_name : 'Entity ' + (i + 1) });
    S.data[id] = {
      allocations: Array.isArray(e.allocations) ? e.allocations : [],
      share_classes: Array.isArray(e.share_classes) ? e.share_classes : null,
      proceeds: e.proceeds || null,
      grand_totals: e.grand_totals || null,
      breakpoints: Array.isArray(e.breakpoints) ? e.breakpoints : null,
      payout: e.payout || null,
    };
  });
  S.nodeId = S.nodes.length ? S.nodes[0].node_id : null;
}

// The Breakpoints tab shows when any entity carries breakpoints; otherwise the page is proceeds alone.
function hasBreakpoints() {
  return S.nodes.some(function (n) { const d = S.data[n.node_id]; return d && d.breakpoints && d.breakpoints.length; });
}
// The By share class tab shows when the skill baked a legacy-engine run's share-class rows.
function hasShareClasses() {
  return S.nodes.some(function (n) { const d = S.data[n.node_id]; return d && d.share_classes; });
}
function currentView() {
  if (S.view === 'breakpoints' && hasBreakpoints()) return 'breakpoints';
  if (S.view === 'share_classes' && hasShareClasses()) return 'share_classes';
  return 'proceeds';
}

// ── Filtering and totals ──

// What the filter and the filter list identify a row by: its holder.
function groupKey(g) {
  if (IS_CORE) return String(g.key != null ? g.key : (g.organization_name == null ? '' : g.organization_name));
  const first = (g.interest_allocations || [])[0];
  if (first && first.holder_id != null) return String(first.holder_id);
  return String(g.group_name == null ? '' : g.group_name);
}
function groupLabel(g) {
  return IS_CORE ? g.organization_name : g.group_name;
}

function filterItems(d) {
  const seen = {};
  const items = [];
  (d ? d.allocations : []).forEach(function (g) {
    const id = groupKey(g);
    if (seen[id]) return;
    seen[id] = true;
    items.push({ id: id, label: groupLabel(g) == null ? '' : String(groupLabel(g)) });
  });
  return items;
}

// Picking another entity keeps the filter, so an entity where none of the picked holders
// appear shows the empty state until "Reset all".
function selectedFilter() {
  const ids = {};
  Object.keys(S.filters).forEach(function (id) { if (S.filters[id]) ids[id] = true; });
  return ids;
}

// Rows in API order, narrowed by the filter. Filtering never reorders.
function visibleGroups(d) {
  const sel = selectedFilter();
  const n = Object.keys(sel).length;
  const rows = d.allocations.map(function (g, i) { return { g: g, i: i }; });
  return { rows: n ? rows.filter(function (r) { return sel[groupKey(r.g)]; }) : rows, filtered: n > 0, count: n };
}

// ── Table pieces ──
function td(col, text, cls) {
  return '<td data-col="' + col + '"' + (cls ? ' class="' + cls + '"' : '') + '>' + text + '</td>';
}

// A cell with no value shows a dash.
const DASH = '—';
function orDash(v, fmt) { return num(v) === null ? DASH : esc(fmt(v)); }

const NO_IC_TIP = 'No invested capital, so no multiple of its own. Its proceeds still count toward the row above.';

function niagaraChildRow(a) {
  const moic = num(a.moic);
  const noOwnMultiple = moic === null && num(a.invested_capital) === 0;
  const ap = a.allocated_proceeds || {};
  return '<tr class="wf-child">' +
    '<td></td>' +
    td('name', esc(a.type_name)) +
    td('label', esc(a.interest_label)) +
    td('proceeds', esc(fmtCurrency(ap.proceeds)), 'num') +
    td('pct', esc(fmtPercent(ap.percentage_of_total)), 'num') +
    td('moic', noOwnMultiple ? '<span class="wf-dash" title="' + esc(NO_IC_TIP) + '" tabindex="0">' + DASH + '</span>' : esc(fmtMoic(a.moic)), 'num') +
    td('invested', esc(fmtCurrency(a.invested_capital)), 'num') +
    td('units', esc(fmtQty(ap.units)), 'num') +
    td('irr', esc(fmtIrr(a.irr_percentage)), 'num') +
    '</tr>';
}

function niagaraGroupBody(g, i, open) {
  const ap = g.allocated_proceeds || {};
  const interests = Array.isArray(g.interest_allocations) ? g.interest_allocations : [];
  // One interest: its IRR is the group's. Several: a single rate would not be honest.
  const irr = interests.length === 1 ? fmtIrr(interests[0].irr_percentage) : '';
  const head = '<tr class="wf-group-row" data-gi="' + i + '">' +
    '<td class="wf-tw-cell"><button type="button" class="wf-tw" data-gi="' + i + '" aria-expanded="' + (open ? 'true' : 'false') +
    '" aria-label="' + (open ? 'Collapse' : 'Expand') + ' ' + esc(g.group_name) + '"><span class="wf-caret" aria-hidden="true"></span></button></td>' +
    td('name', esc(g.group_name)) +
    td('label', '') +
    td('proceeds', esc(fmtCurrency(ap.proceeds)), 'num') +
    td('pct', esc(fmtPercent(ap.percentage_of_total)), 'num') +
    td('moic', esc(fmtMoic(g.moic)), 'num') +
    td('invested', esc(fmtCurrency(g.total_invested_capital)), 'num') +
    td('units', esc(fmtQty(ap.units)), 'num') +
    td('irr', esc(irr), 'num') +
    '</tr>';
  return '<tbody class="wf-group' + (open ? ' is-open' : '') + '">' + head + (open ? interests.map(niagaraChildRow).join('') : '') + '</tbody>';
}

function isOpen(i) { return !!S.expanded[currentKey() + '|' + i]; }

function renderNiagaraProceeds(d) {
  const v = visibleGroups(d);
  if (!v.rows.length) return emptyState(v.filtered);
  const multi = v.rows.length > 1;
  const allOpen = v.rows.every(function (r) { return isOpen(r.i); });
  const expandAll = multi
    ? '<button type="button" class="wf-expand-all" data-action="expand-all" aria-pressed="' + (allOpen ? 'true' : 'false') + '">' +
      '<span class="wf-caret' + (allOpen ? ' is-open' : '') + '" aria-hidden="true"></span>' + (allOpen ? 'Collapse all' : 'Expand all') + '</button>'
    : '';
  const head = '<thead><tr><th class="wf-tw-cell">' + expandAll + '</th><th></th><th></th>' +
    '<th class="num">Proceeds</th><th class="num">% of Proceeds</th><th class="num">MOIC</th>' +
    '<th class="num">Invested Capital</th><th class="num">Participating Quantity</th><th class="num">IRR</th></tr></thead>';
  const bodies = v.rows.map(function (r) { return niagaraGroupBody(r.g, r.i, isOpen(r.i)); }).join('');
  // A filtered table is a partial one, so it carries no Total.
  const gt = d.grand_totals || {};
  const foot = v.filtered ? '' : '<tfoot><tr class="wf-total"><td></td>' +
    '<td colspan="2" data-col="name">Total</td>' +
    td('proceeds', esc(fmtCurrency(d.proceeds)), 'num') +
    td('pct', '100.00%', 'num') +
    td('moic', '', 'num') +
    td('invested', esc(fmtCurrency(gt.total_invested_capital)), 'num') +
    td('units', esc(fmtQty(gt.participating_units)), 'num') +
    td('irr', '', 'num') + '</tr></tfoot>';
  return tableWrap('<table class="wf-table">' + head + bodies + foot + '</table>');
}

function emptyState(filtered) {
  return '<p class="wf-empty">' + (filtered ? 'No participating interests with current filters' : 'No participating interests') + '</p>';
}
function tableWrap(inner) { return '<div class="wf-table-wrap">' + inner + '</div>'; }

// ── core_results table: flat rows, no sub-rows ──
// The Exit scenarios page's comparator: case-insensitive, numbers in natural order, blank names last.
const _byName = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' });
function compareNames(a, b) {
  const blankA = a == null || a === '';
  const blankB = b == null || b === '';
  if (blankA || blankB) return blankA === blankB ? 0 : (blankA ? 1 : -1);
  return _byName.compare(String(a), String(b));
}

// The "Other holders" aggregate stays last.
function byStakeholderName(rows) {
  const isOther = function (r) { return r.g.key === 'OTHER_HOLDERS'; };
  const named = rows.filter(function (r) { return !isOther(r); })
    .sort(function (a, b) { return compareNames(a.g.organization_name, b.g.organization_name); });
  return named.concat(rows.filter(isOther));
}

function renderCoreProceeds(d) {
  const v = visibleGroups(d);
  if (!v.rows.length) return emptyState(v.filtered);
  const gt = d.grand_totals || {};
  const head = '<thead><tr><th>Stakeholder</th><th>Securities</th><th class="num">Projected payout</th>' +
    '<th class="num">Return multiple</th><th class="num">Cost</th><th class="num">Outstanding shares</th><th class="num">IRR</th></tr></thead>';
  const rows = byStakeholderName(v.rows).map(function (r) {
    const g = r.g;
    const secs = (Array.isArray(g.participating_securities) ? g.participating_securities : [])
      .map(function (s) { return s && typeof s === 'object' ? s.name : s; }).filter(Boolean).join(', ');
    return '<tr>' + td('name', esc(g.organization_name)) + td('securities', secs ? esc(secs) : DASH) +
      td('proceeds', esc(fmtCurrency(g.value_of_holdings)), 'num') +
      td('moic', orDash(g.return_multiple, fmtMoic), 'num') +
      td('cost', esc(fmtCurrency(g.cost_of_holdings)), 'num') + td('outstanding', esc(fmtQty(g.outstanding_shares)), 'num') +
      td('irr', orDash(g.irr, fmtIrr), 'num') + '</tr>';
  }).join('');
  const foot = v.filtered ? '' : '<tfoot><tr class="wf-total">' + td('name', 'Total') + td('securities', '') +
    td('proceeds', esc(fmtCurrency(gt.value_of_holdings)), 'num') + td('moic', '', 'num') +
    td('cost', esc(fmtCurrency(gt.cost_of_holdings)), 'num') + td('outstanding', esc(fmtQty(gt.outstanding_shares)), 'num') +
    td('irr', '', 'num') + '</tr></tfoot>';
  return tableWrap('<table class="wf-table wf-flat">' + head + '<tbody>' + rows + '</tbody>' + foot + '</table>');
}

// ── By share class tab: one row per share class, by name, as on the Exit scenarios page ──
function renderCoreShareClasses(d) {
  const classes = (d && d.share_classes ? d.share_classes : []).slice()
    .sort(function (a, b) { return compareNames(a.share_class_name, b.share_class_name); });
  if (!classes.length) return '<p class="wf-empty">No share classes</p>';
  const head = '<thead><tr><th>Share class</th><th class="num">Outstanding</th><th class="num">Value per share</th>' +
    '<th class="num">Cost</th><th class="num">Projected proceeds</th><th class="num">Return multiple</th></tr></thead>';
  const rows = classes.map(function (c) {
    return '<tr>' + td('name', esc(c.share_class_name)) + td('outstanding', esc(fmtQty(c.original_quantity)), 'num') +
      td('ppu', orDash(c.value_per_share, fmtCurrency), 'num') + td('cost', orDash(c.cost_of_share_class, fmtCurrency), 'num') +
      td('proceeds', orDash(c.value_of_share_class, fmtCurrency), 'num') + td('moic', orDash(c.return_multiple, fmtMoic), 'num') + '</tr>';
  }).join('');
  return tableWrap('<table class="wf-table wf-flat">' + head + '<tbody>' + rows + '</tbody></table>');
}

// ── Breakpoints tab ──

// A breakpoint's holders, when the skill fetched them; null when it did not.
function bpHolders(bp) {
  if (!Array.isArray(bp.allocations)) return null;
  // Largest share of the breakpoint first, as in chat.
  return bp.allocations.slice().sort(function (a, b) {
    const pa = num(a.allocated_proceeds && a.allocated_proceeds.proceeds);
    const pb = num(b.allocated_proceeds && b.allocated_proceeds.proceeds);
    return (pb === null ? -Infinity : pb) - (pa === null ? -Infinity : pa);
  });
}
function isBpOpen(i) { return !!S.bpExpanded[currentKey() + '|' + i]; }
function toggleBp(i) {
  const k = currentKey() + '|' + i;
  if (S.bpExpanded[k]) delete S.bpExpanded[k]; else S.bpExpanded[k] = true;
}
function expandableBps(d) {
  return (d && d.breakpoints ? d.breakpoints : []).map(function (bp, i) { return { bp: bp, i: i }; })
    .filter(function (r) { return bpHolders(r.bp) !== null; });
}
function toggleAllBps() {
  const rows = expandableBps(S.data[currentKey()]);
  const allOpen = rows.every(function (r) { return isBpOpen(r.i); });
  rows.forEach(function (r) {
    const k = currentKey() + '|' + r.i;
    if (allOpen) delete S.bpExpanded[k]; else S.bpExpanded[k] = true;
  });
}

function bpHolderRow(a) {
  const ap = a.allocated_proceeds || {};
  return '<tr class="wf-child">' +
    '<td></td>' +
    td('name', esc(a.group_name)) +
    td('from', '') + td('to', '') +
    td('proceeds', esc(fmtCurrency(ap.proceeds)), 'num') +
    td('pct', esc(fmtPercent(ap.percentage_of_total)), 'num') +
    td('units', esc(fmtQty(ap.units)), 'num') +
    td('ppu', esc(fmtCurrency(ap.proceeds_per_unit)), 'num') +
    '</tr>';
}

// One breakpoint's group: its row (caret + `cells`) and, when open, a `childRow` per holder.
function bpGroupBody(bp, i, cells, childRow, span) {
  const holders = bpHolders(bp);
  const open = holders !== null && isBpOpen(i);
  const caret = holders === null ? '' :
    '<button type="button" class="wf-tw" aria-expanded="' + (open ? 'true' : 'false') + '" aria-label="' +
    (open ? 'Collapse' : 'Expand') + ' ' + esc(bp.name) + '"><span class="wf-caret" aria-hidden="true"></span></button>';
  const head = '<tr class="wf-group-row' + (holders === null ? ' wf-static' : '') + '"' + (holders === null ? '' : ' data-bi="' + i + '"') + '>' +
    '<td class="wf-tw-cell">' + caret + '</td>' + td('name', esc(bp.name)) + cells + '</tr>';
  const kids = open ? (holders.length ? holders.map(childRow).join('')
    : '<tr class="wf-child"><td></td><td colspan="' + span + '" data-col="name">No holders take part in this breakpoint</td></tr>') : '';
  return '<tbody class="wf-group' + (open ? ' is-open' : '') + '">' + head + kids + '</tbody>';
}

// The breakpoints header's Expand all / Collapse all button, when more than one breakpoint expands.
function bpExpandAll(d) {
  const rows = expandableBps(d);
  const allOpen = rows.length > 0 && rows.every(function (r) { return isBpOpen(r.i); });
  return rows.length > 1
    ? '<button type="button" class="wf-expand-all" data-action="bp-expand-all" aria-pressed="' + (allOpen ? 'true' : 'false') + '">' +
      '<span class="wf-caret' + (allOpen ? ' is-open' : '') + '" aria-hidden="true"></span>' + (allOpen ? 'Collapse all' : 'Expand all') + '</button>'
    : '';
}

function niagaraBpBody(bp, i) {
  const cells = td('from', esc(fmtCurrency(bp.from)), 'num') +
    td('to', esc(fmtCurrency(bp.to)), 'num') +
    td('proceeds', esc(fmtCurrency(bp.proceeds_in_tier)), 'num') +
    td('pct', '', 'num') +
    td('units', esc(fmtQty(bp.participating_units)), 'num') +
    td('ppu', esc(fmtCurrency(bp.proceeds_per_unit)), 'num');
  return bpGroupBody(bp, i, cells, bpHolderRow, 7);
}

function renderNiagaraBreakpoints(d) {
  const bps = d && d.breakpoints;
  if (!bps || !bps.length) return '<p class="wf-empty">No breakpoints for this entity</p>';
  const head = '<thead><tr><th class="wf-tw-cell">' + bpExpandAll(d) + '</th><th>Breakpoint</th>' +
    '<th class="num">From</th><th class="num">To</th><th class="num">Proceeds</th><th class="num">% of Breakpoint</th>' +
    '<th class="num">Participating Quantity</th><th class="num">Proceeds per unit</th></tr></thead>';
  return tableWrap('<table class="wf-table wf-bp">' + head + bps.map(niagaraBpBody).join('') + '</table>');
}

function renderCoreBreakpoints(d) {
  const bps = d && d.breakpoints;
  if (!bps || !bps.length) return '<p class="wf-empty">No breakpoints for this entity</p>';
  const head = '<thead><tr><th>Breakpoint</th><th class="num">From</th><th class="num">To</th>' +
    '<th class="num">Delta</th><th class="num">Value in tier</th></tr></thead>';
  const rows = bps.map(function (bp) {
    return '<tr>' + td('name', esc(bp.description)) + td('from', esc(fmtCurrency(bp.from_value)), 'num') +
      td('to', esc(fmtCurrency(bp.to_value)), 'num') + td('delta', esc(fmtCurrency(bp.delta)), 'num') +
      td('value', esc(fmtCurrency(bp.value_in_tier)), 'num') + '</tr>';
  }).join('');
  return tableWrap('<table class="wf-table wf-flat">' + head + '<tbody>' + rows + '</tbody></table>');
}

// ── Sensitivity page: one column per exit value ──
function exitValueHeads() {
  return (Array.isArray(CFG.exit_values) ? CFG.exit_values : []).map(function (v) {
    return '<th class="num">' + esc(fmtCurrency(v)) + '</th>';
  }).join('');
}
function valueCells(values) {
  return (values || []).map(function (v, i) { return td('v' + i, orDash(v, fmtCurrency), 'num'); }).join('');
}

function renderSensitivityPayout(d) {
  const p = d && d.payout;
  if (!p || !p.rows.length) return emptyState(false);
  const head = '<thead><tr><th>Stakeholder</th>' + exitValueHeads() + '</tr></thead>';
  const rows = p.rows.map(function (r) { return '<tr>' + td('name', esc(r.name)) + valueCells(r.values) + '</tr>'; }).join('');
  const foot = '<tfoot><tr class="wf-total">' + td('name', 'Total') + valueCells(p.totals) + '</tr></tfoot>';
  return tableWrap('<table class="wf-table wf-flat">' + head + '<tbody>' + rows + '</tbody>' + foot + '</table>');
}

function sensitivityBpBody(bp, i) {
  const span = 3 + (bp.values || []).length;
  const cells = td('from', esc(fmtCurrency(bp.from)), 'num') + td('to', esc(fmtCurrency(bp.to)), 'num') + valueCells(bp.values);
  return bpGroupBody(bp, i, cells, function (a) {
    return '<tr class="wf-child"><td></td><td colspan="' + span + '" data-col="name">' + esc(a.group_name) + '</td></tr>';
  }, span);
}

function renderSensitivityBreakpoints(d) {
  const bps = d && d.breakpoints;
  if (!bps || !bps.length) return '<p class="wf-empty">No breakpoints for this entity</p>';
  const head = '<thead><tr><th class="wf-tw-cell">' + bpExpandAll(d) + '</th><th>Breakpoint</th>' +
    '<th class="num">From</th><th class="num">To</th>' + exitValueHeads() + '</tr></thead>';
  return tableWrap('<table class="wf-table wf-bp">' + head + bps.map(sensitivityBpBody).join('') + '</table>');
}

function renderTabs() {
  const byShareClass = hasShareClasses();
  if (!hasBreakpoints() && !byShareClass) return '';
  const v = currentView();
  const tab = function (id, label) {
    return '<button type="button" class="wf-tab" role="tab" data-action="view" data-view="' + id + '" aria-selected="' +
      (v === id ? 'true' : 'false') + '">' + label + '</button>';
  };
  const first = IS_SENSITIVITY ? 'Payout' : byShareClass ? 'By stakeholder' : 'Proceeds';
  return '<div class="wf-tabs" role="tablist" aria-label="Results view">' + tab('proceeds', first) +
    (byShareClass ? tab('share_classes', 'By share class') : '') + (hasBreakpoints() ? tab('breakpoints', 'Breakpoints') : '') + '</div>';
}

// ── Page chrome ──
// The Carta mark from theme-with-ink/assets/carta-logo.svg; it paints in currentColor.
const CARTA_LOGO = '<svg class="wf-logo" role="img" aria-label="Carta" fill="none" viewBox="0 0 64 32" xmlns="http://www.w3.org/2000/svg"><rect x="0.64" y="0.64" width="62.72" height="30.72" stroke="currentColor" stroke-width="1.28"/><path d="M8.4 16.62C8.4 13.42 11.1 11.53 13.53 11.53C15.27 11.53 16.9 12.19 17.76 13.69L16.14 14.63C15.86 14.21 15.48 13.86 15.03 13.62C14.58 13.39 14.08 13.26 13.57 13.27C12.14 13.27 10.44 14.38 10.44 16.59C10.44 18.8 12.06 19.93 13.7 19.93C14.84 19.93 15.79 19.3 16.35 18.32L18.01 19.08C17.07 20.78 15.39 21.68 13.44 21.68C10.98 21.67 8.4 19.79 8.4 16.62L8.4 16.62ZM23.94 21.68C25.29 21.68 26.56 21.08 27.22 20.22V21.4H29.23V11.78H27.22V12.97C26.6 12.1 25.29 11.53 23.94 11.53C20.98 11.53 18.92 13.68 18.92 16.6C18.92 19.52 21 21.68 23.94 21.68V21.68ZM24.13 13.36C25.99 13.36 27.26 14.74 27.26 16.6C27.26 18.47 25.99 19.85 24.13 19.85C22.28 19.85 20.96 18.45 20.96 16.57C20.96 14.68 22.28 13.36 24.13 13.36V13.36ZM40.01 13.69H37.93V11.77H40.03V9.26H42.1V11.77H44.2V13.69H42.1V21.4H40.01V13.69ZM49.96 21.68C51.32 21.68 52.59 21.08 53.25 20.22V21.4H55.26V11.78H53.25V12.97C52.62 12.1 51.32 11.53 49.96 11.53C47.01 11.53 44.94 13.68 44.94 16.6C44.94 19.52 47.03 21.68 49.96 21.68V21.68ZM50.16 13.36C52.01 13.36 53.29 14.74 53.29 16.6C53.29 18.47 52.01 19.85 50.16 19.85C48.31 19.85 46.99 18.45 46.99 16.57C46.99 14.68 48.3 13.36 50.16 13.36V13.36ZM33.77 21.39H31.69V11.77H33.6V13.56C34.07 12.5 34.78 11.8 35.94 11.75C36.18 11.74 36.41 11.75 36.65 11.77L36.62 13.7C34.96 13.7 33.77 14.59 33.77 17.07V21.4H33.77L33.77 21.39Z" fill="currentColor"/></svg>';

function renderInputs(inputs) {
  if (!inputs.length) return '';
  if (IS_SENSITIVITY) {
    return '<dl class="wf-inputs">' + inputs.map(function (i) {
      return '<div class="wf-input"><dt>' + esc(i.label) + '</dt><dd>' + esc(i.display_value) + '</dd></div>';
    }).join('') + '</dl>';
  }
  const head = '<thead><tr><th>Input</th><th>Value used</th><th>Source</th></tr></thead>';
  const rates = (CFG.exchange_rates || []).map(function (r) {
    return { label: 'Exchange rate', display_value: '1 ' + r.from_currency + ' = ' + r.rate + ' ' + r.to_currency,
      source: 'Rate on ' + r.rate_date };
  });
  const rows = inputs.concat(rates).map(function (i) {
    return '<tr>' + td('label', esc(i.label)) + td('display_value', esc(i.display_value)) + td('source', esc(i.source)) + '</tr>';
  }).join('');
  return '<h2 class="wf-results-title" id="wf-input-title">Run inputs</h2>' +
    tableWrap('<table class="wf-table wf-flat wf-run-inputs" aria-labelledby="wf-input-title">' + head + '<tbody>' + rows + '</tbody></table>');
}

function renderEquityByEntity(rows) {
  if (!rows.length) return '';
  const head = '<thead><tr><th>Entity</th><th class="num">Equity value</th><th class="num">Cash adjustment</th>' +
    '<th class="num">Debt adjustment</th><th class="num">Adjusted equity value</th></tr></thead>';
  const body = rows.map(function (r) {
    return '<tr>' + td('name', esc(r.name)) + td('equity_value', orDash(r.equity_value, fmtCurrency), 'num') +
      td('cash_adjustment', orDash(r.cash_adjustment, fmtCurrency), 'num') +
      td('debt_adjustment', orDash(r.debt_adjustment, fmtCurrency), 'num') +
      td('adjusted_equity_value', orDash(r.adjusted_equity_value, fmtCurrency), 'num') + '</tr>';
  }).join('');
  return '<h2 class="wf-results-title" id="wf-equity-title">Equity value by entity</h2>' +
    tableWrap('<table class="wf-table wf-flat" aria-labelledby="wf-equity-title">' + head + '<tbody>' + body + '</tbody></table>');
}

function renderHeader() {
  const starts = Array.isArray(CFG.entity_values) ? CFG.entity_values : [];
  const chain = starts.length > 1
    ? '<p class="wf-chain">Each of <strong>' + starts.map(function (v) { return esc(v.name); }).join('</strong>, <strong>') + '</strong> starts the run on its own value, and proceeds flow through the ownership chain.</p>'
    : CFG.is_multi_entity
      ? '<p class="wf-chain">Proceeds are distributed from <strong>' + esc(CFG.root_name) + '</strong> and flow down through the ownership chain.</p>'
      : '';
  const open = CFG.carta_url
    ? '<a class="wf-open" href="' + esc(CFG.carta_url) + '" target="_blank" rel="noopener noreferrer">Open in Carta</a>'
    : '';
  return '<header class="wf-head">' + CARTA_LOGO + '<div class="wf-title-row"><h1>' + esc(CFG.target_name) + (IS_SENSITIVITY ? ' sensitivity analysis' : ' waterfall') + '</h1>' + open + '</div>' + chain +
    renderInputs(CFG.inputs || []) + renderEquityByEntity(CFG.equity_by_entity || []) + '</header>';
}

function renderFilterList(d) {
  const q = S.filterSearch.toLowerCase();
  const items = filterItems(d).filter(function (i) { return i.label.toLowerCase().indexOf(q) >= 0; });
  if (!items.length) return '<p class="wf-filter-empty">No matching results found</p>';
  return items.map(function (i, n) {
    return '<label class="wf-check"><input type="checkbox" data-filter-id="' + esc(i.id) + '"' + (S.filters[i.id] ? ' checked' : '') +
      ' id="wf-fopt-' + n + '"><span>' + esc(i.label) + '</span></label>';
  }).join('');
}

function renderFilter(d) {
  const n = Object.keys(selectedFilter()).length;
  const label = 'Filter by interest holder' + (n ? ' (' + n + ')' : '');
  return '<div class="wf-filter">' +
    '<button type="button" class="wf-btn wf-filter-trigger" id="wf-filter-trigger" data-action="filter-toggle" aria-expanded="' + (S.filterOpen ? 'true' : 'false') + '">' +
    esc(label) + '</button>' +
    (S.filterOpen
      ? '<div class="wf-pop"><input type="search" class="wf-search" id="wf-filter-search" placeholder="Search" aria-label="Search" value="' + esc(S.filterSearch) + '">' +
        '<div class="wf-filter-list" id="wf-filter-list">' + renderFilterList(d) + '</div>' +
        '<div class="wf-pop-foot"><button type="button" class="wf-btn wf-small" data-action="filter-reset">Reset all</button></div></div>'
      : '') + '</div>';
}

function renderBelt(d) {
  return d ? '<div class="wf-belt">' + renderFilter(d) + '</div>' : '';
}

function renderResultsTitle() {
  const title = IS_SENSITIVITY ? 'Sensitivity analysis' : 'Waterfall results';
  if (S.nodes.length < 2) return '<h2 class="wf-results-title">' + title + '</h2>';
  const opts = S.nodes.map(function (n) {
    return '<option value="' + esc(n.node_id) + '"' + (n.node_id === S.nodeId ? ' selected' : '') + '>' + esc(n.label) + '</option>';
  }).join('');
  return '<div class="wf-results-title"><h2>' + title + ':</h2>' +
    '<select class="wf-select" id="wf-entity" data-action="entity" aria-label="Entity">' + opts + '</select></div>';
}

function renderBody() {
  const d = S.data[currentKey()];
  if (IS_SENSITIVITY) return currentView() === 'breakpoints' ? renderSensitivityBreakpoints(d) : renderSensitivityPayout(d);
  if (currentView() === 'breakpoints') return IS_CORE ? renderCoreBreakpoints(d) : renderNiagaraBreakpoints(d);
  if (currentView() === 'share_classes') return renderCoreShareClasses(d);
  return IS_CORE ? renderCoreProceeds(d) : renderNiagaraProceeds(d);
}

function renderApp() {
  const d = S.data[currentKey()];
  // The holder filter narrows the proceeds table only.
  const belt = currentView() === 'proceeds' && !IS_SENSITIVITY ? renderBelt(d) : '';
  const warning = CFG.calculated_without_conversion === true
    ? '<p class="wf-conversion-warning"><strong>This run used amounts in different currencies without converting them.</strong> Run the waterfall again to apply currency conversion.</p>'
    : '';
  return renderHeader() + warning +
    '<section class="wf-results" aria-label="Waterfall results">' + renderResultsTitle() + belt + '</section>' +
    renderTabs() +
    '<section class="wf-body" id="wf-body">' + renderBody() + '</section>';
}
