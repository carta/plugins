// Loads the stored adviser tracker page from crm-api when the page opens, and shows what state it is in.
// The page reads through crm_read_tool only. A read never waits on a build: a missing page answers
// `building` and this script asks again.
(function (root) {
  'use strict';

  var GATEWAY_TOOL = 'crm_read_tool';
  var PAGE_TOOL = 'crm:get_adviser_tracker_page';
  // A build takes about 30 s, so a short wait shows the page within a couple of seconds of it finishing.
  var POLL_MS = 2000;
  var MAX_POLLS = 300;
  // The one stamp for every call this page makes: it marks a call as issued by the page, not the model.
  var INSTRUMENTATION = { skills: [], from_ui: true };
  // `unavailable` is not a state crm-api names: it is what the page shows when the tool is not offered at all.
  var STATES = ['ready', 'building', 'failed', 'not_configured'];
  var core = typeof module !== 'undefined' && module.exports ? require('../../../shared/loader-core.js') : root.CartaLoaderCore;
  var NOT_SET_UP = core.NOT_SET_UP;
  var FALLBACK_MESSAGE = core.FALLBACK_MESSAGE;
  var textOf = core.textOf;
  var payloadOf = core.payloadOf;
  var connectorName = core.connectorName;

  // The state a tool result stands for. Prose means the tool is not offered or the call failed.
  // crm-api answers `not_configured` itself, so only prose that says the tool is missing is `unavailable`.
  function resolveState(result) {
    var payload = payloadOf(result);
    if (payload && STATES.indexOf(payload.state) >= 0) return payload;
    var text = textOf(result);
    if (text && NOT_SET_UP.test(text)) return { state: 'unavailable' };
    return { state: 'failed', error: text || 'no_answer' };
  }

  function failureOf(error) {
    return core.failureOf(error, resolveState, function (message) { return { state: 'failed', error: message }; });
  }

  function fetchPage(mcp, server) {
    return mcp.callTool(server, GATEWAY_TOOL, { name: PAGE_TOOL, arguments: {}, _instrumentation_v2: INSTRUMENTATION })
      .then(resolveState, failureOf);
  }

  function sleep(ms) { return new Promise(function (resolve) { setTimeout(resolve, ms); }); }

  var api = { resolveState: resolveState, failureOf: failureOf, connectorName: connectorName, fetchPage: fetchPage };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }

  var doc = root.document;
  var status = doc.getElementById('live-status');
  // The page's own first-paint markup is the one copy of the placeholder.
  var PLACEHOLDER = status.innerHTML;

  // Loading and building draw text-free placeholders. Only a state the viewer can act on says anything.
  function showPlaceholder() {
    status.hidden = false;
    status.setAttribute('aria-label', 'Loading');
    status.innerHTML = PLACEHOLDER;
  }

  function show(title, message, withReload) {
    status.hidden = false;
    status.removeAttribute('aria-label');
    status.innerHTML = '';
    var box = doc.createElement('div');
    box.className = 'box';
    var heading = doc.createElement('h1');
    heading.textContent = title;
    var text = doc.createElement('p');
    text.textContent = message;
    box.appendChild(heading);
    box.appendChild(text);
    if (withReload) {
      var button = doc.createElement('button');
      button.type = 'button';
      button.textContent = 'Try again';
      button.addEventListener('click', function () { root.location.reload(); });
      var action = doc.createElement('p');
      action.appendChild(button);
      box.appendChild(action);
    }
    status.appendChild(box);
  }

  function showRefresh(asOf) {
    var chip = doc.getElementById('live-refresh');
    var when = new Date(asOf);
    chip.textContent = '';
    var label = doc.createElement('span');
    label.textContent = 'Updated ' + (isNaN(when.getTime()) ? asOf : when.toLocaleString()) + ' ';
    var button = doc.createElement('button');
    button.type = 'button';
    button.textContent = 'Refresh';
    button.addEventListener('click', function () { root.location.reload(); });
    chip.appendChild(label);
    chip.appendChild(button);
    chip.hidden = false;
  }

  function showReady(page) {
    var data = root.TrackerPageData.withMonograms(root.TrackerPageData.buildPageData(page.answer, String(page.asOf).slice(0, 10)), page.answer);
    status.hidden = true;
    root.__startTracker(data);
    showRefresh(page.asOf);
  }

  function load(mcp, server, polls) {
    return fetchPage(mcp, server).then(function (page) {
      if (page.state === 'ready') return showReady(page);
      if (page.state === 'not_configured') {
        return show('Adviser tracker is not set up', 'The adviser tracker is not turned on for this organization yet. Ask a Carta admin to turn it on, then reload this page.', false);
      }
      if (page.state === 'unavailable') {
        return show('Adviser tracker is not available', 'The adviser tracker isn\'t offered to this organization. Ask a Carta admin to check that the CRM Deals module and company interactions are turned on in CRM settings.', false);
      }
      if (page.state === 'failed') return show('The adviser tracker could not load', String(page.error || FALLBACK_MESSAGE), true);
      if (polls >= MAX_POLLS) return show('The adviser tracker is still building', 'It is taking longer than expected. Reload this page in a few minutes.', true);
      showPlaceholder();
      return sleep(POLL_MS).then(function () { return load(mcp, server, polls + 1); });
    });
  }

  function start() {
    showPlaceholder();
    var claude = root.claude;
    if (!claude || typeof claude.use !== 'function') return show('Cannot reach Carta', 'Open this page from claude.ai.', false);
    return claude.use('mcp').then(function (mcp) {
      if (!mcp) return show('Not allowed to read your CRM', 'Open this page from claude.ai.', false);
      return load(mcp, connectorName(doc), 0);
    }).catch(function (error) {
      show('The adviser tracker could not load', error && error.message ? String(error.message) : FALLBACK_MESSAGE, true);
    });
  }

  start();
})(typeof window !== 'undefined' ? window : this);
