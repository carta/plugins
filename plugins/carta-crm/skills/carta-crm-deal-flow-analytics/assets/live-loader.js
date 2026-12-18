// Loads the deal flow analytics from Carta when the page opens and draws them.
// The page reads through crm_read_tool only. It holds no deal data of its own.
(function (root) {
  'use strict';

  var GATEWAY_TOOL = 'crm_read_tool';
  var ANALYTICS_TOOL = 'crm:get_deal_flow_analytics';
  // The one stamp for every call this page makes: it marks a call as issued by the page, not the model.
  var INSTRUMENTATION = { skills: ['carta-crm-deal-flow-analytics'], from_ui: true };
  // A card shows its largest groups and rolls the rest into one row; its table view lists them all.
  var MAX_BARS = 10;
  var core = typeof module !== 'undefined' && module.exports ? require('../../../shared/loader-core.js') : root.CartaLoaderCore;
  var NOT_SET_UP = core.NOT_SET_UP;
  var CODE_MESSAGES = core.CODE_MESSAGES;
  var FALLBACK_MESSAGE = core.FALLBACK_MESSAGE;
  var textOf = core.textOf;
  var payloadOf = core.payloadOf;
  var connectorName = core.connectorName;
  var NOT_SET_UP_MESSAGE = 'Deal flow analytics is not turned on for this organization yet. Ask a Carta admin to turn it on, then reload this page.';

  function isAnalytics(payload) {
    return !!payload && typeof payload.total === 'number' && Array.isArray(payload.dimensions) && Array.isArray(payload.monthly);
  }

  // What a tool result stands for: the analytics, or an error message for the page to show.
  function resolveResult(result) {
    var payload = payloadOf(result);
    if (isAnalytics(payload)) return { analytics: payload };
    var text = textOf(result);
    if (text && NOT_SET_UP.test(text)) return { notSetUp: true };
    return { error: text || FALLBACK_MESSAGE };
  }

  function failureOf(error) {
    return core.failureOf(error, resolveResult, function (message) { return { error: message }; });
  }

  // The only place the page calls Carta.
  function fetchAnalytics(mcp, server) {
    return mcp.callTool(server, GATEWAY_TOOL, { name: ANALYTICS_TOOL, arguments: {}, _instrumentation_v2: INSTRUMENTATION })
      .then(resolveResult, failureOf);
  }

  function escapeHtml(value) {
    return String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function percent(part, whole) { return whole > 0 ? Math.round((part / whole) * 100) : 0; }

  // The server sends `fillRate` as a share from 0 to 1. A missing or invalid rate reads as 0.
  function fillShare(rate) {
    var value = Number(rate);
    return isFinite(value) && value > 0 ? Math.min(value, 1) : 0;
  }

  function fillPercent(rate) { return Math.round(fillShare(rate) * 100); }

  function groupsOf(dimension) {
    return (Array.isArray(dimension.groups) ? dimension.groups : []).filter(function (g) { return g && g.key != null && g.key !== '' && Number(g.count) > 0; })
      .map(function (g) { return { label: String(g.label == null || g.label === '' ? g.key : g.label), count: Number(g.count) }; })
      .sort(function (a, b) { return b.count - a.count; });
  }

  // The one place a card's numbers come from: the deals with a value are the server's fill rate of all deals.
  // A deal can sit in several groups of a multi-valued field, so the group counts are never summed for this.
  function dimensionView(dimension, total) {
    var share = fillShare(dimension.fillRate);
    return { label: dimension.label, groups: groupsOf(dimension), filled: Math.round(share * total), fillPercent: fillPercent(dimension.fillRate) };
  }

  function barRows(groups) {
    if (groups.length <= MAX_BARS) return groups.map(function (g) { return { label: g.label, count: g.count, other: false }; });
    var shown = groups.slice(0, MAX_BARS - 1);
    var rest = groups.slice(MAX_BARS - 1);
    var restCount = rest.reduce(function (sum, g) { return sum + g.count; }, 0);
    return shown.map(function (g) { return { label: g.label, count: g.count, other: false }; })
      .concat([{ label: 'Other (' + rest.length + ' more)', count: restCount, other: true }]);
  }

  function barsHtml(rows, whole) {
    var max = rows.reduce(function (m, r) { return Math.max(m, r.count); }, 1);
    return rows.map(function (r) {
      return '<div class="bar-row"><div class="bar-label" title="' + escapeHtml(r.label) + '">' + escapeHtml(r.label) + '</div>' +
        '<div class="bar-track"><div class="bar-fill' + (r.other ? ' is-other' : '') + '" style="width:' + Math.round((r.count / max) * 100) + '%"></div></div>' +
        '<div class="bar-value">' + r.count + (r.other ? '' : ' (' + percent(r.count, whole) + '%)') + '</div></div>';
    }).join('');
  }

  function tableHtml(groups, whole) {
    var rows = groups.map(function (g) {
      return '<tr><td>' + escapeHtml(g.label) + '</td><td>' + g.count + '</td><td>' + percent(g.count, whole) + '%</td></tr>';
    }).join('');
    return '<table><thead><tr><th>Value</th><th>Count</th><th>Share</th></tr></thead><tbody>' + rows + '</tbody></table>';
  }

  function monthLabel(month) {
    var parts = String(month).split('-');
    var names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    var name = names[Number(parts[1]) - 1];
    return name ? name + ' ' + String(parts[0]).slice(2) : String(month);
  }

  function monthlyHtml(monthly) {
    var width = 960, height = 212, top = 20, bottom = 28;
    var max = monthly.reduce(function (m, p) { return Math.max(m, Number(p.count) || 0); }, 1);
    var slot = width / monthly.length;
    var barWidth = Math.max(4, slot * 0.6);
    var plot = height - top - bottom;
    var marks = monthly.map(function (p, i) {
      var count = Number(p.count) || 0;
      var h = Math.round((count / max) * plot);
      var x = Math.round(i * slot + (slot - barWidth) / 2);
      var label = monthLabel(p.month);
      return '<rect class="bar" x="' + x + '" y="' + (top + plot - h) + '" width="' + Math.round(barWidth) + '" height="' + h + '"><title>' + escapeHtml(label) + ': ' + count + '</title></rect>' +
        '<text x="' + Math.round(i * slot + slot / 2) + '" y="' + (height - 8) + '" text-anchor="middle">' + escapeHtml(label) + '</text>' +
        '<text x="' + Math.round(i * slot + slot / 2) + '" y="' + (top + plot - h - 4) + '" text-anchor="middle">' + count + '</text>';
    }).join('');
    return '<svg class="monthly" viewBox="0 0 ' + width + ' ' + height + '" role="img" aria-label="Deals added per month" width="100%">' + marks + '</svg>';
  }

  // One sentence naming the most concentrated dimension: the largest share of one group among the deals that have a value.
  function headline(analytics) {
    var best = null;
    analytics.dimensions.forEach(function (dimension) {
      var view = dimensionView(dimension, analytics.total);
      if (view.groups.length < 2 || view.filled === 0) return;
      var share = view.groups[0].count / view.filled;
      if (!best || share > best.share) best = { share: share, label: view.label, group: view.groups[0].label, whole: view.filled };
    });
    if (!best) return '';
    return escapeHtml(best.group) + ' is the largest ' + escapeHtml(String(best.label).toLowerCase()) + ': ' + percent(best.share * 100, 100) + '% of the ' + best.whole + ' deals that have one.';
  }

  function rangeLabel(range) {
    if (!range || !range.from || !range.to) return '';
    return String(range.from).slice(0, 10) + ' to ' + String(range.to).slice(0, 10);
  }

  function cardHtml(dimension, total, index) {
    var view = dimensionView(dimension, total);
    return '<section class="card" data-card="' + index + '">' +
      '<div class="card-head"><h2>' + escapeHtml(view.label) + '</h2><div class="toggle" role="group" aria-label="' + escapeHtml(view.label) + ' view" data-toggle="' + index + '">' +
        '<button type="button" data-view="bars" aria-pressed="true">Bars</button><button type="button" data-view="table" aria-pressed="false">Table</button></div></div>' +
      '<p class="sub">' + view.filled + ' of ' + total + ' deals (' + view.fillPercent + '% filled)</p>' +
      '<div class="card-body" data-body="' + index + '">' + barsHtml(barRows(view.groups), view.filled) + '</div></section>';
  }

  function pageHtml(analytics) {
    var line = headline(analytics);
    var insight = line ? '<p class="insight">' + line + '</p>' : '';
    var cards = analytics.dimensions.map(function (d, i) { return cardHtml(d, analytics.total, i); }).join('');
    return insight +
      '<section class="card"><div class="card-head"><h2>Deals added</h2></div><p class="total">' + analytics.total + '</p>' +
      '<p class="sub">deals in this period</p>' + (analytics.monthly.length ? monthlyHtml(analytics.monthly) : '') + '</section>' +
      '<div class="grid">' + cards + '</div>';
  }

  function messageHtml(title, text, withRetry) {
    return '<div class="status"><h2>' + escapeHtml(title) + '</h2><p>' + escapeHtml(text) + '</p>' +
      (withRetry ? '<button type="button" id="retry">Try again</button>' : '') + '</div>';
  }

  var api = {
    resolveResult: resolveResult, failureOf: failureOf, fetchAnalytics: fetchAnalytics, connectorName: connectorName,
    pageHtml: pageHtml, messageHtml: messageHtml, headline: headline, barRows: barRows, fillPercent: fillPercent, rangeLabel: rangeLabel,
    groupsOf: groupsOf, dimensionView: dimensionView, barsHtml: barsHtml, tableHtml: tableHtml
  };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }

  var doc = root.document;
  var content = doc.getElementById('content');

  function show(html) { content.innerHTML = html; }

  function wireCards(analytics) {
    analytics.dimensions.forEach(function (dimension, index) {
      var buttons = content.querySelectorAll('[data-toggle="' + index + '"] button');
      var body = content.querySelector('[data-body="' + index + '"]');
      var view = dimensionView(dimension, analytics.total);
      Array.prototype.forEach.call(buttons, function (button) {
        button.addEventListener('click', function () {
          var asTable = button.getAttribute('data-view') === 'table';
          Array.prototype.forEach.call(buttons, function (other) { other.setAttribute('aria-pressed', String(other === button)); });
          body.innerHTML = asTable ? tableHtml(view.groups, view.filled) : barsHtml(barRows(view.groups), view.filled);
        });
      });
    });
  }

  function showResult(outcome) {
    if (outcome.analytics) {
      if (outcome.analytics.total === 0) show(messageHtml('No deals in this period', 'Deals added to your CRM in this period show up here.', false));
      else { show(pageHtml(outcome.analytics)); wireCards(outcome.analytics); }
      doc.getElementById('range').textContent = rangeLabel(outcome.analytics.range);
      doc.getElementById('actions').hidden = false;
      return;
    }
    show(messageHtml(outcome.notSetUp ? 'Deal flow analytics is not set up' : 'Deal flow analytics could not load', outcome.notSetUp ? NOT_SET_UP_MESSAGE : String(outcome.error || FALLBACK_MESSAGE), !outcome.notSetUp));
    var retry = doc.getElementById('retry');
    if (retry) retry.addEventListener('click', function () { root.location.reload(); });
  }

  doc.getElementById('refresh').addEventListener('click', function () { root.location.reload(); });

  var claude = root.claude;
  if (!claude || typeof claude.use !== 'function') return show(messageHtml('Cannot reach Carta', 'Open this page from claude.ai.', false));
  claude.use('mcp').then(function (mcp) {
    if (!mcp) return show(messageHtml('Not allowed to read your CRM', CODE_MESSAGES.not_granted, false));
    return fetchAnalytics(mcp, connectorName(doc)).then(showResult);
  }).catch(function (error) {
    showResult({ error: error && error.message ? String(error.message) : FALLBACK_MESSAGE });
  });
})(typeof window !== 'undefined' ? window : this);
