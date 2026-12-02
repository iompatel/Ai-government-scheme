/* DOM-event bridge between the YojanaMitra page and the extension service worker. */

'use strict';

const EVENTS = {
  ping: 'yojanamitra:portal-agent-ping',
  ready: 'yojanamitra:portal-agent-ready',
  start: 'yojanamitra:start-portal-fill',
  started: 'yojanamitra:portal-agent-started',
  error: 'yojanamitra:portal-agent-error',
};

function announceReady() {
  window.dispatchEvent(new CustomEvent(EVENTS.ready, { detail: JSON.stringify({ version: 1 }) }));
}

function announceError(message) {
  window.dispatchEvent(new CustomEvent(EVENTS.error, {
    detail: JSON.stringify({ message: String(message || 'Portal Assistant failed.') }),
  }));
}

window.addEventListener(EVENTS.ping, announceReady);
window.addEventListener(EVENTS.start, (event) => {
  try {
    const detail = typeof event.detail === 'string' ? event.detail : '';
    if (!detail || detail.length > 100000) throw new Error('The portal plan is missing or too large.');
    const plan = JSON.parse(detail);
    chrome.runtime.sendMessage({ type: 'YM_START_PORTAL_FILL', plan }, (response) => {
      if (chrome.runtime.lastError) {
        announceError(chrome.runtime.lastError.message);
      } else if (!response || !response.ok) {
        announceError(response?.error || 'Could not open the verified government portal.');
      } else {
        window.dispatchEvent(new CustomEvent(EVENTS.started, {
          detail: JSON.stringify({ tab_id: response.tab_id }),
        }));
      }
    });
  } catch (error) {
    announceError(error instanceof Error ? error.message : 'The portal plan is invalid.');
  }
});

if (document.documentElement) document.documentElement.dataset.yojanamitraPortalAssistant = 'ready';
announceReady();
