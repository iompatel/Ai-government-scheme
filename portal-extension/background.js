/* YojanaMitra Portal Assistant — ephemeral plan broker.
 * PII stays in chrome.storage.session, is scoped to one official-portal tab,
 * expires after 30 minutes, and is removed when that tab closes.
 */

'use strict';

const PLAN_KEY = 'ymPortalPlan';
const MAX_FIELDS = 80;
const MAX_TEXT = 1000;

function isGovernmentUrl(rawUrl) {
  try {
    const url = new URL(rawUrl);
    const host = url.hostname.toLowerCase().replace(/\.$/, '');
    return url.protocol === 'https:' &&
      !url.username && !url.password &&
      (!url.port || url.port === '443') &&
      (host === 'gov.in' || host === 'nic.in' || host.endsWith('.gov.in') || host.endsWith('.nic.in'));
  } catch {
    return false;
  }
}

function isYojanaMitraPage(rawUrl) {
  try {
    const url = new URL(rawUrl);
    return url.protocol === 'http:' &&
      (url.hostname === 'localhost' || url.hostname === '127.0.0.1') &&
      url.port === '3000';
  } catch {
    return false;
  }
}

function sameGovernmentFamily(currentHost, targetHost) {
  const current = String(currentHost || '').toLowerCase();
  const target = String(targetHost || '').toLowerCase();
  return current === target || current.endsWith(`.${target}`) || target.endsWith(`.${current}`);
}

function cleanText(value, maximum = MAX_TEXT) {
  return String(value ?? '').replace(/[\u0000-\u001F\u007F]/g, ' ').trim().slice(0, maximum);
}

function cleanValue(value, depth = 0) {
  if (depth > 2) return null;
  if (typeof value === 'string') return cleanText(value);
  if (typeof value === 'number') return Number.isFinite(value) ? value : null;
  if (typeof value === 'boolean') return value;
  if (value && typeof value === 'object' && !Array.isArray(value)) {
    const output = {};
    for (const [key, item] of Object.entries(value).slice(0, 12)) {
      if (/^[a-z_]{1,40}$/i.test(key)) output[key] = cleanValue(item, depth + 1);
    }
    return output;
  }
  return null;
}

function sanitizePlan(input) {
  if (!input || input.version !== 1 || !isGovernmentUrl(input.official_url)) {
    throw new Error('The portal plan is invalid or is not an approved government URL.');
  }
  const expiresAt = Date.parse(input.expires_at);
  const now = Date.now();
  if (!Number.isFinite(expiresAt) || expiresAt <= now || expiresAt > now + 35 * 60 * 1000) {
    throw new Error('The portal plan has expired. Prepare it again in YojanaMitra.');
  }
  const official = new URL(input.official_url);
  const fields = Array.isArray(input.fields) ? input.fields.slice(0, MAX_FIELDS) : [];
  return {
    version: 1,
    application_id: cleanText(input.application_id, 64),
    scheme_code: cleanText(input.scheme_code, 32),
    scheme_name: cleanText(input.scheme_name, 200),
    official_url: official.href,
    allowed_host: official.hostname.toLowerCase(),
    created_at: cleanText(input.created_at, 40),
    expires_at: new Date(expiresAt).toISOString(),
    fields: fields
      .filter((field) => field && /^[a-z_]{2,40}$/.test(String(field.field_key || '')))
      .map((field) => ({
        field_key: String(field.field_key),
        label: cleanText(field.label, 160),
        value_kind: cleanText(field.value_kind, 20),
        required: Boolean(field.required),
        value: cleanValue(field.value),
        display: cleanText(field.display, 160),
        source: field.source === 'account' ? 'account' : 'assistant',
        sensitive: Boolean(field.sensitive),
      })),
    safety: {
      review_required: true,
      final_submission_manual: true,
      otp_manual: true,
      captcha_manual: true,
      esign_manual: true,
      document_upload_manual: true,
    },
    tab_id: null,
    status: { state: 'prepared', filled: 0, unresolved: 0, manual: 0 },
  };
}

async function getPlan() {
  const stored = await chrome.storage.session.get(PLAN_KEY);
  return stored[PLAN_KEY] || null;
}

async function clearPlan() {
  await chrome.storage.session.remove(PLAN_KEY);
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  (async () => {
    if (!message || typeof message.type !== 'string') {
      throw new Error('Invalid Portal Assistant message.');
    }

    if (message.type === 'YM_START_PORTAL_FILL') {
      if (!sender.tab || !isYojanaMitraPage(sender.tab.url || '')) {
        throw new Error('Portal filling can only start from the local YojanaMitra application.');
      }
      const plan = sanitizePlan(message.plan);
      const tab = await chrome.tabs.create({ url: 'about:blank', active: true });
      if (typeof tab.id !== 'number') throw new Error('Could not create the official portal tab.');
      plan.tab_id = tab.id;
      await chrome.storage.session.set({ [PLAN_KEY]: plan });
      await chrome.tabs.update(tab.id, { url: plan.official_url });
      sendResponse({ ok: true, tab_id: tab.id });
      return;
    }

    if (message.type === 'YM_GET_PORTAL_PLAN') {
      const plan = await getPlan();
      if (!plan || !sender.tab || sender.tab.id !== plan.tab_id) {
        sendResponse({ ok: false, error: 'No active plan for this tab.' });
        return;
      }
      if (Date.parse(plan.expires_at) <= Date.now()) {
        await clearPlan();
        sendResponse({ ok: false, error: 'The portal plan expired.' });
        return;
      }
      const current = new URL(sender.tab.url || 'about:blank');
      if (!isGovernmentUrl(current.href) || !sameGovernmentFamily(current.hostname, plan.allowed_host)) {
        sendResponse({ ok: false, error: 'This tab is outside the verified government portal.' });
        return;
      }
      sendResponse({ ok: true, plan });
      return;
    }

    if (message.type === 'YM_PORTAL_STATUS') {
      const plan = await getPlan();
      if (plan && sender.tab && sender.tab.id === plan.tab_id) {
        const status = message.status || {};
        plan.status = {
          state: cleanText(status.state, 30),
          filled: Math.max(0, Number(status.filled) || 0),
          unresolved: Math.max(0, Number(status.unresolved) || 0),
          manual: Math.max(0, Number(status.manual) || 0),
        };
        await chrome.storage.session.set({ [PLAN_KEY]: plan });
      }
      sendResponse({ ok: true });
      return;
    }

    if (message.type === 'YM_CLEAR_PORTAL_PLAN') {
      const plan = await getPlan();
      if (!plan || (sender.tab && (sender.tab.id === plan.tab_id || isYojanaMitraPage(sender.tab.url || '')))) {
        await clearPlan();
      }
      sendResponse({ ok: true });
      return;
    }

    throw new Error('Unknown Portal Assistant message.');
  })().catch((error) => {
    sendResponse({ ok: false, error: error instanceof Error ? error.message : 'Portal Assistant failed.' });
  });
  return true;
});

chrome.tabs.onRemoved.addListener(async (tabId) => {
  const plan = await getPlan();
  if (plan && plan.tab_id === tabId) await clearPlan();
});
