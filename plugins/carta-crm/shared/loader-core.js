// The Carta tool-result helpers for a live page. A build script inlines this file before the page loader.
// A loader reads it from `CartaLoaderCore` in the page and from this file when it runs under Node.
(function (root) {
  'use strict';

  var CONNECTOR_META = 'carta-connector';
  var DEFAULT_CONNECTOR = 'Carta';
  // carta-mcp answers `Unknown CRM tool '<name>'` for a tool crm-api does not offer this caller.
  var NOT_SET_UP = /unknown (crm )?tool|tool not found|not available|not registered|no such tool/i;
  var CODE_MESSAGES = {
    needs_reauth: 'Reconnect Carta in Settings, then reload this page.',
    server_not_connected: 'Add the Carta connector in Settings, then reload this page.',
    selection_required: 'More than one Carta connector matches. Choose one in Settings.',
    server_not_found: 'This page names a Carta connector you do not have.',
    not_granted: 'This page is not allowed to read your CRM. It has to be published again.',
    not_in_manifest: 'This page is not allowed to read your CRM. It has to be published again.',
    blocked_by_policy: 'Your organization blocks this connector.',
    approval_required: 'Approve the connector request, then reload this page.'
  };
  var FALLBACK_MESSAGE = 'Carta did not answer. Reload this page to try again.';

  function parseJson(text) {
    try { var value = JSON.parse(text); return value !== null && typeof value === 'object' ? value : null; } catch (e) { return null; }
  }

  function textOf(result) {
    var blocks = result && Array.isArray(result.content) ? result.content : [];
    for (var i = 0; i < blocks.length; i++) if (blocks[i] && blocks[i].type === 'text' && blocks[i].text) return blocks[i].text;
    return null;
  }

  function payloadOf(result) {
    var structured = result && result.structuredContent;
    if (structured && typeof structured === 'object') {
      var keys = Object.keys(structured);
      if (keys.length === 1 && keys[0] === 'result' && typeof structured.result === 'string') return parseJson(structured.result);
      return structured;
    }
    var text = textOf(result);
    return text ? parseJson(text) : null;
  }

  // A thrown call error as a page outcome: a tool error resolves like a result, any other code maps to its message.
  function failureOf(error, resolve, failed) {
    var code = error && typeof error.code === 'string' ? error.code : null;
    if (code === 'tool_error' && error.message) return resolve({ content: [{ type: 'text', text: error.message }] });
    return failed(CODE_MESSAGES[code] || FALLBACK_MESSAGE);
  }

  function connectorName(doc) {
    var meta = doc.querySelector('meta[name="' + CONNECTOR_META + '"]');
    var named = meta && meta.getAttribute('content');
    return (named && named.trim()) || DEFAULT_CONNECTOR;
  }

  var api = {
    NOT_SET_UP: NOT_SET_UP, CODE_MESSAGES: CODE_MESSAGES, FALLBACK_MESSAGE: FALLBACK_MESSAGE,
    parseJson: parseJson, textOf: textOf, payloadOf: payloadOf, failureOf: failureOf, connectorName: connectorName
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.CartaLoaderCore = api;
})(typeof window !== 'undefined' ? window : this);
